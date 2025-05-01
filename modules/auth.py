# modules/auth.py
from flask import Blueprint, render_template, request, redirect, url_for, session, flash, abort
import os
import base64
from functools import wraps # For decorators
# --- MODIFIED: Import Feedback model ---
from modules.models import db, User, load_user, Feedback
import re # Import regex module for password validation

auth_bp = Blueprint('auth', __name__)

# --- Decorators for Route Protection ---

def login_required(f):
    """Ensures user is logged in."""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash("Please log in to access this page.", "info")
            return redirect(url_for('auth.login', next=request.url))
        return f(*args, **kwargs)
    return decorated_function

def admin_required(f):
    """Ensures user is logged in and is an admin."""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash("Please log in to access this page.", "info")
            return redirect(url_for('auth.login', next=request.url))
        if session.get('role') != 'admin':
            flash("You do not have permission to access this page.", "danger")
            # Redirect to home or abort with 403 Forbidden
            return redirect(url_for('scraping.home'))
            # Or: abort(403)
        return f(*args, **kwargs)
    return decorated_function

# --- Password Validation Helper ---
def is_password_strong(password):
    """Checks if password meets complexity requirements."""
    if len(password) < 8:
        return False, "Password must be at least 8 characters long."
    if not re.search(r"\d", password):
        return False, "Password must contain at least one number."
    # Define allowed special characters (adjust as needed)
    if not re.search(r"[!@#$%^&*(),.?\":{}|<>]", password):
        return False, "Password must contain at least one special character (!@#$%^&*(),.?\":{}|<>)."
    return True, ""

# --- Routes ---

@auth_bp.route('/')
def index():
    # Redirect to home if logged in, otherwise to login
    if 'user_id' in session:
        return redirect(url_for('scraping.home'))
    return redirect(url_for('auth.login'))

@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get("username")
        password = request.form.get("password")

        if not username or not password:
            flash("❌ Username and password are required.", "danger")
            return render_template('login.html', title="Login", show_account_info=True) # Keep showing info on error

        user = User.query.filter_by(username=username).first()

        if user and user.check_password(password):
            # Store essential info in session
            session.clear() # Clear previous session data
            session['user_id'] = user.id
            session['username'] = user.username
            session['role'] = user.role
            session.permanent = True # Make session persistent (optional)

            flash(f"Logged in successfully as {user.username}!", "success")

            # Redirect to originally requested page or home
            next_url = request.args.get('next')
            if next_url:
                 # Basic validation to prevent open redirect
                 # You might want a more robust check depending on your needs
                 from urllib.parse import urlparse, urljoin
                 target_url = urljoin(request.host_url, next_url)
                 if urlparse(target_url).netloc == urlparse(request.host_url).netloc:
                     return redirect(target_url)

            return redirect(url_for('scraping.home'))
        else:
            flash("❌ Invalid username or password.", "danger")

    # For GET request or failed POST, render login page
    # Pass a flag to show account request info
    return render_template('login.html', title="Login", show_account_info=True)


# REMOVED public /create_account route

@auth_bp.route('/admin/create_user', methods=['GET', 'POST'])
@admin_required # Protect this route - only admins can access
def admin_create_user():
    if request.method == 'POST':
        username = request.form.get("username", "").strip()
        password = request.form.get("password")
        confirm_password = request.form.get("confirm_password")
        # Optional: Allow admin to set role during creation
        role = request.form.get("role", "user").strip().lower()
        validation_error = False # Flag for errors

        if role not in ['user', 'admin']:
             flash("❌ Invalid role specified. Must be 'user' or 'admin'.", "danger")
             validation_error = True

        # Check for existing user.
        existing_user = User.query.filter_by(username=username).first()
        if existing_user:
            flash(f"❌ Username '{username}' already exists.", "danger")
            validation_error = True
        elif not username or not password:
            flash("❌ Username and password cannot be empty.", "danger")
            validation_error = True
        elif password != confirm_password:
            flash("❌ Passwords do not match.", "danger")
            validation_error = True
        else:
            # Password Complexity Check
            is_strong, strength_message = is_password_strong(password)
            if not is_strong:
                flash(f"❌ Password is not strong enough: {strength_message}", "danger")
                validation_error = True

        if not validation_error:
            try:
                new_user = User(username=username, role=role)
                new_user.set_password(password) # Hash the password
                db.session.add(new_user)
                db.session.commit()
                flash(f"✅ Account for '{username}' ({role}) created successfully!", "success")
                return redirect(url_for('auth.admin_create_user')) # Redirect back to create form or an admin dashboard
            except Exception as e:
                 db.session.rollback()
                 flash(f"❌ Failed to create account: {str(e)}", "danger")
                 # Keep user inputs in form on unexpected error
                 return render_template('admin_create_user.html', title="Admin: Create User", username=username, role=role)

        # If validation failed or error occurred, re-render form with submitted values (except password)
        return render_template('admin_create_user.html', title="Admin: Create User", username=username, role=role)

    # Handle GET request
    return render_template('admin_create_user.html', title="Admin: Create User")


@auth_bp.route('/logout')
@login_required # Must be logged in to log out
def logout():
    # Clear all relevant session keys
    session.pop('user_id', None)
    session.pop('username', None)
    session.pop('role', None)
    # Clear any scraping-related session data as well upon logout
    session.pop('cleaned_content', None)
    session.pop('analysis', None)
    session.pop('is_analysis_table', None)
    session.pop('last_url', None)
    session.pop('last_prompt', None)

    flash("You have been logged out.", "info")
    return redirect(url_for('auth.login'))


# --- NEW: Admin Route to View Feedbacks ---
@auth_bp.route('/admin/feedbacks')
@admin_required
def admin_view_feedbacks():
    """Displays all submitted feedback to admins."""
    try:
        # Query feedbacks, order by newest first, and load user info efficiently
        feedbacks = Feedback.query.options(db.joinedload(Feedback.user)).order_by(Feedback.timestamp.desc()).all()
        print(f"[ADMIN] Fetched {len(feedbacks)} feedback entries for viewing.")
    except Exception as e:
        flash(f"❌ Error retrieving feedback: {str(e)}", "danger")
        print(f"[ERROR] Failed to fetch feedback for admin view: {str(e)}")
        feedbacks = [] # Pass an empty list to the template on error

    return render_template('admin_feedbacks.html', feedbacks=feedbacks, title="Admin: View Feedbacks")