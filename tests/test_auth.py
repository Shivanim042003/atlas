import pytest
from fastapi.testclient import TestClient

from atlas.api import COOKIE, create_app
from atlas.auth import (LoginGuard, SessionManager, User, UserStore, check_login, hash_password, verify_password)
from atlas.config import AuthCfg

from conftest import fresh_atlas


class Clock:
    def __init__(self):
        self.t = 1000.0

    def __call__(self):
        return self.t


# ---- passwords
def test_hash_roundtrip_and_salting():
    a, b = hash_password("correct horse"), hash_password("correct horse")
    assert a != b                                   # random salt
    assert verify_password("correct horse", a) and verify_password("correct horse", b)
    assert not verify_password("wrong", a)
    assert not verify_password("x", "garbage") and not verify_password("x", "scrypt$1$2$3$a$b")


def test_users_file_roundtrip_and_validation(tmp_path):
    store = UserStore(tmp_path / "u.json")
    store.save({"dana": User("dana", "executive", ["public", "executive"], hash_password("pw-12345"))})
    users = store.load()
    assert users["dana"].role == "executive" and users["dana"].groups == ["public", "executive"]
    assert "pw-12345" not in (tmp_path / "u.json").read_text()      # only a hash is stored
    (tmp_path / "bad.json").write_text('{"x": {"hash": 1, "groups": "nope"}}')
    with pytest.raises(ValueError):
        UserStore(tmp_path / "bad.json").load()


# ---- sessions
def test_session_expires_when_idle_and_when_too_old():
    clock = Clock()
    sm = SessionManager(idle_seconds=900, max_seconds=7200, clock=clock)
    tok = sm.create(User("a", "r", ["public"], "h"))
    clock.t += 899
    assert sm.get(tok) is not None                  # activity extends the session
    clock.t += 899
    assert sm.get(tok) is not None
    clock.t += 901
    assert sm.get(tok) is None                      # 15 minutes without use
    tok2 = sm.create(User("a", "r", ["public"], "h"))
    for _ in range(9):                              # active every 14 minutes, but past the 2 hour cap
        clock.t += 840
        got = sm.get(tok2)
    assert got is None


def test_destroy_and_unknown_tokens():
    sm = SessionManager(900, 7200, clock=Clock())
    tok = sm.create(User("a", "r", ["public"], "h"))
    sm.destroy(tok)
    assert sm.get(tok) is None and sm.get("nope") is None and sm.get(None) is None


# ---- lockout
def test_lockout_after_failures_and_unlock_after_time():
    clock = Clock()
    guard = LoginGuard(max_failures=3, lockout_seconds=300, clock=clock)
    users = {"dana": User("dana", "executive", ["public"], hash_password("right-password"))}
    for _ in range(3):
        assert check_login(users, guard, "dana", "wrong") is None
    assert check_login(users, guard, "dana", "right-password") is None      # locked, even with the right password
    clock.t += 301
    assert check_login(users, guard, "DANA", "right-password").name == "dana"
    assert check_login(users, guard, "nobody", "x") is None


# ---- through the API
@pytest.fixture
def secured(tmp_path, corpus_dir):
    a = fresh_atlas(tmp_path, corpus_dir)
    users_file = tmp_path / "users.json"
    UserStore(users_file).save({
        "gia": User("gia", "guest", ["demo"], hash_password("guest-password")),
        "dana": User("dana", "executive", ["demo", "restricted"], hash_password("exec-password")),
        "root": User("root", "admin", ["demo", "restricted"], hash_password("admin-password"))})
    a.cfg.auth = AuthCfg(enabled=True, users_file=str(users_file), max_failed_logins=3)
    app = create_app(a.cfg, a, tokens={})
    return app, TestClient(app), a


def login(client, name, password):
    return client.post("/login", json={"username": name, "password": password})


def test_login_is_required(secured, questions):
    _, c, _ = secured
    q = next(q for q in questions if q["kind"] == "answerable" and q["access_group"] == "demo")
    assert c.post("/query", json={"question": q["question"]}).status_code == 401
    assert c.get("/documents").status_code == 401
    assert c.get("/me").status_code == 401
    assert c.get("/health").json()["auth"] == "session"


def test_wrong_credentials_are_indistinguishable(secured):
    _, c, _ = secured
    a, b = login(c, "gia", "wrong"), login(c, "nobody", "wrong")
    assert a.status_code == b.status_code == 401 and a.json() == b.json()
    assert COOKIE not in c.cookies


def test_groups_come_from_the_account_not_the_browser(secured, questions):
    _, c, _ = secured
    q = next(q for q in questions if q["kind"] == "answerable" and q["access_group"] == "restricted")
    r = login(c, "gia", "guest-password")
    assert r.status_code == 200 and r.json() == {"user": "gia", "role": "guest"}
    cookie = r.headers["set-cookie"].lower()
    assert "httponly" in cookie and "samesite=strict" in cookie
    # the guest cannot claim the restricted group, by header or by asking for the restricted page
    r = c.post("/query", json={"question": q["question"]}, headers={"X-Atlas-Groups": "demo,restricted"})
    assert r.status_code == 200 and not any(e["doc_id"] == q["doc_id"] for e in r.json()["evidence"])
    assert c.get(f"/pages/{q['doc_id']}/1.png", headers={"X-Atlas-Groups": "restricted"}).status_code == 404
    c.post("/logout")
    assert login(c, "dana", "exec-password").status_code == 200
    r = c.post("/query", json={"question": q["question"]})
    assert r.status_code == 200 and r.json()["answer"] in q["answers"]
    assert c.get(f"/pages/{q['doc_id']}/1.png").status_code == 200


def test_logout_ends_the_session(secured):
    _, c, _ = secured
    login(c, "gia", "guest-password")
    assert c.get("/me").json()["user"] == "gia"
    c.post("/logout")
    assert c.get("/me").status_code == 401


def test_idle_session_is_refused(secured):
    app, c, _ = secured
    login(c, "gia", "guest-password")
    assert c.get("/me").status_code == 200
    for s in app.state.sessions.sessions.values():
        s.last_seen -= 16 * 60                      # 16 minutes without use
    assert c.get("/me").status_code == 401
    assert c.post("/query", json={"question": "hello there"}).status_code == 401


def test_lockout_through_the_api(secured):
    app, c, _ = secured
    for _ in range(3):
        assert login(c, "gia", "wrong").status_code == 401
    assert login(c, "gia", "guest-password").status_code == 401           # locked
    app.state.guard.locked_until.clear()
    assert login(c, "gia", "guest-password").status_code == 200


def test_only_admin_can_delete(secured, questions):
    _, c, a = secured
    q = next(q for q in questions if q["kind"] == "answerable" and q["access_group"] == "demo")
    login(c, "dana", "exec-password")
    assert c.delete(f"/documents/{q['doc_id']}").status_code == 403
    c.post("/logout")
    login(c, "root", "admin-password")
    assert c.delete(f"/documents/{q['doc_id']}").status_code == 200


def test_ui_config_hides_group_names_before_login(secured):
    _, c, _ = secured
    ui = c.get("/ui-config").json()
    assert ui["auth"] is True and ui["scopes"] == [] and ui["idle_minutes"] == 15


def test_auth_enabled_without_users_refuses_to_start(tmp_path, corpus_dir):
    a = fresh_atlas(tmp_path, corpus_dir)
    a.cfg.auth = AuthCfg(enabled=True, users_file=str(tmp_path / "missing.json"))
    with pytest.raises(RuntimeError):
        create_app(a.cfg, a, tokens={})
