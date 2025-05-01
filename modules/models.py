# modules/models.py
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash

db = SQLAlchemy()

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False) # Increased length for stronger hashes potentially
    role = db.Column(db.String(10), nullable=False, default='user') # Added role field ('user' or 'admin')

    def set_password(self, password):
        # Generate a strong hash with a good salt length
        self.password_hash = generate_password_hash(password, method='pbkdf2:sha256', salt_length=16)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    # Helper method to represent user object as dictionary (excluding password)
    def to_dict(self):
        return {
            'id': self.id,
            'username': self.username,
            'role': self.role
        }

    def __repr__(self):
        return f'<User {self.username} (Role: {self.role})>'

# Helper function to load user from ID (used for session management potentially)
def load_user(user_id):
    return User.query.get(int(user_id))