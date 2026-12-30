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