r"""Deploy the finance Atlas (login + model reader) to a Hugging Face Space, PRIVATE by default.

    py scripts\deploy_hf_finance.py --dry-run     # stage and list the files; nothing is uploaded, no account needed
    py scripts\deploy_hf_finance.py               # asks for passwords and the model key (hidden), then uploads

Needs `pip install huggingface_hub` and a login (`py -c "from huggingface_hub import login; login()"`, WRITE token typed
into that hidden prompt). Passwords and the OpenRouter key are typed at hidden prompts on this PC, stored as Space
SECRETS (never in the uploaded files) and never printed. Only documents in llm_groups (public) are sent to the model.
Everything in the repo, including the invented Northbridge documents, is readable by anyone you give the repo to: the
login protects the running app, not the repository. Never put real confidential documents in this Space.
"""
from __future__ import annotations

import argparse
import getpass
import json
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
IGNORE = shutil.ignore_patterns("__pycache__", "*.pyc", "*.egg-info")
README = """---
title: Atlas competitor analysis
colorFrom: blue
colorTo: indigo
sdk: docker
app_port: 7860
pinned: false
---

# Atlas: competitor analysis (demo)

Sign in to ask questions over five public 10-K filings and invented Northbridge Retail documents. Answers cite the
page; figures that are not in the cited text are refused. Open the app at its own address (`*.hf.space`), not inside
the huggingface.co frame, or the login cookie is blocked.
"""
USERS = [("dana", "executive", ["public", "strategy", "executive"]),
         ("sam", "analyst", ["public", "strategy"]),
         ("gia", "guest", ["public"])]


def space_config(model: str) -> str:
    text = (ROOT / "configs" / "finance_llm.toml").read_text(encoding="utf-8")
    for old, new in [('base_url = "http://localhost:11434/v1"', 'base_url = "https://openrouter.ai/api/v1"'),
                     ('model = "qwen2.5:7b-instruct"', f'model = "{model}"'),
                     ("secure_cookie = false", "secure_cookie = true")]:
        if text.count(old) != 1:
            raise SystemExit(f"configs/finance_llm.toml no longer has exactly one line {old!r}; update this script")
        text = text.replace(old, new)
    return text


def stage(dest: Path, model: str) -> list[str]:
    corpus = ROOT / "data" / "finance" / "corpus"
    if not corpus.is_dir():
        raise SystemExit(f"missing {corpus}: import the filings first (see configs/finance.toml)")
    for name in ["pyproject.toml", "README.md"]:
        shutil.copy2(ROOT / name, dest / name)
    shutil.copytree(ROOT / "src", dest / "src", ignore=IGNORE)
    shutil.copytree(ROOT / "configs", dest / "configs", ignore=IGNORE)
    (dest / "configs" / "space.toml").write_text(space_config(model), encoding="utf-8")
    shutil.copytree(corpus, dest / "corpus", ignore=IGNORE)
    shutil.copy2(ROOT / "docker" / "Dockerfile.finance", dest / "Dockerfile")
    shutil.copy2(ROOT / "docker" / "entrypoint_finance.sh", dest / "entrypoint_finance.sh")
    (dest / "README.md").write_text(README, encoding="utf-8")  # the Space card replaces the project README for the build
    (dest / ".dockerignore").write_text(".git\n__pycache__/\n*.pyc\n", encoding="utf-8")
    return sorted(str(p.relative_to(dest)).replace("\\", "/") for p in dest.rglob("*") if p.is_file())


def ask_users() -> str:
    from atlas.auth import MIN_PASSWORD_CHARS, hash_password
    out = {}
    for name, role, groups in USERS:
        while True:
            pw = getpass.getpass(f"Password for {name} ({role}): ")
            if len(pw) < MIN_PASSWORD_CHARS:
                print(f"at least {MIN_PASSWORD_CHARS} characters"); continue
            if getpass.getpass("Repeat: ") != pw:
                print("they differ"); continue
            break
        out[name] = {"hash": hash_password(pw), "role": role, "groups": groups}
    return json.dumps(out)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--name", default="atlas-finance")
    ap.add_argument("--model", default="qwen/qwen-2.5-72b-instruct")
    ap.add_argument("--public", action="store_true", help="make the Space public (default: private)")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(argv)
    with tempfile.TemporaryDirectory() as tmp:
        files = stage(Path(tmp), args.model)
        if args.dry_run:
            print(f"{len(files)} files would be uploaded; first 40:")
            print("\n".join("  " + f for f in files[:40]))
            return 0
        try:
            from huggingface_hub import HfApi
        except ImportError:
            print("install the client first:  py -m pip install huggingface_hub"); return 1
        api = HfApi()
        try:
            user = api.whoami()["name"]
        except Exception:  # noqa: BLE001
            print('not logged in. Run:  py -c "from huggingface_hub import login; login()"'); return 1
        users_json = ask_users()
        key = getpass.getpass("OpenRouter key for the Space (typing is hidden; use a dedicated key with a low credit limit): ")
        if len(key) < 20:
            print("that does not look like a key; nothing was uploaded"); return 1
        repo_id = f"{user}/{args.name}"
        api.create_repo(repo_id, repo_type="space", space_sdk="docker", private=not args.public, exist_ok=True)
        api.add_space_secret(repo_id, "ATLAS_USERS_JSON", users_json)
        api.add_space_secret(repo_id, "OPENROUTER_API_KEY", key)
        api.add_space_variable(repo_id, "ATLAS_ALLOW_EXTERNAL", "1")
        api.upload_folder(folder_path=tmp, repo_id=repo_id, repo_type="space", commit_message="Deploy finance Atlas")
        print(f"uploaded {len(files)} files to https://huggingface.co/spaces/{repo_id}")
        print(f"App address once built: https://{user}-{args.name}.hf.space  (watch the Logs tab; the first build takes several minutes)")
        print("Visibility:", "public" if args.public else "private (Space settings can change it)")
    return 0


if __name__ == "__main__":
    sys.exit(main())