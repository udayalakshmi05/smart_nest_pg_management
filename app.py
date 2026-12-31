from flask import (
    Flask,
    render_template,
    request,
    redirect,
    url_for,
    flash
)

from flask_login import (
    LoginManager,
    login_user,
    login_required,
    logout_user,
    current_user
)

from flask_wtf.csrf import CSRFProtect


from werkzeug.security import (
    generate_password_hash,
    check_password_hash
)
from decimal import Decimal, InvalidOperation

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from config import Config
from models import (
    db,
    User,
    PGProperty,
    Room,
    Resident,
    Booking,
    Payment
)

# Create Flask application
app = Flask(__name__)

# Load configuration
app.config.from_object(Config)

# Set secret key if not configured
if not app.config.get("SECRET_KEY"):
    app.config["SECRET_KEY"] = "smart_nest_demo_secret_key"

# Connect database
db.init_app(app)

# Enable CSRF protection
csrf = CSRFProtect(app)

# Initialize login manager
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = "login"


# Load logged-in user
@login_manager.user_loader
def load_user(user_id):

    try:
        user = db.session.get(User, int(user_id))

        if user and user.status == "active":
            return user

        return None

    except (ValueError, TypeError):
        return None


# Homepage
@app.route("/")
def home():
    return render_template("index.html")


# Registration
@app.route("/register", methods=["GET", "POST"])
def register():

    if current_user.is_authenticated:
        return redirect(url_for("dashboard"))

    if request.method == "POST":

        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        phone = request.form.get("phone", "").strip()
        password = request.form.get("password", "")
        confirm_password = request.form.get(
            "confirm_password", ""
        )

        if not all([
            name,
            email,
            phone,
            password,
            confirm_password
        ]):
            flash("All fields are required.", "error")
            return redirect(url_for("register"))

        if "@" not in email or len(email) > 150:
            flash("Enter a valid email address.", "error")
            return redirect(url_for("register"))

        if not phone.isdigit() or len(phone) != 10:
            flash("Enter a valid 10-digit phone number.", "error")
            return redirect(url_for("register"))

        if len(password) < 8:
            flash(
                "Password must contain at least 8 characters.",
                "error"
            )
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

        flash(
            "Registration successful! Please login.",
            "success"
        )

        return redirect(url_for("login"))

    return render_template("register.html")


# Login
@app.route("/login", methods=["GET", "POST"])
def login():

    if current_user.is_authenticated:
        return redirect(url_for("dashboard"))

    if request.method == "POST":

        email = request.form.get(
            "email", ""
        ).strip().lower()

        password = request.form.get(
            "password", ""
        )

        user = db.session.scalar(
            select(User).where(User.email == email)
        )

        if (
            user is None
            or user.status != "active"
            or not check_password_hash(
                user.password_hash,
                password
            )
        ):
            flash("Invalid email or password.", "error")
            return redirect(url_for("login"))

        login_user(user)

        flash("Login successful!", "success")

        return redirect(url_for("dashboard"))

    return render_template("login.html")


# Dashboard based on role
@app.route("/dashboard")
@login_required
def dashboard():

    if current_user.role == "admin":
        return redirect(url_for("admin_dashboard"))

    elif current_user.role == "manager":
        return redirect(url_for("manager_dashboard"))

    elif current_user.role == "resident":
        return render_template(
            "dashboard.html",
            user=current_user
        )

    return "Invalid user role", 403


# Admin dashboard
@app.route("/admin/dashboard")
@login_required
def admin_dashboard():

    if current_user.role != "admin":
        return "Access Denied", 403

    return render_template(
        "admin_dashboard.html",
        user=current_user
    )
# View all users
@app.route("/admin/users")
@login_required
def manage_users():

    if current_user.role != "admin":
        return "Access Denied", 403

    users = db.session.scalars(
        select(User).order_by(User.id)
    ).all()

    return render_template(
        "manage_users.html",
        users=users
    )


# Activate or deactivate a user
@app.route("/admin/users/<int:user_id>/toggle", methods=["POST"])
@login_required
def toggle_user_status(user_id):

    if current_user.role != "admin":
        return "Access Denied", 403

    user = db.session.get(User, user_id)

    if user is None:
        return "User Not Found", 404

    # Protect admin accounts
    if user.role == "admin":
        flash("Admin accounts cannot be modified here.", "error")
        return redirect(url_for("manage_users"))

    if user.status == "active":
        user.status = "inactive"
    else:
        user.status = "active"

    db.session.commit()

    flash("User status updated successfully.", "success")

    return redirect(url_for("manage_users"))



# Manager dashboard
@app.route("/manager/dashboard")
@login_required
def manager_dashboard():

    if current_user.role != "manager":
        return "Access Denied", 403

    return render_template(
        "manager_dashboard.html",
        user=current_user
    )


# Logout
@app.route("/logout", methods=["POST"])
@login_required
def logout():

    logout_user()

    flash("Logged out successfully.", "success")

    return redirect(url_for("login"))

# Create Manager Account
@app.route("/admin/create-manager", methods=["GET", "POST"])
@login_required
def create_manager():

    if current_user.role != "admin":
        return "Access Denied", 403

    if request.method == "POST":

        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        phone = request.form.get("phone", "").strip()
        password = request.form.get("password", "")

        if not all([name, email, phone, password]):
            flash("All fields are required.", "error")
            return redirect(url_for("create_manager"))

        if "@" not in email or len(email) > 150:
            flash("Enter a valid email address.", "error")
            return redirect(url_for("create_manager"))

        if not phone.isdigit() or len(phone) != 10:
            flash("Enter a valid 10-digit phone number.", "error")
            return redirect(url_for("create_manager"))

        if len(password) < 8:
            flash(
                "Password must contain at least 8 characters.",
                "error"
            )
            return redirect(url_for("create_manager"))

        existing_user = db.session.scalar(
            select(User).where(User.email == email)
        )

        if existing_user:
            flash("Email already registered.", "error")
            return redirect(url_for("create_manager"))

        manager = User(
            name=name,
            email=email,
            phone=phone,
            password_hash=generate_password_hash(password),
            role="manager",
            status="active"
        )

        try:
            db.session.add(manager)
            db.session.commit()

        except IntegrityError:
            db.session.rollback()
            flash("Email already registered.", "error")
            return redirect(url_for("create_manager"))

        flash("Manager account created successfully!", "success")

        return redirect(url_for("manage_users"))

    return render_template("create_manager.html")

# Add PG Property
@app.route("/manager/add-pg", methods=["GET", "POST"])
@login_required
def add_pg():

    if current_user.role != "manager":
        return "Access Denied", 403

    if request.method == "POST":

        name = request.form.get("name", "").strip()
        address = request.form.get("address", "").strip()
        facilities = request.form.get("facilities", "").strip()
        rules = request.form.get("rules", "").strip()
        contact_info = request.form.get("contact_info", "").strip()

        if not name or not address:
            flash("PG name and address are required.", "error")
            return redirect(url_for("add_pg"))

        if len(name) > 150 or len(address) > 255 or len(contact_info) > 100:
            flash("One or more fields are too long.", "error")
            return redirect(url_for("add_pg"))

        pg = PGProperty(
            manager_id=current_user.id,
            name=name,
            address=address,
            facilities=facilities,
            rules=rules,
            contact_info=contact_info,
            status="active"
        )

        db.session.add(pg)
        db.session.commit()

        flash("PG added successfully!", "success")

        return redirect(url_for("view_pgs"))

    return render_template("add_pg.html")

# View PG Properties
@app.route("/manager/pgs")
@login_required
def view_pgs():

    if current_user.role != "manager":
        return "Access Denied", 403

    pgs = db.session.scalars(
        select(PGProperty).where(
            PGProperty.manager_id == current_user.id
        )
    ).all()

    return render_template(
        "view_pgs.html",
        pgs=pgs
    )

# Edit PG Property
@app.route("/manager/edit-pg/<int:pg_id>", methods=["GET", "POST"])
@login_required
def edit_pg(pg_id):

    if current_user.role != "manager":
        return "Access Denied", 403

    pg = db.session.get(PGProperty, pg_id)

    if pg is None:
        return "PG Not Found", 404

    if pg.manager_id != current_user.id:
        return "Access Denied", 403

    if request.method == "POST":

        name = request.form.get("name", "").strip()
        address = request.form.get("address", "").strip()
        contact_info = request.form.get("contact_info", "").strip()

        if not name or not address:
            flash("Name and address are required.", "error")
            return redirect(url_for("edit_pg", pg_id=pg_id))

        if len(name) > 150 or len(address) > 255 or len(contact_info) > 100:
            flash("One or more fields are too long.", "error")
            return redirect(url_for("edit_pg", pg_id=pg_id))

        pg.name = name
        pg.address = address
        pg.facilities = request.form.get("facilities", "").strip()
        pg.rules = request.form.get("rules", "").strip()
        pg.contact_info = contact_info

        db.session.commit()

        flash("PG updated successfully!", "success")

        return redirect(url_for("view_pgs"))

    return render_template(
        "edit_pg.html",
        pg=pg
    )

# Add Room
@app.route("/manager/add-room", methods=["GET", "POST"])
@login_required
def add_room():

    if current_user.role != "manager":
        return "Access Denied", 403

    pgs = db.session.scalars(
        select(PGProperty).where(
            PGProperty.manager_id == current_user.id
        )
    ).all()

    if request.method == "POST":

        pg_id = request.form.get("pg_id", type=int)
        room_number = request.form.get("room_number", "").strip()
        capacity_text = request.form.get("capacity", "").strip()
        rent_text = request.form.get("rent", "").strip()

        if not pg_id or not room_number:
            flash("All fields are required.", "error")
            return redirect(url_for("add_room"))

        if len(room_number) > 20:
            flash("Room number is too long.", "error")
            return redirect(url_for("add_room"))

        try:
            capacity = int(capacity_text)
            rent = Decimal(rent_text)

        except (ValueError, InvalidOperation):
            flash("Enter valid capacity and rent.", "error")
            return redirect(url_for("add_room"))

        if capacity <= 0 or not rent.is_finite() or rent <= 0:
            flash("Capacity and rent must be positive.", "error")
            return redirect(url_for("add_room"))

        if rent > Decimal("99999999.99"):
            flash("Rent exceeds the allowed amount.", "error")
            return redirect(url_for("add_room"))

        pg = db.session.get(PGProperty, pg_id)

        if pg is None or pg.manager_id != current_user.id:
            return "Access Denied", 403

        existing_room = db.session.scalar(
            select(Room).where(
                Room.pg_id == pg_id,
                Room.room_number == room_number
            )
        )

        if existing_room:
            flash("Room number already exists in this PG.", "error")
            return redirect(url_for("add_room"))

        room = Room(
            pg_id=pg_id,
            room_number=room_number,
            capacity=capacity,
            rent=rent,
            status="active"
        )

        try:
            db.session.add(room)
            db.session.commit()

        except IntegrityError:
            db.session.rollback()
            flash("Room number already exists in this PG.", "error")
            return redirect(url_for("add_room"))

        flash("Room added successfully!", "success")

        return redirect(url_for("view_rooms"))

    return render_template("add_room.html", pgs=pgs)

# View Rooms
@app.route("/manager/rooms")
@login_required
def view_rooms():

    if current_user.role != "manager":
        return "Access Denied", 403

    rooms = db.session.scalars(
        select(Room)
        .join(PGProperty, Room.pg_id == PGProperty.id)
        .where(PGProperty.manager_id == current_user.id)
        .order_by(PGProperty.name, Room.room_number)
    ).all()

    return render_template(
        "view_rooms.html",
        rooms=rooms
    )
# Edit Room
@app.route("/manager/edit-room/<int:room_id>", methods=["GET", "POST"])
@login_required
def edit_room(room_id):

    if current_user.role != "manager":
        return "Access Denied", 403

    room = db.session.get(Room, room_id)

    if room is None:
        return "Room Not Found", 404

    if room.pg.manager_id != current_user.id:
        return "Access Denied", 403

    if request.method == "POST":

        room_number = request.form.get("room_number", "").strip()
        capacity_text = request.form.get("capacity", "").strip()
        rent_text = request.form.get("rent", "").strip()
        status = request.form.get("status", "").strip()

        if not room_number or len(room_number) > 20:
            flash("Enter a valid room number.", "error")
            return redirect(url_for("edit_room", room_id=room_id))

        try:
            capacity = int(capacity_text)
            rent = Decimal(rent_text)

        except (ValueError, InvalidOperation):
            flash("Enter valid capacity and rent.", "error")
            return redirect(url_for("edit_room", room_id=room_id))

        if capacity <= 0 or not rent.is_finite() or rent <= 0:
            flash("Capacity and rent must be positive.", "error")
            return redirect(url_for("edit_room", room_id=room_id))

        if rent > Decimal("99999999.99"):
            flash("Rent exceeds the allowed amount.", "error")
            return redirect(url_for("edit_room", room_id=room_id))

        if status not in ["active", "inactive"]:
            flash("Invalid room status.", "error")
            return redirect(url_for("edit_room", room_id=room_id))

        duplicate = db.session.scalar(
            select(Room).where(
                Room.pg_id == room.pg_id,
                Room.room_number == room_number,
                Room.id != room.id
            )
        )

        if duplicate:
            flash("Room number already exists.", "error")
            return redirect(url_for("edit_room", room_id=room_id))

        room.room_number = room_number
        room.capacity = capacity
        room.rent = rent
        room.status = status

        try:
            db.session.commit()

        except IntegrityError:
            db.session.rollback()
            flash("Room number already exists.", "error")
            return redirect(url_for("edit_room", room_id=room_id))

        flash("Room updated successfully!", "success")

        return redirect(url_for("view_rooms"))

    return render_template(
        "edit_room.html",
        room=room
    )
# Register Booking Blueprint
from modules.booking.booking import booking_bp

app.register_blueprint(booking_bp)
from modules.booking.payment.payment import payment_bp

app.register_blueprint(payment_bp)
# Create database tables
with app.app_context():
    db.create_all()


# Start Flask application
if __name__ == "__main__":
    app.run(debug=True)