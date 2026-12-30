import getpass

from sqlalchemy import select
from werkzeug.security import generate_password_hash

from app import app
from models import db, User


with app.app_context():

    print("SMART NEST - CREATE ADMIN ACCOUNT")

    name = input("Enter Admin Name: ").strip()
    email = input("Enter Admin Email: ").strip().lower()
    phone = input("Enter Phone Number: ").strip()

    password = getpass.getpass("Enter Password: ")
    confirm_password = getpass.getpass("Confirm Password: ")

    if not all([name, email, phone, password]):
        print("All fields are required.")

    elif "@" not in email:
        print("Invalid email address.")

    elif not phone.isdigit() or len(phone) != 10:
        print("Enter a valid 10-digit phone number.")

    elif len(password) < 8:
        print("Password must contain at least 8 characters.")

    elif password != confirm_password:
        print("Passwords do not match.")

    else:

        existing_user = db.session.scalar(
            select(User).where(User.email == email)
        )

        if existing_user:
            print("Email already registered.")

        else:
            admin = User(
                name=name,
                email=email,
                phone=phone,
                password_hash=generate_password_hash(password),
                role="admin",
                status="active"
            )

            db.session.add(admin)
            db.session.commit()

            print("Admin account created successfully!")