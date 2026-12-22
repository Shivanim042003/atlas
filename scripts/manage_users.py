r"""Create and manage Atlas login accounts. Passwords are typed at a prompt; they are never taken from the command line,
never printed and never stored: only a salted scrypt hash goes into the users file (data\finance\users.json).

    py scripts\manage_users.py add dana --role executive --groups public,strategy,executive
    py scripts\manage_users.py add sam  --role analyst   --groups public,strategy
    py scripts\manage_users.py add gia  --role guest     --groups public
    py scripts\manage_users.py list
    py scripts\manage_users.py passwd dana
    py scripts\manage_users.py remove gia

The users file comes from [auth] users_file in the config (default configs\finance.toml). Restart the server after changes.
A user with role "admin" may also delete documents through the API.
"""
from __future__ import annotations

import argparse
import getpass
import sys
from pathlib import Path

from atlas.auth import MIN_PASSWORD_CHARS, User, UserStore, hash_password
from atlas.config import load_config


def ask_password() -> str | None:
    pw = getpass.getpass("Password: ")
    if len(pw) < MIN_PASSWORD_CHARS:
        print(f"Password must be at least {MIN_PASSWORD_CHARS} characters.")
        return None
    if getpass.getpass("Repeat password: ") != pw:
        print("The two passwords differ.")
        return None
    return pw


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", default="configs/finance.toml")
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("add"); a.add_argument("name"); a.add_argument("--role", required=True); a.add_argument("--groups", required=True)
    sub.add_parser("list")
    sub.add_parser("passwd").add_argument("name")
    sub.add_parser("remove").add_argument("name")
    args = ap.parse_args(argv)

    store = UserStore(load_config(args.config).auth.users_file)
    users = store.load()
    if args.cmd == "list":
        for u in users.values():
            print(f"{u.name:12} role={u.role:10} groups={','.join(u.groups)}")
        print(f"{len(users)} user(s) in {store.path}")
        return 0
    name = args.name.strip().lower()
    if args.cmd == "remove":
        if users.pop(name, None) is None:
            print(f"no such user: {name}"); return 1
    else:
        if args.cmd == "add" and name in users:
            print(f"{name} already exists; use passwd to change the password"); return 1
        if args.cmd == "passwd" and name not in users:
            print(f"no such user: {name}"); return 1
        pw = ask_password()
        if pw is None:
            return 1
        if args.cmd == "add":
            groups = [g.strip() for g in args.groups.split(",") if g.strip()]
            users[name] = User(name, args.role, groups, hash_password(pw))
        else:
            users[name].password_hash = hash_password(pw)
    store.save(users)
    print(f"saved {name} to {store.path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
