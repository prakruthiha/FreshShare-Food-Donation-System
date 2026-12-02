from flask import Flask, render_template, request, redirect, url_for, session, flash
import sqlite3
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps
from datetime import datetime, date
import os

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "change-this-secret-key-before-deployment")
DB_PATH = os.path.join(os.path.dirname(__file__), "freshshare.db")

def db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with db() as conn:
        conn.execute("""CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL, email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL, role TEXT NOT NULL DEFAULT 'donor',
            created_at TEXT NOT NULL
        )""")
        conn.execute("""CREATE TABLE IF NOT EXISTS donations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL, title TEXT NOT NULL,
            category TEXT NOT NULL, quantity TEXT NOT NULL,
            location TEXT NOT NULL, expiry TEXT NOT NULL,
            description TEXT, image TEXT, status TEXT NOT NULL DEFAULT 'Available',
            created_at TEXT NOT NULL,
            FOREIGN KEY(user_id) REFERENCES users(id)
        )""")
        conn.execute("""CREATE TABLE IF NOT EXISTS requests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            donation_id INTEGER NOT NULL, requester_id INTEGER NOT NULL,
            message TEXT, status TEXT NOT NULL DEFAULT 'Pending',
            created_at TEXT NOT NULL,
            FOREIGN KEY(donation_id) REFERENCES donations(id),
            FOREIGN KEY(requester_id) REFERENCES users(id)
        )""")

init_db()

def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            flash("Please sign in to continue.", "info")
            return redirect(url_for("login"))
        return fn(*args, **kwargs)
    return wrapper

@app.context_processor
def inject_user():
    return {"current_user": session.get("user_name"), "current_role": session.get("role")}

@app.route("/")
def index():
    category = request.args.get("category", "").strip()
    search = request.args.get("q", "").strip()
    query = """SELECT donations.*, users.name AS donor_name FROM donations
               JOIN users ON users.id = donations.user_id
               WHERE donations.status='Available' AND donations.expiry >= ?"""
    params = [date.today().isoformat()]
    if category and category != "All":
        query += " AND donations.category = ?"
        params.append(category)
    if search:
        query += " AND (donations.title LIKE ? OR donations.location LIKE ? OR donations.description LIKE ?)"
        params.extend([f"%{search}%"] * 3)
    query += " ORDER BY donations.created_at DESC"
    with db() as conn:
        items = conn.execute(query, params).fetchall()
        total = conn.execute("SELECT COUNT(*) FROM donations WHERE status='Available'").fetchone()[0]
        donors = conn.execute("SELECT COUNT(*) FROM users WHERE role='donor'").fetchone()[0]
        saved = conn.execute("SELECT COUNT(*) FROM requests WHERE status IN ('Approved','Collected')").fetchone()[0]
    return render_template("index.html", items=items, category=category or "All",
                           search=search, total=total, donors=donors, saved=saved)

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        role = request.form.get("role", "donor")
        if role not in ("donor", "receiver"):
            role = "donor"
        if not name or not email or len(password) < 6:
            flash("Enter your name, a valid email and a password with at least 6 characters.", "error")
            return render_template("auth.html", mode="register")
        try:
            with db() as conn:
                conn.execute("INSERT INTO users(name,email,password,role,created_at) VALUES(?,?,?,?,?)",
                             (name, email, generate_password_hash(password), role, datetime.now().isoformat(timespec="seconds")))
            flash("Account created. You can now sign in.", "success")
            return redirect(url_for("login"))
        except sqlite3.IntegrityError:
            flash("That email is already registered.", "error")
    return render_template("auth.html", mode="register")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        with db() as conn:
            user = conn.execute("SELECT * FROM users WHERE email=?", (email,)).fetchone()
        if user and check_password_hash(user["password"], password):
            session.clear()
            session.update(user_id=user["id"], user_name=user["name"], role=user["role"])
            flash(f"Welcome back, {user['name']}!", "success")
            return redirect(url_for("dashboard"))
        flash("Email or password is incorrect.", "error")
    return render_template("auth.html", mode="login")

@app.route("/logout")
def logout():
    session.clear()
    flash("You have been signed out.", "info")
    return redirect(url_for("index"))

@app.route("/donate", methods=["GET", "POST"])
@login_required
def donate():
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        category = request.form.get("category", "")
        quantity = request.form.get("quantity", "").strip()
        location = request.form.get("location", "").strip()
        expiry = request.form.get("expiry", "")
        description = request.form.get("description", "").strip()
        image = request.form.get("image", "").strip()
        if not all([title, category, quantity, location, expiry]):
            flash("Please complete all required fields.", "error")
        elif expiry < date.today().isoformat():
            flash("Expiry / best-before date cannot be in the past.", "error")
        else:
            with db() as conn:
                conn.execute("""INSERT INTO donations
                    (user_id,title,category,quantity,location,expiry,description,image,created_at)
                    VALUES(?,?,?,?,?,?,?,?,?)""",
                    (session["user_id"], title, category, quantity, location, expiry,
                     description, image, datetime.now().isoformat(timespec="seconds")))
            flash("Your food listing is now live. Thank you for sharing!", "success")
            return redirect(url_for("dashboard"))
    return render_template("donate.html")

@app.route("/request/<int:donation_id>", methods=["POST"])
@login_required
def request_food(donation_id):
    if session.get("role") != "receiver":
        flash("Please sign in with a receiver / NGO account to request food.", "info")
        return redirect(url_for("login"))
    message = request.form.get("message", "").strip()
    with db() as conn:
        item = conn.execute("SELECT * FROM donations WHERE id=? AND status='Available'", (donation_id,)).fetchone()
        already = conn.execute("SELECT id FROM requests WHERE donation_id=? AND requester_id=?",
                               (donation_id, session["user_id"])).fetchone()
        if not item:
            flash("This donation is no longer available.", "error")
        elif item["user_id"] == session["user_id"]:
            flash("You cannot request your own listing.", "error")
        elif already:
            flash("You have already requested this donation.", "info")
        else:
            conn.execute("INSERT INTO requests(donation_id,requester_id,message,created_at) VALUES(?,?,?,?)",
                         (donation_id, session["user_id"], message, datetime.now().isoformat(timespec="seconds")))
            flash("Request sent to the donor.", "success")
    return redirect(url_for("index"))

@app.route("/dashboard")
@login_required
def dashboard():
    with db() as conn:
        my_donations = conn.execute("SELECT * FROM donations WHERE user_id=? ORDER BY created_at DESC",
                                    (session["user_id"],)).fetchall()
        incoming = conn.execute("""SELECT requests.*, donations.title, donations.location,
            users.name AS requester_name FROM requests
            JOIN donations ON donations.id=requests.donation_id
            JOIN users ON users.id=requests.requester_id
            WHERE donations.user_id=? ORDER BY requests.created_at DESC""",
            (session["user_id"],)).fetchall()
        my_requests = conn.execute("""SELECT requests.*, donations.title, donations.location
            FROM requests JOIN donations ON donations.id=requests.donation_id
            WHERE requests.requester_id=? ORDER BY requests.created_at DESC""",
            (session["user_id"],)).fetchall()
    return render_template("dashboard.html", donations=my_donations, incoming=incoming, my_requests=my_requests)

@app.route("/request/<int:request_id>/status", methods=["POST"])
@login_required
def update_request(request_id):
    status = request.form.get("status")
    if status not in ("Approved", "Declined", "Collected"):
        flash("Invalid status.", "error")
        return redirect(url_for("dashboard"))
    with db() as conn:
        row = conn.execute("""SELECT requests.id, donations.user_id, donations.id AS donation_id
            FROM requests JOIN donations ON donations.id=requests.donation_id
            WHERE requests.id=?""", (request_id,)).fetchone()
        if not row or row["user_id"] != session["user_id"]:
            flash("You are not allowed to update this request.", "error")
        else:
            conn.execute("UPDATE requests SET status=? WHERE id=?", (status, request_id))
            if status == "Collected":
                conn.execute("UPDATE donations SET status='Collected' WHERE id=?", (row["donation_id"],))
            flash("Request status updated.", "success")
    return redirect(url_for("dashboard"))

@app.route("/about")
def about():
    return render_template("about.html")

if __name__ == "__main__":
    app.run(debug=True)
