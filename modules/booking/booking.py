from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from sqlalchemy import select
from datetime import date
from sqlalchemy import func

from models import db,User, PGProperty, Room, Resident, Booking


# Create Booking Blueprint
booking_bp = Blueprint("booking", __name__)


# View available rooms
@booking_bp.route("/resident/rooms")
@login_required
def available_rooms():

    if current_user.role != "resident":
        return "Access Denied", 403

    rooms = db.session.scalars(
        select(Room)
        .join(PGProperty)
        .where(
            Room.status == "active",
            PGProperty.status == "active"
        )
        .order_by(PGProperty.name, Room.room_number)
    ).all()

    return render_template(
        "booking.html",
        rooms=rooms
    )


# Request room booking
@booking_bp.route(
    "/resident/book/<int:room_id>",
    methods=["POST"]
)
@login_required
def request_booking(room_id):

    if current_user.role != "resident":
        return "Access Denied", 403

    room = db.session.get(Room, room_id)

    if (
        room is None
        or room.status != "active"
        or room.pg.status != "active"
    ):
        flash("Room is unavailable.", "error")
        return redirect(url_for("booking.available_rooms"))

    resident = db.session.scalar(
        select(Resident).where(
            Resident.user_id == current_user.id
        )
    )

    if resident is None:
        resident = Resident(user_id=current_user.id)
        db.session.add(resident)
        db.session.flush()

    if resident.room_id is not None:
        flash("You already have an allocated room.", "error")
        return redirect(url_for("booking.available_rooms"))

    existing = db.session.scalar(
        select(Booking).where(
            Booking.resident_id == resident.id,
            Booking.status == "pending"
        )
    )

    if existing:
        flash("You already have a pending booking.", "error")
        return redirect(url_for("booking.available_rooms"))

    booking = Booking(
        resident_id=resident.id,
        room_id=room.id,
        status="pending"
    )

    try:
        db.session.add(booking)
        db.session.commit()

    except Exception:
        db.session.rollback()
        flash("Booking request failed. Please try again.", "error")
        return redirect(url_for("booking.available_rooms"))

    flash("Booking request submitted successfully!", "success")

    return redirect(url_for("booking.available_rooms"))
# Manager: View booking requests
@booking_bp.route("/manager/bookings")
@login_required
def manager_bookings():

    if current_user.role != "manager":
        return "Access Denied", 403

    bookings = db.session.scalars(
        select(Booking)
        .join(Resident, Booking.resident_id == Resident.id)
        .join(User, Resident.user_id == User.id)
        .join(Room, Booking.room_id == Room.id)
        .join(PGProperty, Room.pg_id == PGProperty.id)
        .where(PGProperty.manager_id == current_user.id)
        .order_by(Booking.booking_date.desc())
    ).all()

    return render_template(
        "manager_bookings.html",
        bookings=bookings
    )


# Manager: Approve or reject booking
@booking_bp.route(
    "/manager/booking/<int:booking_id>/<action>",
    methods=["POST"]
)
@login_required
def update_booking(booking_id, action):

    if current_user.role != "manager":
        return "Access Denied", 403

    if action not in ["approve", "reject"]:
        return "Invalid action", 400

    booking = db.session.scalar(
        select(Booking)
        .join(Room)
        .join(PGProperty)
        .where(
            Booking.id == booking_id,
            PGProperty.manager_id == current_user.id
        )
        .with_for_update()
    )

    if booking is None:
        return "Booking Not Found", 404

    if booking.status != "pending":
        flash("This booking has already been processed.", "error")
        return redirect(url_for("booking.manager_bookings"))

    if action == "reject":
        booking.status = "rejected"

    else:
        room = booking.room
        resident = booking.resident

        if room.status != "active" or room.pg.status != "active":
            flash("This room is inactive.", "error")
            return redirect(url_for("booking.manager_bookings"))

        if resident.room_id is not None:
            flash("Resident already has an allocated room.", "error")
            return redirect(url_for("booking.manager_bookings"))

        occupied = db.session.scalar(
            select(func.count(Resident.id)).where(
                Resident.room_id == room.id
            )
        )

        if occupied >= room.capacity:
            flash("Room is already full.", "error")
            return redirect(url_for("booking.manager_bookings"))

        resident.room_id = room.id
        resident.move_in = date.today()
        booking.status = "approved"

    db.session.commit()

    flash(
        "Booking " + action + "d successfully!",
        "success"
    )

    return redirect(url_for("booking.manager_bookings"))
# Resident: View booking status
@booking_bp.route("/resident/my-bookings")
@login_required
def my_bookings():

    if current_user.role != "resident":
        return "Access Denied", 403

    resident = db.session.scalar(
        select(Resident).where(
            Resident.user_id == current_user.id
        )
    )

    bookings = []

    if resident:
        bookings = db.session.scalars(
            select(Booking)
            .where(Booking.resident_id == resident.id)
            .order_by(Booking.booking_date.desc())
        ).all()

    return render_template(
        "my_bookings.html",
        bookings=bookings
    )