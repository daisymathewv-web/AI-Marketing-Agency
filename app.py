import sqlite3

from flask import (
    Flask, render_template, request, redirect,
    url_for, flash, jsonify
)
from flask_login import (
    LoginManager, UserMixin, login_user,
    login_required, logout_user, current_user
)
from werkzeug.security import generate_password_hash, check_password_hash

from database import get_db, create_tables


app = Flask(__name__)
app.config["SECRET_KEY"] = "change-this-secret-key"

login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = "login"


# USER MODEL
class User(UserMixin):
    def __init__(self, user_id, name, email):
        self.id = user_id
        self.name = name
        self.email = email


# LOAD USER
@login_manager.user_loader
def load_user(user_id):
    db = get_db()
    user = db.execute(
        "SELECT * FROM users WHERE id = ?", (user_id,)
    ).fetchone()
    db.close()

    if user:
        return User(user["id"], user["name"], user["email"])

    return None


# HOME PAGE
@app.route("/")
def home():
    return render_template("index.html")


# ABOUT PAGE
@app.route("/about")
def about():
    return render_template("about.html")


# SERVICES PAGE
@app.route("/services")
def services():
    return render_template("services.html")


# REGISTER
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        if not name or not email or not password:
            flash("Please fill in all fields.")
            return redirect(url_for("register"))

        if len(password) < 6:
            flash("Password must contain at least 6 characters.")
            return redirect(url_for("register"))

        db = get_db()

        try:
            db.execute(
                "INSERT INTO users (name, email, password) VALUES (?, ?, ?)",
                (name, email, generate_password_hash(password))
            )
            db.commit()
            flash("Registration successful! Please log in.")
            return redirect(url_for("login"))

        except sqlite3.IntegrityError:
            db.rollback()
            flash("This email is already registered.")

        finally:
            db.close()

    return render_template("register.html")


# LOGIN
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        db = get_db()
        user = db.execute(
            "SELECT * FROM users WHERE email = ?", (email,)
        ).fetchone()
        db.close()

        if user and check_password_hash(user["password"], password):
            login_user(User(user["id"], user["name"], user["email"]))
            return redirect(url_for("dashboard"))

        flash("Invalid email or password.")

    return render_template("login.html")


# DASHBOARD
@app.route("/dashboard")
@login_required
def dashboard():
    db = get_db()
    campaigns = db.execute(
        "SELECT * FROM campaigns WHERE user_id = ? ORDER BY id DESC",
        (current_user.id,)
    ).fetchall()
    db.close()

    return render_template("dashboard.html", campaigns=campaigns)


# MANAGE USER INFORMATION
@app.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        if not name or not email:
            flash("Name and email are required.")
            return redirect(url_for("profile"))

        if password and len(password) < 6:
            flash("New password must contain at least 6 characters.")
            return redirect(url_for("profile"))

        db = get_db()

        try:
            if password:
                db.execute(
                    """UPDATE users
                       SET name = ?, email = ?, password = ?
                       WHERE id = ?""",
                    (
                        name, email, generate_password_hash(password),
                        current_user.id
                    )
                )
            else:
                db.execute(
                    """UPDATE users
                       SET name = ?, email = ?
                       WHERE id = ?""",
                    (name, email, current_user.id)
                )

            db.commit()

            current_user.name = name
            current_user.email = email

            flash("Your profile has been updated.")

        except sqlite3.IntegrityError:
            db.rollback()
            flash("That email address is already in use.")

        finally:
            db.close()

        return redirect(url_for("profile"))

    return render_template("profile.html")


# MY CAMPAIGNS
@app.route("/campaigns")
@login_required
def campaigns():
    db = get_db()
    my_campaigns = db.execute(
        "SELECT * FROM campaigns WHERE user_id = ? ORDER BY id DESC",
        (current_user.id,)
    ).fetchall()
    db.close()

    return render_template("campaigns.html", campaigns=my_campaigns)


# AI CONTENT GENERATOR
@app.route("/generator", methods=["GET", "POST"])
@login_required
def generator():
    generated_content = ""

    if request.method == "POST":
        business = request.form.get("business", "").strip()
        platform = request.form.get("platform", "").strip()
        topic = request.form.get("topic", "").strip()
        tone = request.form.get("tone", "").strip()

        if business and platform and topic and tone:
            generated_content = (
                f"🚀 Discover {business}!\n\n"
                f"Looking for {topic}? We've got you covered!\n\n"
                f"Experience quality, creativity and great service. "
                f"Follow us for more updates!\n\n"
                f"#Marketing #{business.replace(' ', '')} #Growth"
            )

    return render_template(
        "generator.html",
        generated_content=generated_content
    )


# API: GET CURRENT USER INFORMATION
@app.route("/api/me", methods=["GET"])
@login_required
def api_user():
    return jsonify({
        "id": current_user.id,
        "name": current_user.name,
        "email": current_user.email
    })


# API: GET USER'S CAMPAIGNS
@app.route("/api/campaigns", methods=["GET"])
@login_required
def api_campaigns():
    db = get_db()
    campaigns = db.execute(
        """SELECT id, title, platform, content, created_at
           FROM campaigns
           WHERE user_id = ?
           ORDER BY id DESC""",
        (current_user.id,)
    ).fetchall()
    db.close()

    return jsonify([
        dict(campaign) for campaign in campaigns
    ])


# LOGOUT
@app.route("/logout")
@login_required
def logout():
    logout_user()
    return redirect(url_for("home"))


# START APPLICATION
if __name__ == "__main__":
    create_tables()
    app.run(debug=True)