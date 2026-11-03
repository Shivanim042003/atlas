"""Synthetic scanned-document corpus with exact ground truth.

MP-DocVQA needs a portal login, so the Phase 1 slice runs on generated documents: rendered
page images (with scan-like noise), a provided-OCR sidecar, and questions whose answers and
answer regions are known by construction. Labels here are generator labels, not human-verified
ones, and scores on this corpus must never be presented as MP-DocVQA results.

Page layout is: invoices (table + key/value fields over 2 pages), letters (prose + signature on
page 2), onboarding forms (key/value fields) and memos (prose sentences with facts).
"""
from __future__ import annotations

import hashlib
import json
import random
from dataclasses import dataclass, field
from datetime import date, timedelta
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

PAGE_W, PAGE_H = 850, 1100
MARGIN_X = 70
MAX_TEXT_W = PAGE_W - 2 * MARGIN_X

COMPANY_FIRST = ["Alder", "Brightwater", "Cobalt", "Dunmore", "Elmstead", "Fairlight", "Greystone", "Hawthorne",
                 "Inglewood", "Jasperline", "Kestrel", "Lumen", "Meridian", "Norwood", "Orchard", "Pinegate",
                 "Quarry", "Ridgeway", "Silverton", "Thornbury"]
COMPANY_LAST = ["Logistics", "Partners", "Holdings", "Industries", "Consulting", "Systems", "Group", "Supply"]
FIRST_NAMES = ["Margaret", "Priya", "Daniel", "Aisha", "Tomas", "Helena", "Kwame", "Lucia", "Oskar", "Naomi",
               "Rafael", "Ingrid", "Samir", "Chloe", "Mateus", "Yuki"]
LAST_NAMES = ["Okafor", "Nair", "Whitfield", "Rahman", "Kowalski", "Moreau", "Adeyemi", "Lindqvist", "Castillo",
              "Tanaka", "Brennan", "Haddad", "Ivanov", "Mbeki", "Sorensen", "Varga"]
SERVICES = ["Site survey", "Permit filing", "Structural review", "Equipment lease", "Freight handling",
            "Legal retainer", "Audit preparation", "Software license", "Training workshop",
            "Maintenance contract", "Data migration", "Courier service"]
LETTER_PLACES = ["Harbor Lane", "Cedar Yard", "Summit Ridge", "Northgate Depot", "Bluefield Annex", "Ironwood Court",
                 "Larkspur Terrace", "Marlow Wharf", "Oakridge Plaza", "Quillon Mill", "Redwater Dock",
                 "Stonebrook Hall"]
LETTER_TOPICS = ["lease renewal", "safety inspection", "budget amendment", "contract termination",
                 "expansion approval", "pilot extension"]
MEMO_PROJECTS = ["Alpine Crossing", "Beacon Terrace", "Copperline Spur", "Driftwood Quay", "Everglade Pass",
                 "Foxhollow Bridge", "Glasswing Annex", "Hollowbrook Gate", "Ivybridge Row", "Juniper Mews"]
COMMITTEES = ["audit", "finance", "safety", "planning", "procurement", "operations"]
DEPARTMENTS = ["Research Operations", "Customer Success", "Field Engineering", "Supply Planning",
               "Regional Finance", "Quality Assurance", "Facilities", "Legal Affairs"]
TITLES = ["Director of Operations", "Chief Financial Officer", "Regional Manager", "General Counsel",
          "Head of Procurement", "Facilities Lead"]
FILLER = [
    "We appreciate the cooperation shown by all parties during this process.",
    "Please review the enclosed materials at your earliest convenience.",
    "Our records indicate that all prior correspondence has been filed.",
    "Further details will be provided at the next scheduled meeting.",
    "Any questions may be directed to the administrative office.",
    "The attached schedule outlines the remaining steps and responsibilities.",
    "All parties are reminded that the usual notice requirements still apply.",
    "We look forward to continuing our productive working relationship.",
]
ABSENT_PLACES = ["Zenith Quay", "Obsidian Row", "Pelican Court"]
ABSENT_PROJECTS = ["Pinecrest Spur", "Quartzvale Mews", "Rookwood Landing"]
ABSENT_NAMES = [("Zoltan", "Ferreira"), ("Odalys", "Brandt"), ("Emeka", "Lindholm")]

DOC_TYPES = ["invoice", "letter", "form", "memo"]


@dataclass
class RenderedLine:
    words: list[tuple[str, tuple[float, float, float, float]]]  # text, px bbox

    @property
    def text(self) -> str:
        return " ".join(w for w, _ in self.words)

    @property
    def bbox(self) -> tuple[float, float, float, float]:
        xs0 = [b[0] for _, b in self.words]
        ys0 = [b[1] for _, b in self.words]
        xs1 = [b[2] for _, b in self.words]
        ys1 = [b[3] for _, b in self.words]
        return (min(xs0), min(ys0), max(xs1), max(ys1))


class Page:
    def __init__(self, fonts: dict[int, ImageFont.FreeTypeFont]):
        self.img = Image.new("L", (PAGE_W, PAGE_H), 255)
        self.draw = ImageDraw.Draw(self.img)
        self.fonts = fonts
        self.lines: list[RenderedLine] = []
        self.y = 80.0

    def font(self, size: int) -> ImageFont.FreeTypeFont:
        if size not in self.fonts:
            self.fonts[size] = ImageFont.load_default(size=size)
        return self.fonts[size]

    def _draw_words(self, text: str, x: float, y: float, size: int):
        font = self.font(size)
        words = []
        for word in text.split():
            bbox = self.draw.textbbox((x, y), word, font=font)
            self.draw.text((x, y), word, font=font, fill=0)
            words.append((word, (float(bbox[0]), float(bbox[1]), float(bbox[2]), float(bbox[3]))))
            x += font.getlength(word + " ")
        return words

    def line(self, text: str, x: float = MARGIN_X, size: int = 20, gap: int = 14) -> RenderedLine:
        words = self._draw_words(text, x, self.y, size)
        rl = RenderedLine(words)
        self.lines.append(rl)
        self.y += size + gap
        return rl

    def row(self, left: str, right: str, x_right: float = 600, size: int = 20, gap: int = 14) -> RenderedLine:
        words = self._draw_words(left, MARGIN_X, self.y, size) + self._draw_words(right, x_right, self.y, size)
        rl = RenderedLine(words)
        self.lines.append(rl)
        self.y += size + gap
        return rl

    def paragraph(self, text: str, size: int = 20, gap: int = 12) -> list[RenderedLine]:
        font = self.font(size)
        out, current = [], []
        for word in text.split():
            trial = " ".join(current + [word])
            if current and font.getlength(trial) > MAX_TEXT_W:
                out.append(self.line(" ".join(current), size=size, gap=gap))
                current = [word]
            else:
                current.append(word)
        if current:
            out.append(self.line(" ".join(current), size=size, gap=gap))
        self.y += 8
        return out

    def skip(self, px: int) -> None:
        self.y += px

    def rule(self) -> None:
        y = self.y + 2
        self.draw.line([(MARGIN_X, y), (PAGE_W - MARGIN_X, y)], fill=0, width=1)
        self.y += 12

    def footer(self, text: str) -> None:
        font = self.font(15)
        self.draw.text((MARGIN_X, PAGE_H - 70), text, font=font, fill=90)

    def find_line(self, needle: str) -> RenderedLine:
        for line in self.lines:
            if needle in line.text:
                return line
        raise ValueError(f"no rendered line contains {needle!r}")

    def finish(self, rng: random.Random) -> Image.Image:
        arr = np.asarray(self.img, dtype=np.float32)
        noise = np.random.default_rng(rng.randrange(2**31)).normal(0, 5.0, arr.shape)
        arr = np.clip(arr + noise, 0, 255).astype(np.uint8)
        return Image.fromarray(arr).filter(ImageFilter.GaussianBlur(radius=0.45))


@dataclass
class DocSpec:
    doc_id: str
    doc_type: str
    access_group: str
    pages: list[Page] = field(default_factory=list)
    questions: list[dict] = field(default_factory=list)


def _norm_bbox(b: tuple[float, float, float, float]) -> list[float]:
    return [round(b[0] / PAGE_W, 5), round(b[1] / PAGE_H, 5), round(b[2] / PAGE_W, 5), round(b[3] / PAGE_H, 5)]


def _fmt_date(d: date) -> str:
    return f"{d.strftime('%B')} {d.day}, {d.year}"


def _rand_date(rng: random.Random) -> date:
    return date(2024, 1, 1) + timedelta(days=rng.randrange(0, 730))


def _money(x: float) -> str:
    return f"${x:,.2f}"


def _sample_unique(items: list, rng: random.Random, n: int) -> list:
    if n > len(items):
        raise ValueError(f"synthetic pool exhausted: need {n} unique values but only {len(items)} exist")
    return rng.sample(items, n)


def _question(doc: DocSpec, text: str, answer: str, page_idx: int, line: RenderedLine, evidence_type: str) -> dict:
    return {
        "doc_id": doc.doc_id,
        "question": text,
        "answers": [answer],
        "answer_page": page_idx + 1,
        "gold_bbox": _norm_bbox(line.bbox),
        "evidence_type": evidence_type,
        "visual_dependency": "text_sufficient",
        "label_source": "generator",
        "kind": "answerable",
        "access_group": doc.access_group,
    }


def build_invoice(doc: DocSpec, rng: random.Random, ctx: dict) -> None:
    company = ctx["company"]
    number = f"INV-{ctx['number']}"
    client = ctx["client"]
    services = _sample_unique(SERVICES, rng, rng.randint(3, 4))
    amounts = [round(rng.uniform(300, 4800), 2) for _ in services]
    total = round(sum(amounts), 2)

    p1 = Page(ctx["fonts"])
    p1.line("INVOICE", size=30, gap=18)
    p1.line(company, size=22, gap=18)
    p1.line(f"Invoice number: {number}")
    date_line = p1.line(f"Date: {_fmt_date(_rand_date(rng))}")
    bill_line = p1.line(f"Bill to: {client}")
    p1.skip(14)
    p1.row("Description", "Amount")
    p1.rule()
    row_lines = []
    for service, amount in zip(services, amounts):
        row_lines.append(p1.row(service, _money(amount)))
    p1.footer("Page 1 of 2")

    p2 = Page(ctx["fonts"])
    p2.line(f"{company} - Invoice {number}", size=16, gap=24)
    p2.line("Payment terms: Net 30 days from the invoice date.")
    total_line = p2.line(f"Total amount due: {_money(total)}")
    p2.line(f"Remit payment to {company} Accounts Receivable.")
    p2.footer("Page 2 of 2")
    doc.pages = [p1, p2]

    doc.questions += [
        _question(doc, f"What is the total amount due on invoice {number}?", _money(total), 1, total_line, "form"),
        _question(doc, f"What is the amount for {services[0]} on invoice {number}?", _money(amounts[0]), 0,
                  row_lines[0], "table"),
        _question(doc, f"Who is invoice {number} billed to?", client, 0, bill_line, "form"),
    ]
    ctx["used_invoice"] = number


def build_letter(doc: DocSpec, rng: random.Random, ctx: dict) -> None:
    company, subject = ctx["company"], ctx["subject"]
    recipient, signer = ctx["person"], ctx["signer"]
    when = _fmt_date(_rand_date(rng))
    fillers = rng.sample(FILLER, 5)

    p1 = Page(ctx["fonts"])
    p1.line(company, size=26, gap=20)
    date_line = p1.line(f"Date: {when}")
    p1.line(f"To: {recipient}")
    p1.line(f"Re: {subject}")
    p1.skip(10)
    p1.paragraph(" ".join(fillers[:3]))
    p1.footer("Page 1 of 2")

    p2 = Page(ctx["fonts"])
    p2.line(f"{company} - Re: {subject}", size=16, gap=24)
    p2.paragraph(" ".join(fillers[3:]))
    p2.line("Sincerely,", gap=20)
    sign_line = p2.line(f"Signed by: {signer}")
    p2.line(f"Title: {rng.choice(TITLES)}")
    p2.footer("Page 2 of 2")
    doc.pages = [p1, p2]

    doc.questions += [
        _question(doc, f"Who signed the letter about {subject}?", signer, 1, sign_line, "form"),
        _question(doc, f"What is the date of the letter about {subject}?", when, 0, date_line, "form"),
    ]


def build_form(doc: DocSpec, rng: random.Random, ctx: dict) -> None:
    company, name = ctx["company"], ctx["person"]
    emp_id = f"E-{ctx['number']}"
    dept, start = rng.choice(DEPARTMENTS), _fmt_date(_rand_date(rng))

    p1 = Page(ctx["fonts"])
    p1.line("EMPLOYEE ONBOARDING FORM", size=26, gap=18)
    p1.line(company, size=22, gap=24)
    p1.line(f"Applicant name: {name}")
    id_line = p1.line(f"Employee ID: {emp_id}")
    dept_line = p1.line(f"Department: {dept}")
    start_line = p1.line(f"Start date: {start}")
    p1.line(f"Approved by: {ctx['signer']}")
    p1.skip(16)
    p1.paragraph("By signing below the applicant confirms that the information above is accurate.")
    p1.footer("Page 1 of 1")
    doc.pages = [p1]

    doc.questions += [
        _question(doc, f"What is the employee ID of {name}?", emp_id, 0, id_line, "form"),
        _question(doc, f"What is the department of {name}?", dept, 0, dept_line, "form"),
        _question(doc, f"What is the start date of {name}?", start, 0, start_line, "form"),
    ]


def build_memo(doc: DocSpec, rng: random.Random, ctx: dict) -> None:
    company, project = ctx["company"], ctx["project"]
    committee = f"{rng.choice(COMMITTEES)} committee"
    budget, deadline = _money(rng.randrange(12, 96) * 1000), _fmt_date(_rand_date(rng))
    fillers = rng.sample(FILLER, 4)

    p1 = Page(ctx["fonts"])
    p1.line("MEMORANDUM", size=28, gap=18)
    p1.line(company, size=22, gap=18)
    p1.line(f"From: {ctx['signer']}")
    p1.line(f"Subject: {project} project update", gap=22)
    budget_lines = p1.paragraph(f"The {committee} approved a budget of {budget} for the {project} project.")
    p1.paragraph(fillers[0] + " " + fillers[1])
    p1.footer("Page 1 of 2")

    p2 = Page(ctx["fonts"])
    p2.line(f"{company} - {project} project memo", size=16, gap=24)
    deadline_lines = p2.paragraph(f"The {project} project deadline is {deadline}.")
    p2.paragraph(fillers[2] + " " + fillers[3])
    p2.line(f"Prepared by: {ctx['signer']}")
    p2.footer("Page 2 of 2")
    doc.pages = [p1, p2]

    budget_line = next(line for line in budget_lines if budget in line.text)
    deadline_line = next(line for line in deadline_lines if deadline.split()[0] in line.text)
    doc.questions += [
        _question(doc, f"What budget did the {committee} approve for the {project} project?", budget, 0,
                  budget_line, "prose"),
        _question(doc, f"What is the deadline for the {project} project?", deadline, 1, deadline_line, "prose"),
    ]


BUILDERS = {"invoice": build_invoice, "letter": build_letter, "form": build_form, "memo": build_memo}


def _split_for(doc_id: str) -> str:
    return "dev" if int(hashlib.sha1(doc_id.encode()).hexdigest()[:8], 16) % 2 == 0 else "heldout"


def generate_corpus(out_dir: str | Path, seed: int = 7, n_docs: int = 20, restricted_fraction: float = 0.2) -> dict:
    out = Path(out_dir)
    if out.exists():
        for child in sorted(out.rglob("*"), reverse=True):
            if child.is_file():
                child.unlink()
            else:
                child.rmdir()
    out.mkdir(parents=True, exist_ok=True)
    rng = random.Random(seed)

    companies = _sample_unique([f"{a} {b}" for a in COMPANY_FIRST for b in COMPANY_LAST], rng, n_docs)
    people = _sample_unique([f"{a} {b}" for a in FIRST_NAMES for b in LAST_NAMES], rng, n_docs * 2)
    subjects = _sample_unique([f"{p} {t}" for p in LETTER_PLACES for t in LETTER_TOPICS], rng, n_docs)
    projects = _sample_unique(MEMO_PROJECTS, rng, max(1, n_docs // 4 + 1))
    numbers = _sample_unique(list(range(1000, 9000)), rng, n_docs)
    n_restricted = round(n_docs * restricted_fraction)
    restricted = set(rng.sample(range(n_docs), n_restricted))

    fonts: dict[int, ImageFont.FreeTypeFont] = {}
    questions: list[dict] = []
    project_iter = iter(projects)
    doc_meta = []
    for i in range(n_docs):
        doc_id = f"doc_{i:03d}"
        doc_type = DOC_TYPES[i % len(DOC_TYPES)]
        doc = DocSpec(doc_id, doc_type, "restricted" if i in restricted else "demo")
        ctx = {"fonts": fonts, "company": companies[i], "person": people[2 * i], "signer": people[2 * i + 1],
               "client": companies[(i + 1) % n_docs], "subject": subjects[i], "number": numbers[i]}
        if doc_type == "memo":
            ctx["project"] = next(project_iter)
        doc_rng = random.Random(f"{seed}-{doc_id}")
        BUILDERS[doc_type](doc, doc_rng, ctx)

        doc_dir = out / doc_id
        (doc_dir / "pages").mkdir(parents=True)
        (doc_dir / "ocr").mkdir()
        for n, page in enumerate(doc.pages, 1):
            page.finish(doc_rng).save(doc_dir / "pages" / f"{n:03d}.png")
            sidecar = {
                "page": n, "width": PAGE_W, "height": PAGE_H,
                "lines": [{"line": li, "words": [{"text": w, "bbox": _norm_bbox(b)} for w, b in line.words]}
                          for li, line in enumerate(page.lines)],
            }
            (doc_dir / "ocr" / f"{n:03d}.json").write_text(json.dumps(sidecar))
        meta = {"doc_id": doc_id, "doc_type": doc_type, "access_group": doc.access_group, "n_pages": len(doc.pages)}
        (doc_dir / "meta.json").write_text(json.dumps(meta))
        doc_meta.append(meta)
        for q in doc.questions:
            q["split"] = _split_for(doc_id)
            questions.append(q)

    # Unanswerable questions: entities that exist nowhere in the corpus.
    absent = [
        f"What is the total amount due on invoice INV-{9000 + n}?" for n in (137, 482)
    ] + [f"Who signed the letter about {place} lease renewal?" for place in ABSENT_PLACES[:2]] + [
        f"What is the employee ID of {a} {b}?" for a, b in ABSENT_NAMES[:2]
    ] + [f"What budget did the audit committee approve for the {p} project?" for p in ABSENT_PROJECTS[:2]]
    for j, text in enumerate(absent):
        questions.append({
            "doc_id": None, "question": text, "answers": [], "answer_page": None, "gold_bbox": None,
            "evidence_type": "none", "visual_dependency": "text_sufficient", "label_source": "generator",
            "kind": "unanswerable", "access_group": None, "split": "dev" if j % 2 == 0 else "heldout",
        })

    for n, q in enumerate(questions):
        q["qid"] = f"q{n:03d}"
    with open(out / "questions.jsonl", "w") as fh:
        for q in questions:
            fh.write(json.dumps(q) + "\n")

    digest = hashlib.sha256()
    for path in sorted(out.rglob("*")):
        if path.is_file():
            digest.update(str(path.relative_to(out)).encode())
            digest.update(path.read_bytes())
    manifest = {"seed": seed, "n_docs": n_docs, "restricted_fraction": restricted_fraction,
                "documents": doc_meta, "n_questions": len(questions), "content_sha256": digest.hexdigest(),
                "note": "Synthetic corpus with generator labels; not MP-DocVQA."}
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2))
    return manifest
