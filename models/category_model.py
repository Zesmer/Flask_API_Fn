# models/category.py
from datetime import datetime

from app import db


class Category(db.Model):
    __tablename__ = 'categories'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    category_name = db.Column(db.String(100), nullable=False, index=True)
    description = db.Column(db.Text)
    image_path = db.Column(db.String(255), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.now(), index=True)
    updated_at = db.Column(db.DateTime, default=datetime.now(), onupdate=datetime.now())

    products = db.relationship('Product', backref='category', lazy=True, )

    __table_args__ = (
        db.Index('idx_category_name_created', 'category_name', 'created_at'),
    )
