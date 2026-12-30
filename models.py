from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin

db = SQLAlchemy()


class User(UserMixin, db.Model):

    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)

    name = db.Column(db.String(100), nullable=False)

    email = db.Column(
        db.String(150),
        unique=True,
        nullable=False
    )

    phone = db.Column(db.String(15), nullable=False)

    password_hash = db.Column(db.String(255), nullable=False)

    role = db.Column(
        db.String(20),
        nullable=False,
        default="resident"
    )

    status = db.Column(
        db.String(20),
        nullable=False,
        default="active"
    )


class PGProperty(db.Model):

    __tablename__ = "pg_properties"

    id = db.Column(
        db.Integer,
        primary_key=True
    )
    manager_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=False
    )

    name = db.Column(
        db.String(150),
        nullable=False
    )

    address = db.Column(
        db.String(255),
        nullable=False
    )

    facilities = db.Column(
        db.Text,
        nullable=True
    )

    rules = db.Column(
        db.Text,
        nullable=True
    )

    contact_info = db.Column(
        db.String(100),
        nullable=True
    )

    status = db.Column(
        db.String(20),
        nullable=False,
        default="active"
    )

    manager = db.relationship(
        "User",
        backref="pg_properties"
    )
class Room(db.Model):
    __tablename__ = "rooms"

    __table_args__ = (
        db.UniqueConstraint(
            "pg_id",
            "room_number",
            name="uq_pg_room_number"
        ),
    )

    id = db.Column(db.Integer, primary_key=True)

    pg_id = db.Column(
        db.Integer,
        db.ForeignKey("pg_properties.id"),
        nullable=False
    )

    room_number = db.Column(
        db.String(20),
        nullable=False
    )

    capacity = db.Column(
        db.Integer,
        nullable=False
    )

    rent = db.Column(
        db.Numeric(10, 2),
        nullable=False
    )

    status = db.Column(
        db.String(20),
        nullable=False,
        default="active"
    )

    pg = db.relationship(
        "PGProperty",
        backref="rooms"
    )
    # Resident Model
class Resident(db.Model):

    __tablename__ = "residents"

    id = db.Column(db.Integer, primary_key=True)

    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        unique=True,
        nullable=False
    )

    room_id = db.Column(
        db.Integer,
        db.ForeignKey("rooms.id"),
        nullable=True
    )

    move_in = db.Column(db.Date, nullable=True)

    move_out = db.Column(db.Date, nullable=True)

    user = db.relationship("User", backref="resident")

    room = db.relationship("Room", backref="residents")


# Booking Model
class Booking(db.Model):

    __tablename__ = "bookings"

    id = db.Column(db.Integer, primary_key=True)

    resident_id = db.Column(
        db.Integer,
        db.ForeignKey("residents.id"),
        nullable=False
    )

    room_id = db.Column(
        db.Integer,
        db.ForeignKey("rooms.id"),
        nullable=False
    )

    booking_date = db.Column(
        db.Date,
        nullable=False,
        default=db.func.current_date()
    )

    status = db.Column(
        db.String(20),
        nullable=False,
        default="pending"
    )

    resident = db.relationship("Resident", backref="bookings")

    room = db.relationship("Room", backref="bookings")
class Payment(db.Model):

    __tablename__ = "payments"

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    resident_id = db.Column(
        db.Integer,
        db.ForeignKey("residents.id"),
        nullable=False
    )

    amount = db.Column(
        db.Numeric(10, 2),
        nullable=False
    )

    payment_date = db.Column(
        db.Date,
        nullable=True
    )

    month = db.Column(
        db.String(20),
        nullable=False
    )

    status = db.Column(
        db.String(20),
        default="pending",
        nullable=False
    )

    resident = db.relationship(
        "Resident",
        backref="payments"
    )