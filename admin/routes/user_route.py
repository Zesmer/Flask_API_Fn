import os
import uuid
from flask import request, jsonify
from flask_jwt_extended import jwt_required
from werkzeug.security import generate_password_hash
from werkzeug.utils import secure_filename

from app import app, db
from helper.helper import admin_required
from helper.helper import allowed_file, ALLOWED_EXTENSIONS, MAX_SIZE, to_dict
from models.user_model import User

# ----------------------
# Config for image upload
# ----------------------
UPLOAD_FOLDER = os.path.join(os.getcwd(), 'static', 'assets', 'images', 'users')
os.makedirs(UPLOAD_FOLDER, exist_ok=True)


@app.get('/api/admin/user')
@jwt_required()
@admin_required
def admin_get_users():
    try:
        users = User.query.order_by(User.id.desc()).all()
        if not users:
            return jsonify({"message": "Users is empty.", "data": [], "status": 404}), 404
        return jsonify({
            "message": "Users fetched successfully.",
            "status": 200,
            "data": to_dict(users)
        }), 200
    except Exception as e:
        return jsonify({"message": "Something went wrong.", "status": 500, "error": str(e)}), 500


@app.get('/api/admin/user/<int:user_id>')
@jwt_required()
@admin_required
def admin_get_user(user_id):
    try:
        user = User.query.get(user_id)
        if not user:
            return jsonify({"message": "User not found.", "status": 404}), 404
        return jsonify({
            "message": "User fetched successfully.",
            "status": 200,
            "data": to_dict(user)
        }), 200
    except Exception as e:
        return jsonify({"message": "Something went wrong.", "status": 500, "error": str(e)}), 500


@app.post('/api/admin/user')
@jwt_required()
@admin_required
def admin_create_user():
    image_relative_path = None
    try:
        data = request.form or request.get_json(silent=True) or {}
        image_file = request.files.get('image_path')

        # Required fields
        for field in ['user_name', 'email', 'password']:
            if not data.get(field):
                return jsonify({"message": f"{field} is required"}), 400

        # Email unique
        if User.query.filter_by(email=data['email']).first():
            return jsonify({"message": "Email already exists"}), 409

        # Image upload
        if image_file:
            if not allowed_file(image_file.filename):
                return jsonify({"message": "Invalid image format"}), 400

            image_file.seek(0, os.SEEK_END)
            if image_file.tell() > MAX_SIZE:
                return jsonify({"message": "Image exceeds 2MB"}), 400
            image_file.seek(0)

            ext = image_file.filename.rsplit('.', 1)[1].lower()
            filename = f"{uuid.uuid4().hex}.{ext}"
            full_path = os.path.join(UPLOAD_FOLDER, secure_filename(filename))
            image_file.save(full_path)
            image_relative_path = f"/static/assets/images/users/{secure_filename(filename)}"

        # Validate role
        role = data.get('role', 'customer')
        if role not in {'admin', 'staff', 'customer'}:
            return jsonify({"message": "Invalid role"}), 400

        # Create user
        user = User(
            user_name=data['user_name'],
            email=data['email'],
            password=generate_password_hash(data['password']),
            image_path=image_relative_path,
            role=role
        )
        db.session.add(user)
        db.session.commit()

        return jsonify({"message": "User created", "data": to_dict(user)}), 201

    except Exception as e:
        db.session.rollback()
        # Delete uploaded image if commit fails
        if image_relative_path:
            full_path = os.path.join(os.getcwd(), image_relative_path.lstrip("/").replace('/', os.sep))
            if os.path.exists(full_path):
                os.remove(full_path)
        return jsonify({"message": "Server error", "error": str(e)}), 500


@app.put('/api/admin/user/<int:user_id>')
@jwt_required()
@admin_required
def admin_update_user(user_id):
    image_relative_path = None
    old_image_path = None
    try:
        user = User.query.get(user_id)
        if not user:
            return jsonify({"message": "User not found"}), 404

        data = request.form or request.get_json(silent=True) or {}
        image_file = request.files.get('image_path')

        # Update basic fields
        if 'user_name' in data:
            user.user_name = data['user_name']
        if 'email' in data:
            if User.query.filter(User.email == data['email'], User.id != user_id).first():
                return jsonify({"message": "Email already exists"}), 409
            user.email = data['email']
        if 'role' in data:
            if data['role'] not in {'admin', 'staff', 'customer'}:
                return jsonify({"message": "Invalid role"}), 400
            user.role = data['role']

        # Image upload
        if image_file:
            if not allowed_file(image_file.filename):
                return jsonify({"message": "Invalid image format"}), 400
            image_file.seek(0, os.SEEK_END)
            if image_file.tell() > MAX_SIZE:
                return jsonify({"message": "Image exceeds 2MB"}), 400
            image_file.seek(0)

            ext = image_file.filename.rsplit('.', 1)[1].lower()
            filename = f"{uuid.uuid4().hex}.{ext}"
            full_path = os.path.join(UPLOAD_FOLDER, secure_filename(filename))
            image_file.save(full_path)

            # Keep old image path to delete later
            old_image_path = user.image_path

            image_relative_path = f"/static/assets/images/users/{secure_filename(filename)}"
            user.image_path = image_relative_path

        db.session.commit()

        # Delete old image after successful commit
        if old_image_path:
            old_full_path = os.path.join(os.getcwd(), old_image_path.lstrip("/").replace('/', os.sep))
            if os.path.exists(old_full_path):
                os.remove(old_full_path)

        return jsonify({"message": "User updated", "data": to_dict(user)}), 200

    except Exception as e:
        db.session.rollback()
        # Delete new uploaded image if commit fails
        if image_relative_path:
            full_path = os.path.join(os.getcwd(), image_relative_path.lstrip("/").replace('/', os.sep))
            if os.path.exists(full_path):
                os.remove(full_path)
        return jsonify({"message": "Server error", "error": str(e)}), 500


@app.delete('/api/admin/user/<int:user_id>')
@jwt_required()
@admin_required
def admin_delete_user(user_id):
    try:
        user = User.query.get(user_id)
        if not user:
            return jsonify({"message": "User not found", "status": 404}), 404

        # Prevent deletion if user has orders
        if user.orders and len(user.orders) > 0:
            return jsonify({
                "message": "Cannot delete user because they have orders.",
                "status": 400
            }), 400

        # Prevent deletion if user has carts
        if user.carts and len(user.carts) > 0:
            return jsonify({
                "message": "Cannot delete user because they have active carts.",
                "status": 400
            }), 400

        # Keep image path to delete after commit
        image_path = user.image_path

        # Delete user
        db.session.delete(user)
        db.session.commit()

        # Delete user image from disk
        if image_path:
            full_path = os.path.join(os.getcwd(), image_path.lstrip("/").replace('/', os.sep))
            if os.path.exists(full_path):
                os.remove(full_path)

        return jsonify({"message": "User deleted successfully", "status": 200}), 200

    except Exception as e:
        db.session.rollback()
        return jsonify({"message": "Server error", "status": 500, "error": str(e)}), 500
