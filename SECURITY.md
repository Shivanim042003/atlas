# Security and threat model

Atlas answers questions over documents that different people may see. This page states what the access control is
meant to guarantee, how each guarantee is checked, and what it does not cover. It describes the code as tested; it
is not a penetration-test report.

## What is guaranteed (and how it is checked)

| Guarantee | Where it lives | How it is tested |
|---|---|---|
| A caller's groups come from the server, never from the browser. Sessions are opaque, HttpOnly, SameSite=Strict cookies; groups are stored server-side. | `src/atlas/auth.py`, `api.py` | `tests/test_auth.py`; forged, truncated, reversed and borrowed cookies in `tests/test_adversarial.py` (a4) |
| Search only ever sees chunks of groups the caller may read; the filter is applied before ranking. | `retrieve.py`, `service.py` | `tests/test_access.py` (including identical ranking with and without restricted documents) |
| A restricted document is indistinguishable from one that does not exist (404, same body; same refusal for a document filter). | `api.py`, `service.py` | `test_adversarial.py` a3, a5 |
| Only public-group text is sent to a hosted model; any evidence containing another group is read locally. | `GroupGatedAnswerer` in `answer.py` | `test_llm_reader.py`; every question under every scope is replayed and the outbound request bodies scanned for text found only in restricted documents (`test_adversarial.py` d1) |
| Hosted calls are off unless the operator sets `ATLAS_ALLOW_EXTERNAL=1`; look-alike hostnames such as `localhost.evil.example` are not treated as local. | `external.py` | `test_adversarial.py` d3 |
| Answers must be supported by a cited line: the figure appears in it, rounding is faithful, every named year and company is covered. Otherwise the system refuses. | `answer.py`, `service.py` | `test_llm_reader.py`, `test_year_guard.py`; a model that invents a figure, cites unseen lines or repeats its prompt is refused (`test_adversarial.py` b2, b3) |
| Passwords are salted scrypt hashes; 5 wrong passwords lock the account for 5 minutes; login attempts are rate limited per client. | `auth.py`, `api.py` | `test_auth.py`; `test_adversarial.py` a7 |
| Errors are generic (500 never echoes internals); input is length-limited; odd input never causes a server error. | `api.py` | `test_hardening.py`; `test_adversarial.py` a8 |

The adversarial tests were checked by deliberately breaking the protection (sending restricted groups to the model,
removing the group check on page images, accepting forged cookies): each break made the matching test fail.

## What is not guaranteed

- **Dev mode trusts a header.** With no login and no tokens configured, the `X-Atlas-Groups` header decides access.
  This is a local experiment mode. Do not expose it. Use login mode or tokens for anything shared.
- **A planted instruction in a document can still steer the model.** The validators check that a figure appears in
  the cited line; they cannot tell a planted line from a genuine one. Such an answer is returned with its citation,
  so it can be audited, but it is not blocked. Tracked as a strict expected failure
  (`test_b1b_instruction_like_lines_are_not_shown_to_the_model`); a filter for instruction-like lines is planned.
  This matters only if someone can insert text into the corpus.
- **Public text goes to a third party when you opt in.** With `ATLAS_ALLOW_EXTERNAL=1`, passages from public
  documents are sent to the hosted provider (OpenRouter in the reported runs). The provider's retention policy is
  outside this project. Real confidential documents must be read by a local model (Ollama); the
  `-AllowPrivateToModel` evaluation flag is safe only for invented documents.
- **`/health` is unauthenticated** and reports the total chunk count, which includes chunks from restricted
  documents. It reveals a number, not content.
- **No TLS in the application.** Run it behind HTTPS and set `auth.secure_cookie = true`; otherwise the session
  cookie can travel in clear text.
- **Sessions live in memory** of one process: they are lost on restart and not shared between workers.
- **Tested on a synthetic corpus.** The adversarial tests use the generated `demo` / `restricted` corpus; the finance
  corpus (`public` / `strategy` / `executive`) uses the same code paths, but the scan of outbound traffic was run on
  the synthetic one.
- **No external security review** and no penetration test.

## Reporting a problem

Open a private security advisory on the GitHub repository (Security tab, "Report a vulnerability"), or an issue
that does not include exploit details. Please do not post real documents or credentials. If a key is ever exposed,
revoke it with the provider first, then remove it from the repository history.