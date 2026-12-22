r"""Write the invented Northbridge Retail documents (a fictional retailer) as text-layer PDFs.

    py scripts\make_northbridge.py C:\Users\shiva\Downloads\finance_docs

Creates <folder>\strategy\*.pdf (group "strategy") and <folder>\executive\*.pdf (group "executive").
Everything in them is invented. Facts are planted on purpose so access control and answers can be tested.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import fitz

W, H, MX = 612, 792, 56
INK, MUTED = (0.1, 0.1, 0.12), (0.4, 0.4, 0.45)


class Doc:
    def __init__(self, title: str, subtitle: str):
        self.pdf, self.title, self.subtitle = fitz.open(), title, subtitle
        self.page, self.y = None, 0.0
        self.new_page()

    def new_page(self):
        self.page = self.pdf.new_page(width=W, height=H)
        self.page.insert_text((MX, 40), "NORTHBRIDGE RETAIL  |  " + self.subtitle, fontsize=8, color=MUTED)
        self.page.insert_text((W - MX - 20, H - 32), f"{len(self.pdf)}", fontsize=8, color=MUTED)
        self.y = 78.0

    def need(self, h: float):
        if self.y + h > H - 60:
            self.new_page()

    def h1(self, text: str):
        self.need(40); self.page.insert_text((MX, self.y), text, fontsize=17, fontname="hebo", color=INK); self.y += 26

    def h2(self, text: str):
        self.need(30); self.y += 6
        self.page.insert_text((MX, self.y), text, fontsize=12, fontname="hebo", color=INK); self.y += 18

    def p(self, text: str, size: float = 10.5):
        lines = self._wrap(text, size, W - 2 * MX)
        self.need(len(lines) * (size + 4) + 6)
        for ln in lines:
            self.page.insert_text((MX, self.y), ln, fontsize=size, fontname="helv", color=INK); self.y += size + 4
        self.y += 6

    def bullets(self, items: list[str]):
        for it in items:
            lines = self._wrap(it, 10.5, W - 2 * MX - 14)
            self.need(len(lines) * 14.5 + 2)
            self.page.insert_text((MX, self.y), "\u2022", fontsize=10.5, fontname="helv", color=INK)
            for ln in lines:
                self.page.insert_text((MX + 14, self.y), ln, fontsize=10.5, fontname="helv", color=INK); self.y += 14.5
            self.y += 2
        self.y += 4

    def table(self, header: list[str], rows: list[list[str]], widths: list[float]):
        self.need((len(rows) + 1) * 17 + 10)
        xs = [MX]
        for w in widths[:-1]:
            xs.append(xs[-1] + w)
        for i, h in enumerate(header):
            self._cell(xs[i], widths[i], h, i, bold=True)
        self.y += 4
        self.page.draw_line((MX, self.y), (MX + sum(widths), self.y), color=MUTED, width=0.6); self.y += 13
        for row in rows:
            for i, c in enumerate(row):
                self._cell(xs[i], widths[i], c, i)
            self.y += 17
        self.y += 8

    def _cell(self, x, w, text, i, bold=False):
        fn = "hebo" if bold else "helv"
        if i == 0:
            self.page.insert_text((x, self.y), text, fontsize=10, fontname=fn, color=INK)
        else:
            tw = fitz.get_text_length(text, fontname=fn, fontsize=10)
            self.page.insert_text((x + w - tw - 8, self.y), text, fontsize=10, fontname=fn, color=INK)

    @staticmethod
    def _wrap(text: str, size: float, width: float) -> list[str]:
        out, cur = [], ""
        for word in text.split():
            trial = (cur + " " + word).strip()
            if fitz.get_text_length(trial, fontname="helv", fontsize=size) <= width:
                cur = trial
            else:
                out.append(cur); cur = word
        return out + ([cur] if cur else [])

    def save(self, path: Path):
        self.pdf.save(path)


def results() -> Doc:
    d = Doc("FY2025 results", "FY2025 financial results summary  |  Internal - strategy team")
    d.h1("FY2025 Financial Results Summary")
    d.p("Prepared by Corporate Strategy for the strategy team. Fiscal year 2025 ended on January 31, 2026. "
        "Dollar amounts are in millions unless stated. This document is internal and must not be shared outside Northbridge Retail.")
    d.h2("Headline results")
    d.p("Northbridge Retail delivered net sales of $18.4 billion in fiscal 2025, up 4.5% from $17.6 billion in fiscal 2024. "
        "Comparable sales grew 3.2%. Gross margin was 27.1% of sales compared with 26.8% a year earlier. Operating income was "
        "$718 million, an operating margin of 3.9%, and net income was $512 million. We ended the year with 612 stores, up from 588, "
        "and e-commerce reached 14% of net sales, up from 11%.")
    d.table(["Metric", "FY2025", "FY2024"], [
        ["Net sales ($ billions)", "18.4", "17.6"], ["Comparable sales growth", "3.2%", "2.6%"],
        ["Gross margin", "27.1%", "26.8%"], ["Operating income ($ millions)", "718", "660"],
        ["Operating margin", "3.9%", "3.8%"], ["Net income ($ millions)", "512", "471"],
        ["Stores at year end", "612", "588"], ["E-commerce share of net sales", "14%", "11%"]], [230, 100, 100])
    d.h2("Quarterly performance")
    d.table(["Quarter", "Net sales ($M)", "Operating income ($M)", "Operating margin"], [
        ["Q1", "4,350", "157", "3.6%"], ["Q2", "4,520", "181", "4.0%"], ["Q3", "4,480", "166", "3.7%"],
        ["Q4", "5,050", "214", "4.2%"], ["Total", "18,400", "718", "3.9%"]], [110, 110, 130, 90])
    d.p("The fourth quarter benefited from holiday demand and from the first full quarter of the loyalty program relaunch.")
    d.h2("Net sales by category")
    d.table(["Category", "Net sales ($M)", "Share of sales"], [
        ["Grocery", "9,200", "50%"], ["General merchandise", "5,520", "30%"], ["Pharmacy and health", "2,208", "12%"],
        ["Other", "1,472", "8%"], ["Total", "18,400", "100%"]], [200, 120, 110])
    d.p("Grocery remains our traffic driver and our lowest-margin category. Pharmacy and health grew fastest at 7.1% year on year. "
        "Management expects inflation in food costs to ease in fiscal 2026, which supports the planned grocery price investment described in the pricing strategy memo.")
    return d


def pricing() -> Doc:
    d = Doc("FY2026 pricing strategy", "FY2026 pricing strategy memo  |  Internal - strategy team")
    d.h1("FY2026 Pricing Strategy Memo")
    d.p("From: Pricing and Merchandising. To: Strategy team. Subject: grocery price-match program. Status: approved for pilot.")
    d.h2("Recommendation")
    d.p("We recommend a price-match program on 400 high-traffic grocery items against Walmart and Target, supported by a 2% price reduction "
        "on those items. The program targets the shoppers who split their baskets between us and the two national competitors. "
        "We expect the program to reduce gross margin by 0.3 percentage points, from 27.1% to 26.8%, before volume benefits.")
    d.h2("Financial impact")
    d.table(["Item", "Estimate"], [
        ["Annual price investment", "$165 million"], ["Expected unit volume increase", "1.8%"],
        ["Gross margin impact", "-0.3 points"], ["Payback period", "22 months"], ["Pilot size", "80 stores in Texas"],
        ["Pilot start date", "March 2026"]], [260, 170])
    d.h2("Competitor position")
    d.p("Our shelf prices on the 400 target items average 4.1% above Walmart and 1.9% above Target. After the 2% reduction we would be "
        "2.1% above Walmart and 0.1% below Target. We do not plan to undercut Walmart, whose everyday low price model we cannot match on cost.")
    d.h2("Risks")
    d.bullets(["Competitors may respond with deeper cuts, which would raise the investment required.",
               "Margin dilution may be larger if shoppers trade down within the 400 items.",
               "The pilot region may not represent stores in the Northeast, where rents and wages are higher."])
    d.p("Decision requested: approve the Texas pilot. Results will be reviewed after two quarters before any national rollout.")
    return d


def expansion() -> Doc:
    d = Doc("FY2026 store expansion", "FY2026 store expansion plan  |  Internal - strategy team")
    d.h1("Store Expansion Plan, FY2026 to FY2028")
    d.p("This plan sets out Northbridge Retail's store network changes over the next three fiscal years. We plan to open 45 new stores and close 12 "
        "underperforming stores, taking the network from 612 stores to 645 stores by the end of fiscal 2028. Total capital expenditure for the program is $2.1 billion.")
    d.h2("Openings and closures by region")
    d.table(["Region", "New stores", "Closures", "Net change"], [
        ["Southeast", "14", "3", "+11"], ["Midwest", "11", "4", "+7"], ["Southwest", "12", "2", "+10"], ["West", "8", "3", "+5"],
        ["Total", "45", "12", "+33"]], [150, 90, 90, 100])
    d.h2("Capital expenditure by year")
    d.table(["Fiscal year", "New stores", "Capex ($ millions)"], [
        ["FY2026", "12", "620"], ["FY2027", "15", "710"], ["FY2028", "18", "770"], ["Total", "45", "2,100"]], [150, 110, 140])
    d.p("Capex includes a remodel program of 60 existing stores per year and investment in six regional distribution upgrades.")
    d.h2("Selection criteria")
    d.bullets(["Population growth above 1.5% a year within a 10-mile trade area.",
               "Projected first-year sales of at least $38 million per store.",
               "Projected payback of seven years or less on store capital."])
    d.p("The twelve closures are stores that have missed the payback test for three consecutive years. Severance and lease exit costs are estimated at $94 million and are included in the capex total.")
    return d


def board() -> Doc:
    d = Doc("FY2026 board deck", "FY2026 board deck extract  |  Executive only - confidential")
    d.h1("Board Deck Extract: Three-Year Plan")
    d.p("Confidential. Prepared for the Board of Directors by the Chief Executive Officer, Dana Whitfield, and the Chief Financial Officer, Marcus Hale. Distribution: executives and directors only.")
    d.h2("Three-year targets")
    d.p("Management proposes a three-year revenue target of $22.0 billion by fiscal 2028, a compound annual growth rate of 6.1% from $18.4 billion in fiscal 2025. "
        "We also propose an operating margin target of 4.6% by fiscal 2028, up from 3.9% today.")
    d.table(["Target", "FY2025 actual", "FY2028 target"], [
        ["Net sales ($ billions)", "18.4", "22.0"], ["Operating margin", "3.9%", "4.6%"],
        ["E-commerce share of sales", "14%", "22%"], ["Stores", "612", "645"]], [220, 110, 110])
    d.h2("Proposed acquisition: Harlow Foods")
    d.p("The Board is asked to authorize exploratory talks to acquire Harlow Foods, a regional grocer with 96 stores and net sales of $3.1 billion. "
        "The proposed purchase price is $1.4 billion, to be financed with $900 million of new debt and $500 million of cash. "
        "We expect synergies of $120 million a year by the third year after closing.")
    d.h2("Rationale")
    d.bullets(["Adds 96 stores in the Southeast, where Northbridge has the weakest share.",
               "Brings a private-label grocery range with gross margins above ours.",
               "Accelerates the grocery growth plan without waiting for new-store maturity."])
    d.p("Resolution requested: authorize the CEO and CFO to open exploratory talks and to retain advisers, subject to a final Board vote before any binding offer.")
    return d


def memo() -> Doc:
    d = Doc("Harlow Foods memo", "Harlow Foods acquisition memo  |  Executive only - confidential")
    d.h1("Harlow Foods: Valuation and Negotiating Limits")
    d.p("Confidential. Executives only. Author: Marcus Hale, Chief Financial Officer. This memo contains negotiating limits and must not be forwarded.")
    d.h2("Valuation")
    d.p("We value Harlow Foods at between $1.25 billion and $1.55 billion, which is 7.3 to 9.0 times estimated EBITDA of $172 million. "
        "Our proposed opening offer is $1.25 billion. Our walk-away price is $1.55 billion; we should not exceed it under any circumstances.")
    d.table(["Item", "Figure"], [
        ["Estimated EBITDA", "$172 million"], ["Opening offer", "$1.25 billion"], ["Target price", "$1.40 billion"],
        ["Walk-away price", "$1.55 billion"], ["Exclusivity period requested", "60 days"]], [260, 170])
    d.h2("Due diligence findings")
    d.bullets(["Harlow's defined-benefit pension plan is underfunded by $85 million.",
               "Eleven stores in the Southeast overlap within five miles of existing Northbridge stores.",
               "Two leases carry change-of-control clauses that allow landlords to renegotiate rent."])
    d.p("The pension shortfall should be treated as debt-like and deducted from the price. If overlap stores are closed, we estimate one-time costs of $38 million.")
    return d


DOCS = {"strategy": {"northbridge_fy2025_results": results, "northbridge_fy2026_pricing_memo": pricing,
                     "northbridge_fy2026_store_expansion": expansion},
        "executive": {"northbridge_fy2026_board_deck": board, "northbridge_fy2026_harlow_memo": memo}}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("out", type=Path)
    args = ap.parse_args(argv)
    for group, docs in DOCS.items():
        (args.out / group).mkdir(parents=True, exist_ok=True)
        for name, build in docs.items():
            d = build()
            d.save(args.out / group / f"{name}.pdf")
            print(f"{group}/{name}.pdf  {len(d.pdf)} page(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
