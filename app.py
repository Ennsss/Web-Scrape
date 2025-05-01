# Example: In your main app file (e.g., app.py)

from flask import Flask, session # Keep session import from flask
from flask_session import Session # Import the extension
from modules.auth import auth_bp
from modules.scraping import scraping_bp
from modules.api import api_bp
from modules.models import db
import os

# --- Basic App Setup ---
app = Flask(__name__)
app.config['SECRET_KEY'] = os.environ.get('FLASK_SECRET_KEY', 'a_very_secret_key_change_this') # Use env var ideally

# --- Database Configuration (Example) ---
app.config['SQLALCHEMY_DATABASE_URI'] = os.environ.get('DATABASE_URL', 'sqlite:///users.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db.init_app(app)

# --- Flask-Session Configuration ---
# Choose ONE session type. 'filesystem' is easiest to start.
app.config["SESSION_TYPE"] = "filesystem"  # Stores sessions in a 'flask_session' folder on the server
app.config["SESSION_PERMANENT"] = False     # Make sessions non-permanent (expire on browser close) or True with SESSION_LIFETIME
app.config["SESSION_USE_SIGNER"] = True     # Sign the session ID cookie for security
# app.config["SESSION_KEY_PREFIX"] = "myapp:" # Optional: prefix for session keys if using Redis/Memcached
# app.config["SESSION_FILE_DIR"] = '/path/to/my/sessions' # Optional: customize session file directory

# Initialize the Session extension AFTER configuring it
server_session = Session(app) # Use a different variable name like server_session is fine
# OR just Session(app) if you don't need the variable itself later

# --- Register Blueprints ---
app.register_blueprint(auth_bp)
app.register_blueprint(scraping_bp)
app.register_blueprint(api_bp)

# --- Create Database Tables (if using Flask-Migrate, this might be handled differently) ---
with app.app_context():
    # Check if run directly or via flask command
    if os.environ.get("WERKZEUG_RUN_MAIN") == "true" or not app.debug:
         print("Creating database tables if they don't exist...")
         db.create_all()
         print("Database tables checked/created.")


if __name__ == '__main__':
    # Make sure host='0.0.0.0' if running in Docker or need external access
    app.run(debug=True, host='127.0.0.1', port=5000)