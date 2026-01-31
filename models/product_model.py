# models/product.py
from datetime import datetime

from app import db


class Product(db.Model):
    __tablename__ = 'products'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True, index=True)
    category_id = db.Column(db.Integer, db.ForeignKey('categories.id'), nullable=False, index=True)
    product_name = db.Column(db.String(150), nullable=False, index=True)
    description = db.Column(db.Text)
    cost = db.Column(db.Integer, nullable=False)
    price = db.Column(db.Float, nullable=False, index=True)
    stock = db.Column(db.Integer, default=0)
    image_path = db.Column(db.String(255), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.now(), index=True)
    updated_at = db.Column(db.DateTime, default=datetime.now(), onupdate=datetime.now())

    cart_items = db.relationship(
        'CartItem',
        back_populates='product',
        cascade='all, delete-orphan'
    )

    order_items = db.relationship(
        'OrderItem',
        back_populates='product',
        cascade='all, delete-orphan'
    )
