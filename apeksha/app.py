"""ഓൺലൈൻ അപേക്ഷ - സാമ്പിൾ വെബ്സൈറ്റ് (Flask + SQLite)

പ്രവർത്തിപ്പിക്കാൻ:  pip install flask   പിന്നെ   python app.py
"""
import os
import re
import secrets
import sqlite3
import sys
import time
from datetime import datetime, timedelta, timezone
from functools import wraps

from flask import (Flask, abort, flash, g, redirect, render_template, request,
                   send_from_directory, session, url_for)
from werkzeug.security import check_password_hash, generate_password_hash

# ---------- ഇവിടെ മാറ്റാം ----------
SITE_NAME = "ഓൺലൈൻ അപേക്ഷ"
TYPES = ["സർട്ടിഫിക്കറ്റിനുള്ള അപേക്ഷ", "സാമ്പത്തിക സഹായം", "അംഗത്വ അപേക്ഷ", "പരാതി", "മറ്റുള്ളവ"]
# ------------------------------------

STATUS = {"new": "പുതിയത്", "review": "പരിശോധനയിൽ", "approved": "അംഗീകരിച്ചു", "rejected": "നിരസിച്ചു"}
IST = timezone(timedelta(hours=5, minutes=30))
BASE = os.path.dirname(os.path.abspath(__file__))
DATA = os.environ.get("DATA_DIR", os.path.join(BASE, "data"))
DB = os.path.join(DATA, "apeksha.db")
PASSWORD_FILE = os.path.join(DATA, "admin-password.txt")

app = Flask(__name__)


def now():
    return datetime.now(IST).strftime("%Y-%m-%d %H:%M")


def connect():
    con = sqlite3.connect(DB, timeout=10)
    con.row_factory = sqlite3.Row
    return con


def db():
    if "db" not in g:
        g.db = connect()
    return g.db


@app.teardown_appcontext
def close_db(_):
    con = g.pop("db", None)
    if con:
        con.close()


def setup():
    """ആദ്യ തവണ ഡാറ്റാബേസും അഡ്മിൻ അക്കൗണ്ടും ഉണ്ടാക്കുന്നു."""
    os.makedirs(DATA, exist_ok=True)
    key_file = os.path.join(DATA, "secret.key")
    if not os.path.exists(key_file):
        with open(key_file, "w") as f:
            f.write(secrets.token_hex(32))
    with open(key_file) as f:
        app.secret_key = f.read()
    con = connect()
    con.executescript("""
        CREATE TABLE IF NOT EXISTS admins (
            id INTEGER PRIMARY KEY, username TEXT UNIQUE NOT NULL, password TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS applications (
            id INTEGER PRIMARY KEY, ref TEXT UNIQUE NOT NULL, name TEXT NOT NULL,
            phone TEXT NOT NULL, address TEXT NOT NULL, type TEXT NOT NULL,
            details TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'new',
            remark TEXT NOT NULL DEFAULT '', created TEXT NOT NULL, updated TEXT NOT NULL);
    """)
    if not con.execute("SELECT 1 FROM admins").fetchone():
        password = secrets.token_urlsafe(8)
        con.execute("INSERT INTO admins (username, password) VALUES (?, ?)",
                    ("admin", generate_password_hash(password)))
        with open(PASSWORD_FILE, "w") as f:
            f.write(f"username: admin\npassword: {password}\n")
    con.commit()
    con.close()


setup()
app.config.update(SESSION_COOKIE_SAMESITE="Lax", SESSION_COOKIE_HTTPONLY=True,
                  SESSION_COOKIE_SECURE=os.environ.get("HTTPS") == "1",
                  PERMANENT_SESSION_LIFETIME=timedelta(hours=8),
                  MAX_CONTENT_LENGTH=200_000)


# ---------- സുരക്ഷ ----------
def csrf_token():
    return session.setdefault("csrf", secrets.token_hex(16))


@app.before_request
def check_csrf():
    if request.method == "POST":
        sent = request.form.get("csrf", "")
        if not secrets.compare_digest(sent.encode(), session.get("csrf", "").encode()) or not sent:
            flash("പേജിന്റെ സമയം കഴിഞ്ഞു. ദയവായി വീണ്ടും ശ്രമിക്കുക.", "error")
            return redirect(request.path if request.endpoint in ("apply", "status", "login") else url_for("home"))


@app.context_processor
def shared():
    return dict(site=SITE_NAME, STATUS=STATUS, csrf_token=csrf_token)


attempts = {}


def too_many(kind, limit=8, window=600):
    """ഒരേ IP-യിൽ നിന്ന് 10 മിനിറ്റിൽ അനുവദിക്കുന്ന തെറ്റായ ശ്രമങ്ങൾ."""
    key = (kind, request.remote_addr)
    attempts[key] = [t for t in attempts.get(key, []) if time.time() - t < window]
    return len(attempts[key]) >= limit


def failed(kind):
    attempts.setdefault((kind, request.remote_addr), []).append(time.time())


def admin_only(view):
    @wraps(view)
    def inner(*args, **kwargs):
        if not session.get("admin"):
            return redirect(url_for("login"))
        return view(*args, **kwargs)
    return inner


def clean_phone(text):
    digits = re.sub(r"[^0-9]", "", text)
    return digits[-10:] if len(digits) in (11, 12) and digits[:-10] in ("0", "91") else digits


# ---------- യൂസർ (ലോഗിൻ വേണ്ട) ----------
@app.get("/")
def home():
    return render_template("home.html")


@app.route("/apply", methods=["GET", "POST"])
def apply():
    form, errors = {}, {}
    if request.method == "POST":
        form = {k: request.form.get(k, "").strip() for k in ("name", "phone", "address", "type", "details")}
        phone = clean_phone(form["phone"])
        if not 2 <= len(form["name"]) <= 100:
            errors["name"] = "പേര് നൽകുക."
        if not re.fullmatch(r"[6-9][0-9]{9}", phone):
            errors["phone"] = "ശരിയായ 10 അക്ക മൊബൈൽ നമ്പർ നൽകുക."
        if not 5 <= len(form["address"]) <= 500:
            errors["address"] = "വിലാസം നൽകുക (പരമാവധി 500 അക്ഷരം)."
        if form["type"] not in TYPES:
            errors["type"] = "അപേക്ഷയുടെ തരം തിരഞ്ഞെടുക്കുക."
        if not 5 <= len(form["details"]) <= 3000:
            errors["details"] = "അപേക്ഷയുടെ വിവരങ്ങൾ എഴുതുക (പരമാവധി 3000 അക്ഷരം)."
        if not errors:
            # തെറ്റിദ്ധരിക്കാവുന്ന 0/O, 1/I ഒഴിവാക്കിയ നമ്പർ
            ref = "AP-" + "".join(secrets.choice("23456789ABCDEFGHJKLMNPQRSTUVWXYZ") for _ in range(6))
            db().execute("""INSERT INTO applications (ref, name, phone, address, type, details, created, updated)
                            VALUES (?,?,?,?,?,?,?,?)""",
                         (ref, form["name"], phone, form["address"], form["type"], form["details"], now(), now()))
            db().commit()
            session["last_ref"] = ref
            return redirect(url_for("done"))
    return render_template("apply.html", form=form, errors=errors, types=TYPES), (400 if errors else 200)


@app.get("/done")
def done():
    if "last_ref" not in session:
        return redirect(url_for("home"))
    return render_template("done.html", ref=session["last_ref"])


@app.route("/status", methods=["GET", "POST"])
def status():
    row, ref = None, request.args.get("ref", "")
    if request.method == "POST":
        ref = request.form.get("ref", "").strip().upper()
        if too_many("status"):
            flash("കുറേ തവണ ശ്രമിച്ചു. 10 മിനിറ്റ് കഴിഞ്ഞ് വീണ്ടും നോക്കുക.", "error")
        else:
            row = db().execute("SELECT * FROM applications WHERE ref=? AND phone=?",
                               (ref, clean_phone(request.form.get("phone", "")))).fetchone()
            if not row:
                failed("status")
                flash("അപേക്ഷ കണ്ടെത്തിയില്ല. അപേക്ഷാ നമ്പറും മൊബൈൽ നമ്പറും പരിശോധിക്കുക.", "error")
    return render_template("status.html", row=row, ref=ref)


# ---------- അഡ്മിൻ ----------
@app.route("/admin/login", methods=["GET", "POST"])
def login():
    if session.get("admin"):
        return redirect(url_for("admin"))
    if request.method == "POST":
        if too_many("login"):
            flash("കുറേ തവണ ശ്രമിച്ചു. 10 മിനിറ്റ് കഴിഞ്ഞ് വീണ്ടും ശ്രമിക്കുക.", "error")
        else:
            row = db().execute("SELECT * FROM admins WHERE username=?",
                               (request.form.get("username", "").strip(),)).fetchone()
            if row and check_password_hash(row["password"], request.form.get("password", "")):
                session.clear()
                session["admin"] = row["id"]
                session.permanent = True
                return redirect(url_for("admin"))
            failed("login")
            flash("യൂസർനെയിം അല്ലെങ്കിൽ പാസ്‌വേഡ് തെറ്റാണ്.", "error")
    return render_template("login.html")


@app.post("/admin/logout")
def logout():
    session.clear()
    return redirect(url_for("home"))


@app.get("/admin")
@admin_only
def admin():
    chosen, q = request.args.get("status", ""), request.args.get("q", "").strip()
    sql, args = "SELECT * FROM applications WHERE 1=1", []
    if chosen in STATUS:
        sql += " AND status=?"
        args.append(chosen)
    if q:
        sql += " AND (instr(lower(name), lower(?)) OR instr(phone, ?) OR instr(ref, upper(?)))"
        args += [q, q, q]
    rows = db().execute(sql + " ORDER BY id DESC LIMIT 500", args).fetchall()
    counts = dict(db().execute("SELECT status, COUNT(*) FROM applications GROUP BY status").fetchall())
    return render_template("admin.html", rows=rows, counts=counts, total=sum(counts.values()), chosen=chosen, q=q)


@app.route("/admin/application/<int:app_id>", methods=["GET", "POST"])
@admin_only
def detail(app_id):
    row = db().execute("SELECT * FROM applications WHERE id=?", (app_id,)).fetchone() or abort(404)
    if request.method == "POST":
        new = request.form.get("status")
        if new not in STATUS:
            abort(400)
        db().execute("UPDATE applications SET status=?, remark=?, updated=? WHERE id=?",
                     (new, request.form.get("remark", "").strip()[:1000], now(), app_id))
        db().commit()
        flash("സേവ് ചെയ്തു. അപേക്ഷകന് ഇത് ഇപ്പോൾ കാണാം.", "ok")
        return redirect(url_for("detail", app_id=app_id))
    return render_template("detail.html", row=row)


@app.route("/admin/password", methods=["GET", "POST"])
@admin_only
def password():
    if request.method == "POST":
        row = db().execute("SELECT * FROM admins WHERE id=?", (session["admin"],)).fetchone()
        new = request.form.get("new", "")
        if not check_password_hash(row["password"], request.form.get("old", "")):
            flash("ഇപ്പോഴത്തെ പാസ്‌വേഡ് തെറ്റാണ്.", "error")
        elif len(new) < 8:
            flash("പുതിയ പാസ്‌വേഡിന് കുറഞ്ഞത് 8 അക്ഷരം വേണം.", "error")
        else:
            db().execute("UPDATE admins SET password=? WHERE id=?", (generate_password_hash(new), row["id"]))
            db().commit()
            if os.path.exists(PASSWORD_FILE):
                os.remove(PASSWORD_FILE)
            flash("പാസ്‌വേഡ് മാറ്റി.", "ok")
            return redirect(url_for("admin"))
    return render_template("password.html")


@app.errorhandler(404)
def missing(_):
    return render_template("404.html"), 404


@app.get("/sw.js")
def service_worker():
    return send_from_directory(app.static_folder, "sw.js", mimetype="text/javascript")



if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    print("\n  വെബ്സൈറ്റ്:  http://localhost:5000")
    print("  അഡ്മിൻ:     http://localhost:5000/admin")
    if os.path.exists(PASSWORD_FILE):
        with open(PASSWORD_FILE) as f:
            print("\n  " + f.read().replace("\n", "\n  "))
    app.run(host=os.environ.get("HOST", "127.0.0.1"), port=int(os.environ.get("PORT", 5000)))
