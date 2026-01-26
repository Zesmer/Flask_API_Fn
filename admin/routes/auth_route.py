from flask_jwt_extended import create_access_token, jwt_required, get_jwt
from werkzeug.security import check_password_hash
from front.routes import blacklist
from helper.helper import to_dict
from app import app, jwt
from flask import request, jsonify
from models import User

blacklist = set()
@jwt.token_in_blocklist_loader
def check_if_token_in_blacklist(jwt_header, jwt_payload):
    return jwt_payload["jti"] in blacklist

@app.post('/api/admin/auth/login')
def admin_login():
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
        user_found = User.query.filter_by(email=email).first()
        if not user_found or not check_password_hash(user_found.password, password):
            return jsonify({"message": "Invalid email or password."}), 401

        # Additional claims for JWT
        additional_claims = {
            "user_id": str(user_found.id),
            "user_name": user_found.user_name,
            "email": user_found.email,
            "role": user_found.role,
            "image_path": user_found.image_path
        }

        access_token = create_access_token(identity=str(user_found.id), additional_claims=additional_claims)

        return jsonify({
            "message": "Login successful",
            "access_token": access_token,
            "data": to_dict(user_found),
            "status": 200
        }), 200

    except Exception as e:
        return jsonify({
            "message": "Something went wrong",
            "status": 500,
            "error": str(e)
        }), 500

@app.post('/api/admin/auth/logout')
@jwt_required()
def admin_logout():
    try:
        jti = get_jwt()["jti"]

        if jti in blacklist:
            # behave like page not found
            return jsonify({
                "message": "page not found",
                "status": 404
            }), 404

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
