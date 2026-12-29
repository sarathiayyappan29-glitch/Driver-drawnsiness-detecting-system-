"""Flask backend for the Driver Drowsiness Detection System.
Place this file beside requirements.txt. Put the supplied HTML files in a
folder named templates/. Configure ADMIN_PASSWORD and SECRET_KEY in production.
"""
import os
from datetime import datetime
from functools import wraps
from io import BytesIO

from flask import Flask, render_template, request, redirect, url_for, flash, session, jsonify, make_response
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "change-this-secret-key")
app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get("DATABASE_URL", "sqlite:///driver_drowsiness.db")
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
db = SQLAlchemy(app)

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(160), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

class DriverEvent(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    driver_name = db.Column(db.String(120), nullable=False)
    event_type = db.Column(db.String(30), nullable=False)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

def admin_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not session.get("is_admin"):
            return redirect(url_for("admin_login"))
        return fn(*args, **kwargs)
    return wrapper

@app.route("/")
def home():
    return render_template("main.html")

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = (request.form.get("full_name") or request.form.get("name") or "").strip()
        email = (request.form.get("email") or "").strip().lower()
        password = request.form.get("password") or ""
        if not name or not email or not password:
            flash("Please fill in all fields.", "error")
        elif len(password) < 8:
            flash("Password must contain at least 8 characters.", "error")
        elif User.query.filter_by(email=email).first():
            flash("An account with this email already exists.", "error")
        else:
            user = User(full_name=name, email=email, password_hash=generate_password_hash(password))
            db.session.add(user)
            db.session.commit()
            session.clear()
            session["user_id"], session["user_name"] = user.id, user.full_name
            return redirect(url_for("dashboard"))
        return redirect(url_for("register"))
    return render_template("register.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = (request.form.get("email") or "").strip().lower()
        password = request.form.get("password") or ""
        user = User.query.filter_by(email=email).first()
        if user and check_password_hash(user.password_hash, password):
            session.clear()
            session["user_id"], session["user_name"] = user.id, user.full_name
            return redirect(url_for("dashboard"))
        flash("Invalid email or password.", "error")
        return redirect(url_for("login"))
    return """<!doctype html><meta name="viewport" content="width=device-width">
    <title>Driver Login</title><h2>Driver Login</h2>
    <form method="post"><input type="email" name="email" placeholder="Email" required>
    <input type="password" name="password" placeholder="Password" required>
    <button>Login</button></form><a href="/register">Create account</a>"""

@app.route("/dashboard")
def dashboard():
    if not session.get("user_id"):
        return redirect(url_for("login"))
    return render_template("index.html")

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("home"))

@app.route("/api/stats")
def api_stats():
    if not session.get("user_id") and not session.get("is_admin"):
        return jsonify(error="Authentication required"), 401
    q = DriverEvent.query
    if not session.get("is_admin"):
        q = q.filter_by(driver_name=session.get("user_name"))
    events = q.all()
    yawning = sum(e.event_type.lower() == "yawning" for e in events)
    sleepy = sum(e.event_type.lower() in ("sleepy", "drowsy") for e in events)
    return jsonify(yawning=yawning, sleepy=sleepy, total=len(events))

@app.route("/api/events", methods=["POST"])
def create_event():
    if not session.get("user_id"):
        return jsonify(error="Please log in first"), 401
    data = request.get_json(silent=True) or request.form
    kind = str(data.get("event_type", "")).strip().title()
    if kind not in ("Yawning", "Sleepy", "Drowsy"):
        return jsonify(error="event_type must be Yawning, Sleepy or Drowsy"), 400
    event = DriverEvent(driver_name=session["user_name"], event_type=kind)
    db.session.add(event)
    db.session.commit()
    return jsonify(message="Event recorded", event=kind, timestamp=event.timestamp.isoformat()), 201

@app.route("/admin", methods=["GET", "POST"])
@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    if request.method == "POST":
        username = (request.form.get("username") or "").strip()
        password = request.form.get("password") or ""
        if not os.environ.get("ADMIN_PASSWORD"):
            flash("Admin password is not configured. Set ADMIN_PASSWORD on the server.")
        elif username == os.environ.get("ADMIN_USERNAME", "admin") and password == os.environ["ADMIN_PASSWORD"]:
            session.clear()
            session["is_admin"] = True
            return redirect(url_for("admin_dashboard"))
        else:
            flash("Invalid admin username or password.")
        return redirect(url_for("admin_login"))
    return render_template("admin.html")

@app.route("/admin/dashboard")
@admin_required
def admin_dashboard():
    yawning = DriverEvent.query.filter_by(event_type="Yawning").count()
    sleepy = DriverEvent.query.filter(DriverEvent.event_type.in_(["Sleepy", "Drowsy"])).count()
    total = DriverEvent.query.count()
    return render_template("admin_dashboard.html", yawning=yawning, sleepy=sleepy, total=total)

@app.route("/admin/logs")
@admin_required
def admin_logs():
    logs = DriverEvent.query.order_by(DriverEvent.timestamp.desc()).all()
    return render_template("admin_driver_logs.html", logs=logs)

@app.route("/admin/report.pdf")
@admin_required
def admin_report():
    try:
        from reportlab.lib import colors
        from reportlab.lib.pagesizes import A4
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
        from reportlab.lib.styles import getSampleStyleSheet
    except ImportError:
        return "PDF report requires reportlab. Install it with: pip install reportlab", 501
    output = BytesIO()
    events = DriverEvent.query.order_by(DriverEvent.timestamp.desc()).all()
    rows = [["Driver", "Event", "Date & Time"]]
    rows += [[e.driver_name, e.event_type, e.timestamp.strftime("%Y-%m-%d %H:%M:%S")] for e in events]
    table = Table(rows, repeatRows=1)
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#17365D")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("FONTSIZE", (0, 0), (-1, -1), 8),
    ]))
    doc = SimpleDocTemplate(output, pagesize=A4)
    doc.build([Paragraph("Driver Drowsiness Detection - Event Report", getSampleStyleSheet()["Title"]), Spacer(1, 12), table])
    response = make_response(output.getvalue())
    response.headers["Content-Type"] = "application/pdf"
    response.headers["Content-Disposition"] = "attachment; filename=driver_drowsiness_report.pdf"
    return response

@app.route("/admin/reset", methods=["POST"])
@admin_required
def reset_statistics():
    DriverEvent.query.delete()
    db.session.commit()
    flash("Event statistics have been reset.")
    return redirect(url_for("admin_dashboard"))

with app.app_context():
    db.create_all()

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)
