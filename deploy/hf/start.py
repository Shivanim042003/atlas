"""Container start-up: build the guest account from secrets, then serve. Nothing secret is stored in the image."""
import os
import sys

from atlas.auth import MIN_PASSWORD_CHARS, User, UserStore, hash_password
from atlas.cli import main
from atlas.config import load_config

CONFIG = os.environ.get("ATLAS_DEPLOY_CONFIG", "configs/deploy.toml")


def prepare() -> None:
    pw = os.environ.get("ATLAS_GUEST_PASSWORD", "")
    if len(pw) < MIN_PASSWORD_CHARS:
        sys.exit(f"Set the ATLAS_GUEST_PASSWORD secret ({MIN_PASSWORD_CHARS}+ characters).")
    if not os.environ.get("OPENROUTER_API_KEY"):
        sys.exit("Set the OPENROUTER_API_KEY secret.")
    store = UserStore(load_config(CONFIG).auth.users_file)
    store.save({"guest": User("guest", "viewer", ["public"], hash_password(pw))})   # rebuilt on every start


if __name__ == "__main__":
    prepare()
    sys.exit(main(["--config", CONFIG, "serve", "--host", "0.0.0.0", "--port", os.environ.get("PORT", "7860")]))