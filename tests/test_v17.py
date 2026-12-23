"""v17: fiscal-year naming shown to the reader, capex synonyms, bare-number citations refused, uncited figures attached."""
import json
import re

import httpx

from atlas.answer import Answer, LLMGroundedAnswerer, _llm_supported, fiscal_naming
from atlas.config import AnswerCfg
from atlas.synonyms import expand_query


# ---------------------------------------------------------------- a tiny in-memory store
class StubStore:
    def __init__(self, docs):                       # docs: {doc_id: [[line text, ...] per page]}
        self.docs = docs

    def page_row(self, doc_id, page):
        pages = self.docs.get(doc_id, [])
        return {"doc_id": doc_id, "page": page} if 1 <= page <= len(pages) else None

    def lines_for_page(self, doc_id, page):
        out, w = [], 0
        for i, text in enumerate(self.docs[doc_id][page - 1]):
            n = len(text.split())
            out.append({"line_idx": i, "text": text, "first_word": w, "last_word": w + n - 1,
                        "x0": 0, "y0": i * 10, "x1": 100, "y1": i * 10 + 9})
            w += n
        return out

    def document_group(self, doc_id):
        return "public"


def evidence_for(store):
    ev = []
    for doc_id, pages in store.docs.items():
        for p, lines in enumerate(pages, 1):
            ev.append({"chunk_id": f"{doc_id}:{p}", "doc_id": doc_id, "page": p, "first_word": 0,
                       "last_word": sum(len(t.split()) for t in lines)})
    return ev


def answerer(handler):
    cfg = AnswerCfg(backend="llm_grounded", base_url="http://localhost:11434/v1", model="m", max_retries=0)
    return LLMGroundedAnswerer(cfg, httpx.MockTransport(handler))


def reply(obj):
    return httpx.Response(200, json={"choices": [{"message": {"content": json.dumps(obj)}}]})


def numbered(request):
    prompt = json.loads(request.content)["messages"][1]["content"]
    return {m.group(2): int(m.group(1)) for m in re.finditer(r"^\[L(\d+)\] (.*)$", prompt, re.M)}


# ---------------------------------------------------------------- fix 1: fiscal-year naming
def test_naming_from_a_references_sentence_across_a_line_break():
    text = ("All references to 2025, 2024 and 2023 are to the fiscal years ended January 31, 2026, February 1, 2025 and\n"
            "February 3, 2024, respectively.")
    assert fiscal_naming([text]) == [("2025", "January 31, 2026"), ("2024", "February 1, 2025"),
                                     ("2023", "February 3, 2024")]


def test_naming_from_a_fiscal_year_ended_phrase():
    assert fiscal_naming(["Fiscal 2025 ended January 31, 2026, and consisted of 52 weeks."]) == [("2025", "January 31, 2026")]
    assert fiscal_naming(["fiscal 2025 Fiscal year ended February 1, 2026 (includes 52 weeks)"]) == [("2025", "February 1, 2026")]


def test_naming_falls_back_to_the_cover_page_year():
    assert fiscal_naming(["For the fiscal year ended January 31, 2026, or"]) == [("2026", "January 31, 2026")]
    assert fiscal_naming(["nothing relevant here"]) == []


def test_the_page_heading_carries_the_naming_to_the_model():
    store = StubStore({"acme_fy2026": [["Annual report. All references to 2025 and 2024 are to the fiscal years ended "
                                        "January 31, 2026 and February 1, 2025."],
                                       ["Cash and cash equivalents 5,488 4,762"]]})
    seen = {}

    def handler(request):
        seen["prompt"] = json.loads(request.content)["messages"][1]["content"]
        return reply({"answer": None, "lines": []})
    ev = [e for e in evidence_for(store) if e["page"] == 2]
    answerer(handler).answer("cash at the end of fiscal 2025?", ev, store)
    assert "== acme_fy2026, page 2 (its years: 2025 = year ended January 31, 2026; 2024 = year ended February 1, 2025) ==" \
        in seen["prompt"]
    assert "Match the year in the question" in LLMGroundedAnswerer.SYSTEM


# ---------------------------------------------------------------- fix 2: capex synonyms and rule
def test_capex_questions_search_with_the_filings_words():
    out = expand_query("How much did Costco spend on capital expenditures in 2025?")
    assert "additions" in out and "purchases" in out and "property" in out
    assert expand_query("What was Costco's net sales?") == "What was Costco's net sales?"
    assert "not capital expenditure" in LLMGroundedAnswerer.SYSTEM


# ---------------------------------------------------------------- fix 3: bare-number citations
def cit(text, doc="d", page=1):
    return {"doc_id": doc, "page": page, "line_text": text, "chunk_id": "c"}


def test_a_bare_number_line_cannot_support_an_answer():
    store = StubStore({"d": [["4"]]})
    assert not _llm_supported(Answer(text="Kroger owns 4 data centers."), [cit("4")], store, "How many data centers?")
    assert not _llm_supported(Answer(text="The figure is 63,061."), [cit("$ 63,061")], StubStore({"d": [["$ 63,061"]]}), "q")


def test_a_labelled_line_still_supports_an_answer():
    store = StubStore({"d": [["Accounts payable 63,061 58,666"]]})
    assert _llm_supported(Answer(text="Accounts payable were 63,061 million."), [cit("Accounts payable 63,061 58,666")],
                          store, "What were accounts payable?")


# ---------------------------------------------------------------- fix 4: attach the line of an uncited figure
ASSETS = {"target_fy2026": [["Total assets 59,000 58,000"], ["Other note 1"]],
          "kroger_fy2026": [["Total assets 50,500 49,000"]]}


def run(handler, docs=ASSETS):
    store = StubStore(docs)
    return answerer(handler).answer("Which had higher total assets, Target or Kroger?", evidence_for(store), store)


def test_an_uncited_figure_in_one_retrieved_line_is_attached():
    def handler(request):
        lines = numbered(request)
        return reply({"answer": "Target had total assets of 59,000 and Kroger had 50,500.",
                      "lines": [f"L{lines['Total assets 59,000 58,000']}"]})
    a = run(handler)
    cites = [a.citation, *a.extra_citations]
    assert {c["doc_id"] for c in cites} == {"target_fy2026", "kroger_fy2026"}
    assert any("50,500" in c["line_text"] for c in cites)


def test_nothing_is_attached_when_the_figure_is_in_two_documents():
    docs = {"target_fy2026": [["Total assets 59,000 58,000"]], "kroger_fy2026": [["Total assets 50,500 49,000"]],
            "other_fy2026": [["Total assets 50,500 1"]]}

    def handler(request):
        lines = numbered(request)
        return reply({"answer": "Target had 59,000 and Kroger had 50,500.", "lines": [f"L{lines['Total assets 59,000 58,000']}"]})
    a = run(handler, docs)
    assert {c["doc_id"] for c in [a.citation, *a.extra_citations]} == {"target_fy2026"}


def test_small_numbers_and_years_are_never_attached():
    docs = {"a_fy2026": [["Stores 4"]], "b_fy2026": [["Employees 7", "Fiscal 2025 results"]]}

    def handler(request):
        lines = numbered(request)
        return reply({"answer": "The count is 4 stores and 7 employees in 2025.", "lines": [f"L{lines['Stores 4']}"]})
    a = run(handler, docs)
    assert [c["doc_id"] for c in [a.citation, *a.extra_citations]] == ["a_fy2026"]


def test_a_figure_already_cited_adds_nothing():
    def handler(request):
        lines = numbered(request)
        return reply({"answer": "Target had total assets of 59,000.", "lines": [f"L{lines['Total assets 59,000 58,000']}"]})
    a = run(handler)
    assert a.extra_citations == []