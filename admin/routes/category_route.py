import os
import uuid
from flask import jsonify, request
from flask_jwt_extended import jwt_required
from werkzeug.utils import secure_filename

from app import app, db
from helper.helper import allowed_file, MAX_SIZE, to_dict, admin_or_staff_required
from models.category_model import Category

UPLOAD_FOLDER = os.path.join(os.getcwd(), 'static', 'assets', 'images', 'categories')
os.makedirs(UPLOAD_FOLDER, exist_ok=True)


@app.get('/api/admin/category')
@jwt_required()
@admin_or_staff_required
def admin_get_categories():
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


@app.get('/api/admin/category/<int:category_id>')
@jwt_required()
@admin_or_staff_required
def admin_get_category(category_id):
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


@app.post('/api/admin/category')
@jwt_required()
@admin_or_staff_required
def admin_create_category():
    image_relative_path = None
    try:
        data = request.form or request.get_json(silent=True) or {}
        image_file = request.files.get('image_path')

        if not data:
            return jsonify({"message": "No data provided.", "status": 400}), 400
        if not data.get('category_name'):
            return jsonify({"message": "Category name is required.", "status": 400}), 400

        # Check existing category
        existing_category = Category.query.filter_by(category_name=data['category_name']).first()
        if existing_category:
            return jsonify({"message": "Category name already exists.", "status": 400}), 400

        category_name = data['category_name']
        description = data.get('description')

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
            image_relative_path = f"/static/assets/images/categories/{secure_filename(filename)}"

        # Create category with correct image path
        new_category = Category(
            category_name=category_name,
            description=description,
            image_path=image_relative_path
        )

        db.session.add(new_category)
        db.session.commit()

        return jsonify({
            "message": "Category created successfully.",
            "status": 201,
            "data": to_dict(new_category)
        }), 201

    except Exception as e:
        db.session.rollback()
        # Delete uploaded image if commit fails
        if image_relative_path:
            full_path = os.path.join(os.getcwd(), image_relative_path.lstrip("/").replace('/', os.sep))
            if os.path.exists(full_path):
                os.remove(full_path)
        return jsonify({"message": "Something went wrong.", "status": 500, "error": str(e)}), 500


@app.put('/api/admin/category/<int:category_id>')
@jwt_required()
@admin_or_staff_required
def admin_update_category(category_id):
    image_relative_path = None
    old_image_path = None
    try:
        category = Category.query.get(category_id)
        if not category:
            return jsonify({"message": "Category not found.", "status": 404}), 404
        data = request.form or request.get_json(silent=True) or {}
        image_file = request.files.get('image_path')

        if 'category_name' in data:
            # Check existing category name
            existing_category = Category.query.filter_by(category_name=data['category_name']).first()
            if existing_category and existing_category.id != category_id:
                return jsonify({"message": "Category name already exists.", "status": 400}), 400
            category.category_name = data['category_name']
        if 'description' in data:
            category.description = data['description']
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
            image_relative_path = f"/static/assets/images/categories/{secure_filename(filename)}"

            # Keep old image path to delete later
            old_image_path = category.image_path
            category.image_path = image_relative_path
        db.session.commit()
        # Delete old image after successful commit
        if old_image_path:
            old_full_path = os.path.join(os.getcwd(), old_image_path.lstrip("/").replace('/', os.sep))
            if os.path.exists(old_full_path):
                os.remove(old_full_path)
        return jsonify({
            "message": "Category updated successfully.",
            "status": 200,
            "data": to_dict(category)
        }), 200
    except Exception as e:
        db.session.rollback()
        # Delete uploaded image if commit fails
        if image_relative_path:
            full_path = os.path.join(os.getcwd(), image_relative_path.lstrip("/").replace('/', os.sep))
            if os.path.exists(full_path):
                os.remove(full_path)
        return jsonify({"message": "Something went wrong.", "status": 500, "error": str(e)}), 500


@app.delete('/api/admin/category/<int:category_id>')
@jwt_required()
@admin_or_staff_required
def admin_delete_category(category_id):
    try:
        category = Category.query.get(category_id)
        if not category:
            return jsonify({"message": "Category not found.", "status": 404}), 404

        # Prevent deletion if category has products
        if category.products and len(category.products) > 0:
            return jsonify({
                "message": "Cannot delete category because it has products.",
                "status": 400
            }), 400

        # Keep image path to delete after commit
        image_path = category.image_path

        # Delete category
        db.session.delete(category)
        db.session.commit()

        # Delete image file after successful commit
        if image_path:
            full_path = os.path.join(os.getcwd(), image_path.lstrip("/").replace('/', os.sep))
            if os.path.exists(full_path):
                os.remove(full_path)

        return jsonify({"message": "Category deleted successfully.", "status": 200}), 200

    except Exception as e:
        db.session.rollback()
        return jsonify({"message": "Something went wrong.", "status": 500, "error": str(e)}), 500
