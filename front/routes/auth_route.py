import os
import uuid
from werkzeug.utils import secure_filename
from app import  app, db, jwt
from flask import request, jsonify
from models import User, PasswordReset
from werkzeug.security import generate_password_hash, check_password_hash
from flask_jwt_extended import create_access_token, jwt_required, get_jwt
from helper.helper import allowed_file, to_dict, MAX_SIZE, ALLOWED_EXTENSIONS

UPLOAD_FOLDER = os.path.join(os.getcwd(), 'static', 'assets', 'images', 'users')
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

blacklist = set()
@jwt.token_in_blocklist_loader
def check_if_token_in_blacklist(jwt_header, jwt_payload):
    return jwt_payload["jti"] in blacklist

@app.post('/api/front/auth/register')
def front_register():
    image_relative_path = None
    try:
        data = request.get_json(silent=True) or request.form or {}
        if not data:
            return jsonify({
                "message": "No input data provided.",
                "status": 400
            }), 400
        image_file = request.files.get('image_path')
        username = data.get('user_name')
        email = data.get('email')
        password = data.get('password')

        required_fields = {'user_name', 'email', 'password'}
        for field in required_fields:
            if not data.get(field):
                return jsonify({
                    "message": f"{field} is required.",
                    "status": 400
                }), 400

        existing_email = User.query.filter(User.email == email).first()
        if existing_email:
            return jsonify({
                "message": "Email already exists.",
                "status": 409
            }), 409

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

        hashed_password = generate_password_hash(password)
        user = User(user_name=username, email=email, password=hashed_password, image_path=image_relative_path)
        db.session.add(user)
        db.session.commit()

        return jsonify({
            "message": "User registered successfully.",
            "data": to_dict(user),
            "status": 201
        }), 201
    except Exception as e:
        return jsonify({
            "message": "Error registering user.",
            "error": str(e),
            "status": 500
        }), 500

@app.post('/api/front/auth/login')
def front_login():
    try:
        data = request.get_json() or request.form or {}
        if not data :
            return jsonify({"message": "No data provided."}), 400

        email = data.get('email')
        password = data.get('password')

        if not email:
            return jsonify({"message": "Email is required."}), 400
        if not password:
            return jsonify({"message": "Password is required."}), 400

        # Find user
        user = User.query.filter_by(email=email).first()
        if not user or not check_password_hash(user.password, password):
            return jsonify({"message": "Invalid email or password."}), 401

        # Additional claims for JWT
        additional_claims = {
            "user_id": str(user.id),
            "user_name": user.user_name,
            "email": user.email,
            "role": user.role,
        }

        access_token = create_access_token(identity=str(user.id), additional_claims=additional_claims)

        return jsonify({
            "message": "Login successful",
            "access_token": access_token,
            "data": to_dict(user),
            "status": 200
        }), 200

    except Exception as e:
        return jsonify({
            "message": "Something went wrong",
            "status": 500,
            "error": str(e)
        }), 500

@app.post('/api/front/auth/logout')
@jwt_required()
def logout():
    try:
        jti = get_jwt()["jti"]
        blacklist.add(jti)
        return jsonify({
            "message": "Access Token revoked successfully",
            "status": 200
        }), 200
    except Exception as e:
        return jsonify({
            "message": "Something went wrong",
            "status": 500,
            "error": str(e)
        }), 500

@app.post("/api/front/auth/request-reset-password")
def request_reset_password():
    try:
        data = request.get_json()
        email = data.get("email")
        if not email:
            return jsonify({"message": "Email is required."}), 400

        user = User.query.filter_by(email=email).first()
        if not user:
            return jsonify({"message": "User not found."}), 404

        # Generate unique token
        token = str(uuid.uuid4())

        # Create password reset record
        reset = PasswordReset(
            email=email,
            token=token
        )

        db.session.add(reset)
        db.session.commit()

        # For testing, we return the token in JSON
        # In production, send this token via email
        return jsonify({
            "message": "Password reset token generated successfully",
            "token": token,
            "status": 200
        }), 200

    except Exception as e:
        db.session.rollback()
        return jsonify({"message": "Something went wrong", "error": str(e), "status": 500}), 500

@app.post("/api/front/auth/reset-password")
def reset_password():
    try:
        data = request.get_json()
        token = data.get("token")
        new_password = data.get("new_password")

        if not token:
            return jsonify({"message": "Token is required."}),400
        if not new_password:
            return jsonify({"message": "New Password is required."}),400

        # Find the password reset record by token
        reset_record = PasswordReset.query.filter_by(token=token).first()
        if not reset_record:
            return jsonify({"message": "Invalid token."}), 400

        user = User.query.filter_by(email=reset_record.email).first()
        if not user:
            return jsonify({"message": "User not found."}), 404

        # Update the user password
        user.password = generate_password_hash(new_password)

        # Optionally, delete the used token
        db.session.delete(reset_record)

        db.session.commit()

        return jsonify({
            "message": "Password reset successfully",
            "status": 200
        }), 200

    except Exception as e:
        db.session.rollback()
        return jsonify({"message": "Something went wrong", "error": str(e), "status": 500}), 500