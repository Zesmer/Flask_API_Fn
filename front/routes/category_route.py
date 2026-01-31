from flask import jsonify

from app import app, db
from helper.helper import to_dict
from models import Category


@app.get('/api/front/category')
def front_get_categories():
    try:
        categories = Category.query.order_by(Category.id.desc()).all()
        if not categories:
            return jsonify({"message": "Categories is empty.", "data": [], "status": 404}), 404
        return jsonify({
            "message": "Categories fetched successfully.",
            "status": 200,
            "data": to_dict(categories)
        }), 200
    except Exception as e:
        return jsonify({"message": "Something went wrong.", "status": 500, "error": str(e)}), 500


@app.get('/api/front/category/<int:category_id>')
def front_get_category(category_id):
    try:
        category = Category.query.get(category_id)
        if not category:
            return jsonify({"message": "Category not found.", "status": 404}), 404
        return jsonify({
            "message": "Category fetched successfully.",
            "status": 200,
            "data": to_dict(category)
        }), 200
    except Exception as e:
        return jsonify({"message": "Something went wrong.", "status": 500, "error": str(e)}), 500
