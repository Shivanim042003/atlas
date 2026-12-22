# Demo script (about 90 seconds)

For recording a screen capture or showing the project live. Run `py -m atlas gen-corpus ; py -m atlas ingest ;
py -m atlas serve` first and open http://127.0.0.1:8000/. This uses the synthetic corpus, so nothing on screen is
real data.

1. **Pick the scope `demo` in the dropdown at the top and ask (10 s).** Query: `What is the employee ID of Priya
   Varga?` Show the answer `E-4425` and the highlighted line on the page image. Say: every answer carries the
   page, the line and the box it came from.
2. **Ask something that is not in the documents (10 s).** Query: `What is the CEO's favourite colour?` Show the
   refusal and its reason. Say: it refuses instead of guessing.
3. **Show the access control (30 s).** Ask `What is the employee ID of Daniel Whitfield?` with scope `demo`: refusal.
   Switch the scope dropdown to `demo + restricted` and ask again: answer `E-1321` from `doc_010`. Say: a caller without the group gets exactly
   the answer they would get if the person did not exist, so refusals reveal nothing.
4. **Show the evidence that it holds up (20 s).** Open `docs/FAILURES.md` or the README results table: held-out
   question sets, confidence intervals, 0 leaks in every run, 32 adversarial tests, and a failure analysis that lists
   what still goes wrong.
5. **Close (10 s).** Competitor analysis on real 10-Ks is the use case; this is the same pipeline on public filings.

Tips: record at 1280x720, keep the browser zoom at 125%, and do not show `.env`, terminal history with keys, or
`configs\finance_llm_run.toml`.
