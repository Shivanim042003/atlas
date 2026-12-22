# Deployment notes

**Status: the container files are written but the image has not been built or run** (no Docker daemon was available while
building). What was verified: a clean `pip install .` into a fresh virtual environment, then the same steps as
`docker/entrypoint.sh` (generate corpus, ingest, serve), `/health`, token auth (401 without a token) and the viewer.

## Hugging Face Spaces (free CPU, Docker)

```powershell
py -m pip install huggingface_hub
py -c "from huggingface_hub import login; login()"     # paste a WRITE token from huggingface.co/settings/tokens
py scripts\deploy_hf.py --dry-run                      # check what will be uploaded
py scripts\deploy_hf.py                                # creates a PRIVATE Space <you>/atlas-demo and uploads
```

The Space builds the Dockerfile, creates the synthetic corpus on first start and serves the viewer on port 7860. The
script makes the Space private by default; `--public` or the Space settings change that. The demo runs in dev-header
mode (the viewer's scope selector sends the group), so anyone who can open it can claim the `restricted` group: it holds
only synthetic documents, and nothing real should be uploaded. The rate limit (120 per minute) is shared by all visitors
because the host proxy hides client addresses. Free Spaces sleep when idle and rebuild the index on restart.

## Your own documents (local only)

```powershell
py -m pip install pymupdf pillow
py scripts\import_docs.py C:\path\to\my_docs            # PDFs and images -> data\real\corpus
py -m atlas --config configs\real.toml ingest
py -m atlas --config configs\real.toml serve              # http://127.0.0.1:8000
```

Web pages: add `--urls urls.txt` (one URL per line) or drop saved `.html` files in the folder; this needs
`py -m pip install playwright` and `py -m playwright install chromium` once.

Keep real documents off the public Space: its access control is a demonstration (the browser declares its group).
To host real documents, run the container privately with `ATLAS_REQUIRE_AUTH=1` and `ATLAS_API_TOKENS` set.

## Login (accounts, not a dropdown)

With `[auth] enabled = true` (set in `configs/finance.toml`) users sign in with a username and password. The server looks up
their account and fixes their groups; the browser holds only an opaque session cookie (HttpOnly, SameSite=Strict) and cannot
claim a group. Sessions end after 15 minutes without use and after 2 hours in all; five wrong passwords lock an account for
five minutes. Deleting documents through the API needs the role `admin`.

```powershell
py scripts\manage_users.py add dana --role executive --groups public,strategy,executive   # prompts for a password
py scripts\manage_users.py add sam  --role analyst   --groups public,strategy
py scripts\manage_users.py add gia  --role guest     --groups public
py scripts\manage_users.py list
py -m atlas --config configs\finance.toml serve
```

Accounts are stored in `data\finance\users.json` (password hashes only; git ignores `data\`). Serve over HTTPS and set
`secure_cookie = true` before exposing it beyond your own machine. Not included: sign-up, password reset, two-factor login,
single sign-on, per-page permissions.

## Container

```bash
docker build -t atlas .
docker run -p 7860:7860 \
  -e ATLAS_API_TOKENS='{"change-me-demo": ["demo"], "change-me-admin": ["demo", "restricted"]}' \
  -e ATLAS_REQUIRE_AUTH=1 atlas
```

First start builds the synthetic demo corpus and index (about a minute), then serves on `$PORT`.

## Before exposing it to anyone

- **Authorization.** Without `ATLAS_API_TOKENS` the server trusts the `X-Atlas-Groups` header, so anyone can claim any
  group. Always set tokens (and `ATLAS_REQUIRE_AUTH=1`, which refuses to start without them). Tokens map to groups on
  the server; the header is ignored in token mode. Tokens live in the environment, never in config files.
- **Rate limit.** `ATLAS_RATE_LIMIT_PER_MIN=60` (per client address; behind a proxy, configure it to pass the real address).
- **External calls.** Hosted LLM or embedding calls send document text to a third party, including restricted documents
  at ingest. They stay disabled unless `ATLAS_ALLOW_EXTERNAL=1`. Keys come from `ATLAS_LLM_API_KEY` and
  `ATLAS_EMBED_API_KEY`; embeddings also need `ATLAS_EMBED_BASE_URL`.
- **Concurrency.** One lock serializes queries, ingests and deletes over a single SQLite connection. Fine for a demo,
  not a design for many concurrent users.
- **Storage.** SQLite and a local directory. On free hosts with ephemeral disks, the index rebuilds on every restart.

## Free-tier hosting

Not tried. Any container host with a persistent disk and roughly 1 GB of memory should run the extractive/hashing build.
The learned-encoder and SigLIP options need several hundred MB to 1 GB more and a model download, which free tiers
often cannot hold. The earlier plan's Qdrant / Neon / R2 stack is not implemented; `Store` and `LocalObjectStore` are the
seams where it would go.

## Language-model reader (optional)

The default reader quotes one sentence. `configs/finance_llm.toml` switches to `llm_grounded`: a language model writes
the answer from numbered evidence lines and names the lines it used. Retrieval, routing and the access mask are
unchanged, and every answer still passes citation validation: each figure in the answer must appear in the cited lines,
otherwise the answer is refused. Only documents in `llm_groups` (default `public`) are ever sent to the model; questions
whose evidence includes strategy or executive text are read by the local extractive reader. If the model is unreachable
the local reader answers instead.

**Ollama (local, nothing leaves the PC):** install Ollama, run `ollama pull qwen2.5:7b-instruct`, keep it running, then
`py -m atlas --config configs\finance_llm.toml serve`. No key and no opt-in are needed for localhost.

**OpenRouter (hosted):** set `base_url`, `model` and `api_key_env` in the config, then in the same PowerShell window
`$env:OPENROUTER_API_KEY = Read-Host "key"; $env:ATLAS_ALLOW_EXTERNAL = "1"`. Never put the key in a file or in git.

Compare readers with the same question set: `py scripts\eval_finance.py --config configs\finance_llm.toml --out artifacts\finance_llm`.