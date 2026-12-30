from flask import (
    Flask,
    render_template,
    request,
    redirect,
    url_for,
    flash
)

from werkzeug.security import generate_password_hash
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from config import Config
from models import db, User


app = Flask(__name__)
app.config.from_object(Config)

db.init_app(app)


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        phone = request.form.get("phone", "").strip()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")

        if not all([name, email, phone, password, confirm_password]):
            flash("All fields are required.", "error")
            return redirect(url_for("register"))

        if "@" not in email or len(email) > 150:
            flash("Enter a valid email address.", "error")
            return redirect(url_for("register"))

        if not phone.isdigit() or len(phone) != 10:
            flash("Enter a valid 10-digit phone number.", "error")
            return redirect(url_for("register"))

        if len(password) < 8:
            flash("Password must contain at least 8 characters.", "error")
            return redirect(url_for("register"))

        if password != confirm_password:
            flash("Passwords do not match.", "error")
            return redirect(url_for("register"))

        existing_user = db.session.scalar(
            select(User).where(User.email == email)
        )

        if existing_user:
            flash("Email already registered.", "error")
            return redirect(url_for("register"))

        new_user = User(
            name=name,
            email=email,
            phone=phone,
            password_hash=generate_password_hash(password),
            role="resident",
            status="active"
        )

        try:
            db.session.add(new_user)
            db.session.commit()

        except IntegrityError:
            db.session.rollback()
            flash("Email already registered.", "error")
            return redirect(url_for("register"))

        flash("Registration successful!", "success")
        return redirect(url_for("register"))

    return render_template("register.html")


with app.app_context():
    db.create_all()


if __name__ == "__main__":
    app.run(debug=True)