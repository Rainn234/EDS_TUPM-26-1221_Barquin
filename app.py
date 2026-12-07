import os
import secrets

import pandas as pd
from dotenv import load_dotenv
from flask import (Flask, flash, redirect, render_template, send_from_directory,
                   url_for)
from flask_login import (LoginManager, current_user, login_required, login_user,
                         logout_user)
from flask_wtf.csrf import CSRFError, CSRFProtect
from werkzeug.security import check_password_hash, generate_password_hash

from analysis import config
from analysis.loader import DataError
from analysis.pipeline import run_pipeline
from forms import LoginForm, RegisterForm
from models import User, db

load_dotenv()
app = Flask(__name__)

secret = os.environ.get("SECRET_KEY")
if not secret:
    print("WARNING: SECRET_KEY not set in .env; using a temporary random key "
          "(sessions reset on restart).")
    secret = secrets.token_hex(32)
app.config["SECRET_KEY"] = secret
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///accounts.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db.init_app(app)
csrf = CSRFProtect(app)
login_manager = LoginManager(app)
login_manager.login_view = "login"
login_manager.login_message = "Please sign in to view the research dashboard."

OUT = config.BASE_DIR / "outputs"


@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))


def read_table(name):
    path = config.TABLES_DIR / f"{name}.csv"
    return pd.read_csv(path) if path.exists() else None


def results_ready():
    return (config.CLEAN_CSV.exists() and (config.TABLES_DIR / "groups.csv").exists()
            and len(list((OUT / "static").glob("*.png"))) >= 3
            and len(list((OUT / "animations").glob("*.html"))) >= 2)


# ---------- public pages ----------
@app.route("/")
@app.route("/home")
def home():
    return render_template("home.html")


@app.route("/about")
def about():
    return render_template("about.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard"))
    form = RegisterForm()
    if form.validate_on_submit():
        user = User(email=form.email.data.strip().lower(),
                    password=generate_password_hash(form.password.data))
        db.session.add(user)
        db.session.commit()
        flash("Account created. You can sign in now.", "success")
        return redirect(url_for("login"))
    return render_template("register.html", form=form)


@app.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard"))
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data.strip().lower()).first()
        if user and check_password_hash(user.password, form.password.data):
            login_user(user)
            return redirect(url_for("dashboard"))
        flash("Wrong email or password.", "error")
    return render_template("login.html", form=form)


@app.route("/logout", methods=["POST"])
@login_required
def logout():
    logout_user()
    return redirect(url_for("signed_out"))


@app.route("/signed-out")
def signed_out():
    return render_template("signout.html")


# ---------- protected research pages ----------
@app.route("/dashboard")
@login_required
def dashboard():
    ready = results_ready()
    ctx = {"ready": ready}
    if ready:
        ctx.update(
            summary=read_table("cleaning_summary").set_index("item")["value"].to_dict(),
            descriptive=read_table("descriptive").to_html(classes="table", index=False),
            outliers=read_table("outliers").to_html(classes="table", index=False),
            correlation=read_table("correlation").to_html(classes="table", index=False),
            groups=read_table("groups").to_html(classes="table", index=False),
            statics=sorted(p.name for p in (OUT / "static").glob("*.png")),
            animations=sorted(p.name for p in (OUT / "animations").glob("*.html")),
            info=(read_table("run_info").set_index("item")["value"].to_dict()
                  if (config.TABLES_DIR / "run_info.csv").exists() else {}),
        )
        desc = read_table("descriptive")
        co = desc[desc["variable"] == "CO"].iloc[0]
        ctx["finding_desc"] = (
            f"CO: mean {co['mean']:.0f} µg/m³ versus median {co['median']:.0f} µg/m³, "
            f"skewness {co['skewness']:.2f}. A mean above the median together with "
            f"positive skewness means a few high-CO hours pull the average up.")
        g = read_table("groups")
        calm, windy = g.iloc[0], g.iloc[1]
        ctx["finding_groups"] = (
            f"Calm hours (n = {int(calm['n'])}) had mean CO {calm['mean']:.0f} and median "
            f"{calm['median']:.0f} µg/m³; windy hours (n = {int(windy['n'])}) had mean "
            f"{windy['mean']:.0f} and median {windy['median']:.0f} µg/m³. This describes "
            f"these hours only and does not show that calm air caused the difference.")
        c = read_table("correlation")
        w = c[c["pair"] == "CO vs WSPM"].iloc[0]
        ctx["finding_corr"] = (
            f"CO versus wind speed (n = {int(w['n'])}): Spearman ρ = {w['spearman_rho']:.2f}, "
            f"Pearson r = {w['pearson_r']:.2f}. Spearman is the main measure because CO is "
            f"skewed. A negative sign means CO tends to be lower when wind is stronger. "
            f"Association is not causation.")
    return render_template("dashboard.html", **ctx)


@app.route("/dataset")
@login_required
def dataset():
    if not config.CLEAN_CSV.exists():
        flash("No cleaned data yet. Run the analysis first.", "error")
        return redirect(url_for("dashboard"))
    df = pd.read_csv(config.CLEAN_CSV)
    summary = read_table("cleaning_summary")
    groups = read_table("groups")
    return render_template(
        "dataset.html",
        preview=df.head(20).to_html(classes="table", index=False),
        summary=summary.to_html(classes="table", index=False) if summary is not None else "",
        groups=groups.to_html(classes="table", index=False) if groups is not None else "",
        station=config.STATION, months=config.WINTER_MONTHS, rows=len(df))


@app.route("/run", methods=["POST"])
@login_required
def run():
    try:
        r = run_pipeline()
        flash(f"Analysis finished: {r['rows_final']} rows in {r['processing_seconds']} s.",
              "success")
    except DataError as e:
        flash(f"Data problem: {e}", "error")
    except Exception:
        app.logger.exception("Pipeline failed")
        flash("Unexpected error while running the analysis. Details are in the server log.",
              "error")
    return redirect(url_for("dashboard"))


@app.route("/outputs/<path:filename>")
@login_required
def outputs(filename):
    return send_from_directory(OUT, filename)   # blocks path traversal


# ---------- error handling ----------
@app.errorhandler(CSRFError)
def csrf_error(e):
    flash("Your form expired. Please try again.", "error")
    return redirect(url_for("login"))


@app.errorhandler(404)
def not_found(e):
    return render_template("error.html", code=404, message="Page not found."), 404


@app.errorhandler(500)
def server_error(e):
    return render_template("error.html", code=500,
                           message="Something went wrong on our side."), 500


with app.app_context():
    db.create_all()

if __name__ == "__main__":
    app.run(debug=False)