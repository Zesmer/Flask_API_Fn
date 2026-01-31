from flask import jsonify

from app import app
from helper.helper import to_dict
from models import Product, Category


@app.get('/api/front/product')
def front_get_products():
    try:
        products = Product.query.order_by(Product.id.desc()).all()
        if not products:
            return jsonify({
                "message": "Products is empty",
                "data": [],
                "status": 200
            }), 200
        return jsonify({
            "message": "Products retrieved successfully",
            "data": to_dict(products),
            "status": 200
        }), 200
    except Exception as e:
        return jsonify({
            "message": "Error retrieving products",
            "error": str(e),
            "status": 500,
        }), 500


@app.get('/api/front/product/<int:id>')
def front_get_product(id):
    try:
        product = Product.query.get(id)
        if not product:
            return jsonify({
                "message": "Product not found",
                "status": 404
            }), 404
        return jsonify({
            "message": "Product retrieved successfully",
            "data": to_dict(product),
            "status": 200
        }), 200
    except Exception as e:
        return jsonify({
            "message": "Error retrieving product",
            "error": str(e),
            "status": 500,
        }), 500


@app.get('/api/front/product/category/<int:category_id>')
def front_get_products_by_category(category_id):
    try:
        category = Category.query.get(category_id)
        if not category:
            return jsonify({
                "message": "Category not found",
                "status": 404
            }), 404
        products = Product.query.filter_by(category_id=category_id).order_by(Product.id.desc()).all()
        if not products:
            return jsonify({
                "message": "No products found for this category",
                "data": [],
                "status": 200
            }), 200
        return jsonify({
            "message": "Products retrieved successfully",
            "data": to_dict(products),
            "status": 200
        }), 200
    except Exception as e:
        return jsonify({
            "message": "Error retrieving products",
            "error": str(e),
            "status": 500,
        }), 500
