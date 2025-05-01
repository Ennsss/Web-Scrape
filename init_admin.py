# init_admin.py
import os
# IMPORTANT: Replace 'your_main_app_file' with the actual name of the file
# where your `app = Flask(...)` and `db = SQLAlchemy(app)` are defined.
# It might be 'app', 'run', 'main', '__init__', etc.
from app import app, db
from modules.models import User # Assuming models are in modules/models.py

# --- Configuration for the admin user ---
# Choose a secure username and password!
admin_username = 'admin'
admin_password = 'Boss!?ScrapingCrusadersKami123!' # CHANGE THIS!
# --- End Configuration ---

def create_initial_admin():
    """Function to create the admin user."""
    print(f"Attempting to create admin user: {admin_username}")

    # Check if the admin user already exists
    existing_admin = User.query.filter_by(username=admin_username, role='admin').first()

    if existing_admin:
        print(f"Admin user '{admin_username}' already exists.")
        return # Exit if already exists

    if not admin_password or len(admin_password) < 8:
        print("Error: Password in script is empty or less than 8 characters long. Please edit init_admin.py.")
        return

    try:
        # Create the user instance
        admin_user = User(username=admin_username, role='admin') # Set the role explicitly

        # Set and hash the password using the method in your User model
        admin_user.set_password(admin_password)

        # Add the user to the database session
        db.session.add(admin_user)

        # Commit the changes to the database
        db.session.commit()

        print(f"Admin user '{admin_username}' created successfully!")
    except Exception as e:
        db.session.rollback()
        print(f"Error creating admin user: {e}")

if __name__ == '__main__':
    # IMPORTANT: We need the Flask app context to interact with the database
    with app.app_context():
        create_initial_admin()
    print("Script finished.")