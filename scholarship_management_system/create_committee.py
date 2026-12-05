
import getpass
import database as db

def create_committee_account():
    print("====================================")
    print("  COMMITTEE MEMBER ACCOUNT CREATION")
    print("====================================")

    full_name = input("Full name: ").strip()
    email = input("Email address: ").strip().lower()

    password = getpass.getpass("Password: ")
    confirm_password = getpass.getpass("Confirm password: ")

    if not full_name or not email:
        print("Error: Name and email are required.")
        return

    if len(password) < 8:
        print("Error: Password must be at least 8 characters.")
        return

    if password != confirm_password:
        print("Error: Passwords do not match.")
        return

    try:
        db.create_user(
            full_name,
            email,
            password,
            "committee"
        )

        print("\nSUCCESS!")
        print("Committee Member account created.")
        print("Name:", full_name)
        print("Email:", email)
        print("Role: committee")

    except ValueError as error:
        print("\nAccount creation failed:", error)

if __name__ == "__main__":
    create_committee_account()
