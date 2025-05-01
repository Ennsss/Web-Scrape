# modules/api.py
from flask import Blueprint, jsonify, request
from modules.models import db, User

# IMPORTANT: These API endpoints currently lack authentication and authorization.
# Anyone could potentially call them. Add protection (e.g., API keys, session checks)
# if these are intended for protected use.

api_bp = Blueprint('api', __name__)

@api_bp.route('/users', methods=['GET'])
def get_users():
    """Return a list of all users (username and role only)."""
    # Add authentication/authorization check here if needed
    try:
        users = User.query.all()
        # Use the to_dict() method to safely represent users
        return jsonify([user.to_dict() for user in users]), 200
    except Exception as e:
        return jsonify({"error": f"Failed to retrieve users: {str(e)}"}), 500


@api_bp.route('/users', methods=['POST'])
def create_user():
    """
    Create a new user via API.
    Expects JSON with 'username' and 'password' fields.
    Role defaults to 'user'.
    """
    # Add authentication/authorization check here if needed (e.g., only allow admins?)
    data = request.get_json()
    if not data or not data.get('username') or not data.get('password'):
        return jsonify({"error": "Missing username or password"}), 400

    username = data['username'].strip()
    password = data['password']

    if not username:
         return jsonify({"error": "Username cannot be empty"}), 400
    if len(password) < 8:
         return jsonify({"error": "Password must be at least 8 characters"}), 400

    if User.query.filter_by(username=username).first():
        return jsonify({"error": f"User '{username}' already exists"}), 409 # 409 Conflict

    try:
        # Create user instance
        user = User(username=username)
        # HASH THE PASSWORD using the method from the model
        user.set_password(password)
        # Add role if provided in JSON, otherwise defaults to 'user'
        user.role = data.get('role', 'user').strip().lower()
        if user.role not in ['user', 'admin']:
             return jsonify({"error": "Invalid role specified. Must be 'user' or 'admin'."}), 400

        db.session.add(user)
        db.session.commit()

        # Return the created user's data (excluding password hash)
        return jsonify(user.to_dict()), 201 # 201 Created
    except Exception as e:
        db.session.rollback()
        return jsonify({"error": f"Failed to create user: {str(e)}"}), 500

# You could add endpoints for updating roles, deleting users (with admin checks)
# GET /users/<int:user_id>
# PUT /users/<int:user_id> (e.g., update role)
# DELETE /users/<int:user_id>