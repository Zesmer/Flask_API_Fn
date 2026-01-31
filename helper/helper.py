from flask import jsonify
from flask_jwt_extended import jwt_required, get_jwt
from functools import wraps

ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp'}
MAX_SIZE = 2 * 1024 * 1024


def to_dict(data):
    if isinstance(data, list):
        return [to_dict(d) for d in data]
    if not data:
        return None
    return {
        c.name: getattr(data, c.name)
        for c in data.__table__.columns
        if c.name != 'password'
    }


def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


def admin_or_staff_required(fn):
    @wraps(fn)
    @jwt_required()
    def wrapper(*args, **kwargs):
        claims = get_jwt()
        role = claims.get("role")

        if role not in ["admin", "staff"]:
            return jsonify({
                "message": "Page found.",
                "status": 403
            }), 403

        return fn(*args, **kwargs)

    return wrapper


def admin_required(fn):
    @wraps(fn)
    @jwt_required()
    def wrapper(*args, **kwargs):
        claims = get_jwt()
        role = claims.get("role")

        if role != "admin":
            # Hide endpoint existence
            return jsonify({
                "message": "page not found",
                "status": 404
            }), 404

        return fn(*args, **kwargs)

    return wrapper
