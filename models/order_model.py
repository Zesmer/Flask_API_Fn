# models/order.py
from app import db
from datetime import datetime

class Order(db.Model):
    __tablename__ = 'orders'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True, index=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    total_price = db.Column(db.Float, nullable=False, index=True)
    status = db.Column(
        db.Enum('pending','completed', 'cancelled'),
        default='pending', index=True
    )
    created_at = db.Column(db.DateTime, default=datetime.now(), index=True)

    items = db.relationship('OrderItem', backref='order', lazy=True)
