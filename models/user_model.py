# models/user.py
from datetime import datetime

from app import db


class User(db.Model):
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_name = db.Column(db.String(100), nullable=False, index=True)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password = db.Column(db.String(255), nullable=False)
    role = db.Column(db.Enum('admin', 'staff', 'customer'), default='customer', index=True)
    image_path = db.Column(db.String(255), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.now(), index=True)
    updated_at = db.Column(db.DateTime, default=datetime.now(), onupdate=datetime.now())

    orders = db.relationship('Order', backref='user', lazy=True, )
    carts = db.relationship('Cart', backref='user', lazy=True, )
