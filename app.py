
"""
Portail d’annonces de l’Université M'Hamed Bougara de Boumerdès (UMBB).
Flask + PostgreSQL.
Même code pour Docker (VM Ubuntu), Render et l’exécution locale.
"""

import hmac
import os
import secrets
import time

from functools import wraps
from pathlib import Path

import psycopg2
import psycopg2.extras

from dotenv import load_dotenv
from flask import (
    Flask,
    abort,
    flash,
    g,
    redirect,
    render_template,
    request,
    session,
    url_for,
)


# --------------------------------------------------
# 1. ENVIRONMENT CONFIGURATION
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent

# Local run: variables come from .env (ignored if the file does not exist).
# Docker: injected by docker-compose. Render: set in the dashboard / render.yaml.
# override=False => real environment variables always win over .env.
load_dotenv(BASE_DIR / ".env", override=False)

app = Flask(__name__)  # uses ./templates and ./static

# Required configuration
app.secret_key = os.environ["SECRET_KEY"]

DATABASE_URL = os.environ["DATABASE_URL"]
if DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = DATABASE_URL.replace(
        "postgres://",
        "postgresql://",
        1,
    )

ADMIN_USERNAME = os.environ["ADMIN_USERNAME"]
ADMIN_PASSWORD = os.environ["ADMIN_PASSWORD"]

INIT_SQL = BASE_DIR / "database" / "init.sql"

app.config.update(
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=os.environ.get(
        "COOKIE_SECURE", "false"
    ).lower() == "true",
)


# --------------------------------------------------
# 2. DATABASE CONNECTION
# --------------------------------------------------

def get_db():
    """Get one database connection per Flask request."""

    if "db" not in g:
        g.db = psycopg2.connect(
            DATABASE_URL,
            cursor_factory=psycopg2.extras.RealDictCursor,
            connect_timeout=10,
        )

    return g.db


@app.teardown_appcontext
def close_db(exception=None):
    """Close the database connection after each request."""

    db = g.pop("db", None)

    if db is not None:
        if exception is not None:
            db.rollback()

        db.close()


def query(sql, params=(), fetch="all"):
    """
    Execute an SQL statement.

    fetch:
        all  -> return all rows
        one  -> return one row
        None -> return nothing
    """

    conn = get_db()

    try:
        with conn.cursor() as cursor:
            cursor.execute(sql, params)

            if fetch == "all":
                result = cursor.fetchall()

            elif fetch == "one":
                result = cursor.fetchone()

            else:
                result = None

        conn.commit()
        return result

    except Exception:
        conn.rollback()
        raise


# --------------------------------------------------
# 3. DATABASE INITIALIZATION
# --------------------------------------------------

def init_db(retries=10, delay=2):
    """
    Initialize the database using init.sql.

    This function waits for PostgreSQL to become available.
    """

    if not INIT_SQL.exists():
        raise FileNotFoundError(
            f"SQL initialization file not found: {INIT_SQL}"
        )

    sql = INIT_SQL.read_text(encoding="utf-8")

    conn = None

    for attempt in range(1, retries + 1):

        try:
            conn = psycopg2.connect(
                DATABASE_URL,
                connect_timeout=5,
            )
            break

        except psycopg2.OperationalError as error:

            print(
                f"[init_db] Database not ready "
                f"({attempt}/{retries}): {error}"
            )

            if attempt == retries:
                raise

            time.sleep(delay)

    try:
        # Transaction context: commits on success,
        # rolls back on failure.
        with conn:
            with conn.cursor() as cursor:

                # Prevent simultaneous initialization
                # by multiple application workers.
                cursor.execute(
                    "SELECT pg_advisory_xact_lock(727274)"
                )

                cursor.execute(sql)

        print("[init_db] Database initialized successfully.")

    finally:
        if conn is not None:
            conn.close()


# --------------------------------------------------
# 4. CSRF PROTECTION
# --------------------------------------------------

def csrf_token():
    """Generate a CSRF token for the current session."""

    if "csrf" not in session:
        session["csrf"] = secrets.token_hex(32)

    return session["csrf"]


app.jinja_env.globals["csrf_token"] = csrf_token


@app.before_request
def check_csrf():
    """Verify CSRF tokens on POST requests."""

    if request.method == "POST":

        expected = session.get("csrf")
        sent = request.form.get("csrf_token", "")

        if not expected or not hmac.compare_digest(
            sent, expected
        ):
            abort(400, "Invalid or missing CSRF token.")


# --------------------------------------------------
# 5. ADMIN AUTHENTICATION
# --------------------------------------------------

def login_required(view):

    @wraps(view)
    def wrapped(*args, **kwargs):

        if not session.get("is_admin"):
            flash(
                "Connectez-vous pour accéder à l’administration.",
                "error",
            )

            return redirect(url_for("login"))

        return view(*args, **kwargs)

    return wrapped


@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        user = request.form.get(
            "username", ""
        ).encode("utf-8")

        password = request.form.get(
            "password", ""
        ).encode("utf-8")

        valid_user = hmac.compare_digest(
            user,
            ADMIN_USERNAME.encode("utf-8"),
        )

        valid_password = hmac.compare_digest(
            password,
            ADMIN_PASSWORD.encode("utf-8"),
        )

        if valid_user and valid_password:

            session.clear()
            session["is_admin"] = True

            # Generate a new CSRF token for the new session.
            session["csrf"] = secrets.token_hex(32)

            return redirect(url_for("admin"))

        flash(
            "Nom d’utilisateur ou mot de passe incorrect.",
            "error",
        )

    return render_template("login.html")


@app.route("/logout", methods=["POST"])
@login_required
def logout():

    session.clear()

    return redirect(url_for("index"))


# --------------------------------------------------
# 6. PUBLIC PAGES
# --------------------------------------------------

@app.route("/")
def index():

    recent = query(
        """
        SELECT *
        FROM announcements
        ORDER BY published_at DESC
        LIMIT 3
        """
    )

    return render_template(
        "index.html",
        announcements=recent,
    )


@app.route("/departments")
def departments():

    rows = query(
        """
        SELECT *
        FROM departments
        ORDER BY name
        """
    )

    return render_template(
        "departments.html",
        departments=rows,
    )


@app.route("/news")
def news():

    rows = query(
        """
        SELECT *
        FROM announcements
        ORDER BY published_at DESC
        """
    )

    return render_template(
        "news.html",
        announcements=rows,
    )


@app.route("/health")
def health():

    query("SELECT 1", fetch="one")

    return {"status": "ok"}


# --------------------------------------------------
# 7. ANNOUNCEMENT MANAGEMENT
# --------------------------------------------------

def read_announcement_form():

    title = request.form.get(
        "title", ""
    ).strip()

    content = request.form.get(
        "content", ""
    ).strip()

    errors = []

    if not title or len(title) > 200:
        errors.append(
            "Le titre est obligatoire "
            "(200 caractères maximum)."
        )

    if not content:
        errors.append(
            "Le contenu est obligatoire."
        )

    return title, content, errors


def all_announcements():

    return query(
        """
        SELECT *
        FROM announcements
        ORDER BY published_at DESC
        """
    )


# --------------------------------------------------
# 8. ADMINISTRATION
# --------------------------------------------------

@app.route("/admin")
@login_required
def admin():

    return render_template(
        "admin.html",
        announcements=all_announcements(),
        editing=None,
    )


@app.route("/admin/add", methods=["POST"])
@login_required
def admin_add():

    title, content, errors = read_announcement_form()

    if errors:

        for error in errors:
            flash(error, "error")

    else:

        query(
            """
            INSERT INTO announcements (title, content)
            VALUES (%s, %s)
            """,
            (title, content),
            fetch=None,
        )

        flash("Annonce publiée.", "success")

    return redirect(url_for("admin"))


@app.route(
    "/admin/edit/<int:ann_id>",
    methods=["GET", "POST"],
)
@login_required
def admin_edit(ann_id):

    row = query(
        """
        SELECT *
        FROM announcements
        WHERE id = %s
        """,
        (ann_id,),
        fetch="one",
    )

    if row is None:
        abort(404)

    if request.method == "POST":

        title, content, errors = read_announcement_form()

        if errors:

            for error in errors:
                flash(error, "error")

            return redirect(
                url_for("admin_edit", ann_id=ann_id)
            )

        query(
            """
            UPDATE announcements
            SET title = %s, content = %s
            WHERE id = %s
            """,
            (title, content, ann_id),
            fetch=None,
        )

        flash("Annonce modifiée.", "success")

        return redirect(url_for("admin"))

    return render_template(
        "admin.html",
        announcements=all_announcements(),
        editing=row,
    )


@app.route(
    "/admin/delete/<int:ann_id>",
    methods=["POST"],
)
@login_required
def admin_delete(ann_id):

    query(
        """
        DELETE FROM announcements
        WHERE id = %s
        """,
        (ann_id,),
        fetch=None,
    )

    flash("Annonce supprimée.", "success")

    return redirect(url_for("admin"))


# --------------------------------------------------
# 9. APPLICATION STARTUP
# --------------------------------------------------

if __name__ == "__main__":

    init_db()

    app.run(
        host="0.0.0.0",
        port=int(os.environ.get("PORT", 5000)),
        debug=False,
    )
