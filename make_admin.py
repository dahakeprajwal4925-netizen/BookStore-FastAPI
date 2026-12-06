
from app.database import SessionLocal
from app.models.user import User


def make_admin():
    email = input("Enter registered user's email: ").strip().lower()

    db = SessionLocal()

    try:
        user = db.query(User).filter(
            User.email == email
        ).first()

        if user is None:
            print("User not found. Register the user first.")
            return

        if user.role == "admin":
            print("This user is already an admin.")
            return

        user.role = "admin"
        db.commit()

        print(f"Success! {user.email} is now an admin.")

    except Exception as error:
        db.rollback()
        print("Failed to update user role:", error)

    finally:
        db.close()


if __name__ == "__main__":
    make_admin()
