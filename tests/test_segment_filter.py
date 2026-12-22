import json

import httpx

from atlas.answer import LLMGroundedAnswerer
from atlas.config import AnswerCfg


class Store:
    def __init__(self, pages):
        self.pages = pages

    def lines_for_page(self, doc, page):
        return [{"text": t, "line_idx": i, "first_word": i * 10, "last_word": i * 10 + 9} for i, t in enumerate(self.pages[(doc, page)])]


def run(question, pages, evidence_pages):
    seen = {}

    def handler(request):
        seen["prompt"] = json.loads(request.content)["messages"][1]["content"]
        return httpx.Response(200, json={"choices": [{"message": {"content": json.dumps({"answer": None, "lines": []})}}]})
    answerer = LLMGroundedAnswerer(AnswerCfg(backend="llm_grounded", base_url="http://localhost:11434/v1", model="m",
                                             llm_groups=["public"], max_retries=0), transport=httpx.MockTransport(handler))
    evidence = [{"doc_id": d, "page": p, "chunk_id": f"{d}-{p}", "text": " ".join(pages[(d, p)]), "page_rank": r, "is_parent": False, "first_word": 0, "last_word": 999}
                for r, (d, p) in enumerate(evidence_pages, 1)]
    answerer.answer(question, evidence, Store(pages))
    return seen["prompt"]


PAGES = {("walmart", 53): ["Operating income $ 29,825 $ 29,348"],
         ("walmart", 58): ["Walmart U.S. Segment", "Operating income $ 25,158 $ 23,882"],
         ("costco", 81): ["Note 11\u2014Segment Reporting", "Operating income 1,931"]}


def test_segment_lines_are_left_out_when_a_company_wide_page_is_present():
    prompt = run("What was Walmart's operating income?", PAGES, [("walmart", 53), ("walmart", 58)])
    assert "29,825" in prompt and "25,158" not in prompt


def test_segment_lines_stay_when_the_question_names_the_segment():
    prompt = run("What was Walmart U.S. operating income?", PAGES, [("walmart", 53), ("walmart", 58)])
    assert "25,158" in prompt


def test_segment_lines_stay_when_there_is_no_company_wide_page_for_that_document():
    prompt = run("What was Costco's operating income?", PAGES, [("walmart", 53), ("costco", 81)])
    assert "1,931" in prompt and "SEGMENT PAGE" in prompt