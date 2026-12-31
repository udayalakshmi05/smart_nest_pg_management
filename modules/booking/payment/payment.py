from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from sqlalchemy import select
from datetime import date, datetime

from models import db, Resident, Payment


payment_bp = Blueprint("payment", __name__)


# Resident: Make payment page
@payment_bp.route("/resident/payment")
@login_required
def payment_page():

    if current_user.role != "resident":
        return "Access Denied", 403

    resident = db.session.scalar(
        select(Resident).where(
            Resident.user_id == current_user.id
        )
    )

    if resident is None or resident.room is None:
        flash("No room allocated to you.", "error")
        return redirect(url_for("payment.my_payments"))

    rent = resident.room.rent

    return render_template(
        "payment.html",
        rent=rent
    )


# Resident: Create payment
@payment_bp.route(
    "/resident/make-payment",
    methods=["POST"]
)
@login_required
def make_payment():

    if current_user.role != "resident":
        return "Access Denied", 403

    resident = db.session.scalar(
        select(Resident).where(
            Resident.user_id == current_user.id
        )
    )

    if resident is None or resident.room is None:
        flash("No allocated room found.", "error")
        return redirect(url_for("payment.payment_page"))

    month = request.form.get("month", "").strip()

    try:
        datetime.strptime(month, "%Y-%m")
    except ValueError:
        flash("Please select a valid month.", "error")
        return redirect(url_for("payment.payment_page"))

    existing = db.session.scalar(
        select(Payment).where(
            Payment.resident_id == resident.id,
            Payment.month == month
        )
    )

    if existing:
        flash("Payment record already exists for this month.", "error")
        return redirect(url_for("payment.my_payments"))

    payment = Payment(
        resident_id=resident.id,
        amount=resident.room.rent,
        month=month,
        status="pending"
    )

    try:
        db.session.add(payment)
        db.session.commit()

    except Exception:
        db.session.rollback()
        flash("Payment request failed.", "error")
        return redirect(url_for("payment.payment_page"))

    return redirect(
        url_for(
            "payment.confirm_payment",
            payment_id=payment.id
        )
    )


# Resident: Confirm demo payment
@payment_bp.route(
    "/resident/confirm-payment/<int:payment_id>",
    methods=["GET", "POST"]
)
@login_required
def confirm_payment(payment_id):

    if current_user.role != "resident":
        return "Access Denied", 403

    resident = db.session.scalar(
        select(Resident).where(
            Resident.user_id == current_user.id
        )
    )

    if resident is None:
        return "Resident Not Found", 404

    payment = db.session.scalar(
        select(Payment).where(
            Payment.id == payment_id,
            Payment.resident_id == resident.id
        )
    )

    if payment is None:
        return "Payment Not Found", 404

    if request.method == "POST":

        if payment.status != "pending":
            flash("Payment already processed.", "error")
            return redirect(url_for("payment.my_payments"))

        try:
            # Simulated successful demo payment
            payment.status = "paid"
            payment.payment_date = date.today()

            db.session.commit()

        except Exception:
            db.session.rollback()
            flash("Payment confirmation failed.", "error")
            return redirect(url_for("payment.payment_page"))

        flash("Demo payment successful!", "success")

        return redirect(url_for("payment.my_payments"))

    return render_template(
        "payment_confirm.html",
        payment=payment
    )


# Resident: View payment history
@payment_bp.route("/resident/my-payments")
@login_required
def my_payments():

    if current_user.role != "resident":
        return "Access Denied", 403

    resident = db.session.scalar(
        select(Resident).where(
            Resident.user_id == current_user.id
        )
    )

    payments = []

    if resident:
        payments = db.session.scalars(
            select(Payment)
            .where(Payment.resident_id == resident.id)
            .order_by(Payment.id.desc())
        ).all()

    return render_template(
        "my_payments.html",
        payments=payments
    )
