"""Functional checks for the ENV-01 Flask application.

Run from the project root:   python tests/test_app.py
Uses a temporary account database, so no real accounts are touched.
"""
import os
import re
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.environ.setdefault("SECRET_KEY", "test-only-key")

tmp = tempfile.mkdtemp()
import app as app_module  # noqa: E402  (imports after sys.path/env setup)

flask_app = app_module.app
flask_app.config["SQLALCHEMY_DATABASE_URI"] = f"sqlite:///{Path(tmp, 'test.db').as_posix()}"
flask_app.config["TESTING"] = True
with flask_app.app_context():
    app_module.db.engine.dispose()
    app_module.db.create_all()

client = flask_app.test_client()
results = []


def check(name, condition):
    results.append((name, bool(condition)))
    print(("PASS  " if condition else "FAIL  ") + name)


def token(path):
    html = client.get(path).get_data(as_text=True)
    return re.search(r'name="csrf_token"[^>]*value="([^"]+)"', html).group(1)


EMAIL, PW = "demo@example.com", "demo12345"

# --- protected access while signed out -------------------------------------
for path in ("/dashboard", "/dataset", "/outputs/static/fig1_co_histogram.png",
             "/outputs/animations/anim1_winter_trend.html"):
    r = client.get(path)
    check(f"signed out: {path} redirects to sign in",
          r.status_code == 302 and "/login" in r.headers["Location"])

# --- registration -----------------------------------------------------------
r = client.post("/register", data=dict(csrf_token=token("/register"), email=EMAIL,
                                       password=PW, confirm="different123"))
check("sign up: mismatched passwords give a readable message",
      "Passwords must match" in r.get_data(as_text=True))
r = client.post("/register", data=dict(csrf_token=token("/register"), email=EMAIL,
                                       password="abc1", confirm="abc1"))
check("sign up: short password is rejected",
      r.status_code == 200 and "Field must be between" in r.get_data(as_text=True))
r = client.post("/register", data=dict(csrf_token=token("/register"), email=EMAIL,
                                       password="onlyletters", confirm="onlyletters"))
check("sign up: password without a digit is rejected",
      "letter and one number" in r.get_data(as_text=True))
r = client.post("/register", data=dict(email=EMAIL, password=PW, confirm=PW))
check("sign up: form without CSRF token is refused without an error page",
      r.status_code in (302, 400) and b"Traceback" not in r.data)
r = client.post("/register", data=dict(csrf_token=token("/register"), email=EMAIL,
                                       password=PW, confirm=PW))
check("sign up: valid account is created and redirects to sign in",
      r.status_code == 302 and "/login" in r.headers["Location"])
r = client.post("/register", data=dict(csrf_token=token("/register"), email=EMAIL,
                                       password=PW, confirm=PW))
check("sign up: duplicate email is refused",
      "already registered" in r.get_data(as_text=True))
with flask_app.app_context():
    stored = app_module.User.query.filter_by(email=EMAIL).first().password
check("password is stored as a hash, not plain text", PW not in stored and len(stored) > 40)

# --- sign in ----------------------------------------------------------------
r = client.post("/login", data=dict(csrf_token=token("/login"), email=EMAIL, password="wrongpass1"))
check("sign in: wrong password shows a readable message",
      "Wrong email or password" in r.get_data(as_text=True))
r = client.post("/login", data=dict(csrf_token=token("/login"), email=EMAIL, password=PW))
check("sign in: correct password redirects to the dashboard",
      r.status_code == 302 and "/dashboard" in r.headers["Location"])

# --- protected pages after sign in -------------------------------------------
html = client.get("/dashboard").get_data(as_text=True)
check("dashboard opens after sign in and shows the analysis", "Research Dashboard" in html and "11121" in html)
check("dataset page opens after sign in", client.get("/dataset").status_code == 200)
r = client.get("/outputs/static/fig1_co_histogram.png")
check("static graph is served to a signed-in user", r.status_code == 200 and r.mimetype == "image/png")
r = client.get("/outputs/animations/anim1_winter_trend.html")
check("animation file is served to a signed-in user", r.status_code == 200 and b"Plotly" in r.data[:5_000_000])
check("path traversal outside outputs/ is refused", client.get("/outputs/../app.py").status_code in (400, 404))
check("unknown page shows a 404 page, not a traceback",
      client.get("/no-such-page").status_code == 404)

# --- regeneration ------------------------------------------------------------
r = client.post("/run", data=dict(csrf_token=token("/dashboard")), follow_redirects=True)
check("Run Analysis regenerates results and reports rows and time",
      r.status_code == 200 and "Analysis finished" in r.get_data(as_text=True))
r = client.post("/run", data={})
check("Run Analysis without a CSRF token is handled with a message",
      r.status_code == 302 and b"Traceback" not in r.data)

# --- sign out ----------------------------------------------------------------
check("sign out: GET is refused (POST only)", client.get("/logout").status_code == 405)
r = client.post("/logout", data=dict(csrf_token=token("/dashboard")))
check("sign out: POST ends the session and redirects to the confirmation page",
      r.status_code == 302 and "/signed-out" in r.headers["Location"])
check("sign out: confirmation page is shown", b"signed out" in client.get("/signed-out").data)
r = client.get("/dashboard")
check("after sign out the dashboard requires sign in again",
      r.status_code == 302 and "/login" in r.headers["Location"])

passed = sum(ok for _, ok in results)
print(f"\n{passed}/{len(results)} checks passed")
sys.exit(0 if passed == len(results) else 1)