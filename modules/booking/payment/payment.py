from flask import Blueprint, render_template
from flask_login import login_required, current_user
from sqlalchemy import select
from models import db, Resident, Payment

payment_bp = Blueprint("payment", __name__)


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