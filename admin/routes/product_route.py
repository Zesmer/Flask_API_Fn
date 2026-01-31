import os
import uuid
from flask import Flask, request, jsonify
from flask_jwt_extended import jwt_required
from werkzeug.utils import secure_filename

from app import app, db
from helper.helper import to_dict, allowed_file, MAX_SIZE, admin_or_staff_required
from models.category_model import Category
from models.product_model import Product

# ----------------------
# Config for image upload
# ----------------------
UPLOAD_FOLDER = os.path.join(os.getcwd(), 'static', 'assets', 'images', 'products')
os.makedirs(UPLOAD_FOLDER, exist_ok=True)


@app.get('/api/admin/product')
@jwt_required()
@admin_or_staff_required
def admin_get_products():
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


@app.get('/api/admin/product/<int:id>')
@jwt_required()
@admin_or_staff_required
def admin_get_product(id):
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


@app.get('/api/admin/product/category/<int:category_id>')
@jwt_required()
@admin_or_staff_required
def admin_get_products_by_category(category_id):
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


@app.post('/api/admin/product')
@jwt_required()
@admin_or_staff_required
def admin_create_product():
    image_relative_path = None
    try:
        data = request.form or request.get_json(silent=True) or {}
        image_file = request.files.get('image_path')

        # -----------------------------
        # Check required fields
        # -----------------------------
        required_fields = ['category_id', 'product_name', 'description', 'cost', 'price', 'stock']
        for field in required_fields:
            if not data.get(field):
                return jsonify({
                    "message": f"{field} is required",
                    "status": 400
                }), 400

        # -----------------------------
        # Check if category exists
        # -----------------------------
        category = Category.query.get(data.get('category_id'))
        if not category:
            return jsonify({
                "message": "Category not found",
                "status": 404
            }), 404

        # -----------------------------
        # Check if product name already exists
        # -----------------------------
        existing_product = Product.query.filter_by(product_name=data['product_name']).first()
        if existing_product:
            return jsonify({
                "message": "Product name already exists",
                "status": 409
            }), 409

        # -----------------------------
        # Handle image upload
        # -----------------------------
        if image_file:
            if not allowed_file(image_file.filename):
                return jsonify({"message": "Invalid image format", "status": 400}), 400

            image_file.seek(0, os.SEEK_END)
            if image_file.tell() > MAX_SIZE:
                return jsonify({"message": "Image size exceeds 2MB limit", "status": 400}), 400
            image_file.seek(0)

            # Save image to products folder
            PRODUCT_UPLOAD_FOLDER = os.path.join(os.getcwd(), 'static', 'assets', 'images', 'products')
            os.makedirs(PRODUCT_UPLOAD_FOLDER, exist_ok=True)

            ext = image_file.filename.rsplit('.', 1)[1].lower()
            unique_filename = f"{uuid.uuid4().hex}.{ext}"
            full_path = os.path.join(PRODUCT_UPLOAD_FOLDER, secure_filename(unique_filename))
            image_file.save(full_path)

            image_relative_path = f"/static/assets/images/products/{unique_filename}"

        # -----------------------------
        # Convert numeric fields
        # -----------------------------
        cost = float(data['cost'])
        price = float(data['price'])
        stock = int(data['stock'])

        # -----------------------------
        # Create new product
        # -----------------------------
        new_product = Product(
            category_id=category.id,
            product_name=data['product_name'],
            description=data['description'],
            cost=cost,
            price=price,
            stock=stock,
            image_path=image_relative_path
        )

        db.session.add(new_product)
        db.session.commit()

        return jsonify({
            "message": "Product created successfully",
            "data": to_dict(new_product),
            "status": 201
        }), 201

    except Exception as e:
        db.session.rollback()
        # Delete uploaded image if commit fails
        if image_relative_path:
            full_path = os.path.join(os.getcwd(), image_relative_path.lstrip("/").replace('/', os.sep))
            if os.path.exists(full_path):
                os.remove(full_path)
        return jsonify({
            "message": "Error creating product",
            "error": str(e),
            "status": 500,
        }), 500


@app.get('/api/admin/product/search')
@jwt_required()
@admin_or_staff_required
def admin_search_products():
    try:
        # Get search query from URL params
        query = request.args.get('product_name', '').strip()
        if not query:
            return jsonify({
                "message": "Search query is required",
                "status": 400
            }), 400

        # Filter products by name (case-insensitive)
        products = Product.query.filter(Product.product_name.ilike(f"%{query}%")) \
            .order_by(Product.id.desc()) \
            .all()

        return jsonify({
            "message": "Products retrieved successfully" if products else "No products found matching the query",
            "data": to_dict(products),
            "status": 200
        }), 200

    except Exception as e:
        return jsonify({
            "message": "Error searching products",
            "error": str(e),
            "status": 500,
        }), 500


@app.put('/api/admin/product/<int:product_id>')
@jwt_required()
@admin_or_staff_required
def admin_update_product(product_id):
    image_relative_path = None
    old_image_path = None
    try:
        # Fetch product
        product = Product.query.get(product_id)
        if not product:
            return jsonify({"message": "Product not found", "status": 404}), 404

        # Get data and file
        data = request.form or request.get_json(silent=True) or {}
        image_file = request.files.get('image_path')

        # ---------------------
        # Update category
        # ---------------------
        if data.get('category_id'):
            category = Category.query.get(data.get('category_id'))
            if not category:
                return jsonify({"message": "Category not found", "status": 404}), 404
            product.category_id = data.get('category_id')

        # ---------------------
        # Update product name
        # ---------------------
        if data.get('product_name'):
            existing = Product.query.filter(Product.product_name == data['product_name'],
                                            Product.id != product_id).first()
            if existing:
                return jsonify({"message": "Product name already exists", "status": 409}), 409
            product.product_name = data['product_name']

        # ---------------------
        # Update numeric fields
        # ---------------------
        for field in ['cost', 'price', 'stock']:
            if field in data:
                if field in ['cost', 'price']:
                    setattr(product, field, float(data[field]))
                else:  # stock
                    setattr(product, field, int(data[field]))

        # ---------------------
        # Update description
        # ---------------------
        if 'description' in data:
            product.description = data['description']

        # ---------------------
        # Handle image upload
        # ---------------------
        if image_file:
            if not allowed_file(image_file.filename):
                return jsonify({"message": "Invalid image format", "status": 400}), 400

            image_file.seek(0, os.SEEK_END)
            if image_file.tell() > MAX_SIZE:
                return jsonify({"message": "Image size exceeds 2MB limit", "status": 400}), 400
            image_file.seek(0)

            # Save image to products folder
            PRODUCT_UPLOAD_FOLDER = os.path.join(os.getcwd(), 'static', 'assets', 'images', 'products')
            os.makedirs(PRODUCT_UPLOAD_FOLDER, exist_ok=True)

            ext = image_file.filename.rsplit('.', 1)[1].lower()
            unique_filename = f"{uuid.uuid4().hex}.{ext}"
            full_path = os.path.join(PRODUCT_UPLOAD_FOLDER, secure_filename(unique_filename))
            image_file.save(full_path)

            # Set new relative path
            image_relative_path = f"/static/assets/images/products/{unique_filename}"

            # Save old image path to delete later
            old_image_path = product.image_path
            product.image_path = image_relative_path

        # Commit DB changes
        db.session.commit()

        # Delete old image after successful commit
        if old_image_path and image_relative_path:
            old_full_path = os.path.join(os.getcwd(), old_image_path.lstrip("/").replace('/', os.sep))
            if os.path.exists(old_full_path):
                os.remove(old_full_path)

        return jsonify({"message": "Product updated successfully", "data": to_dict(product), "status": 200}), 200

    except Exception as e:
        db.session.rollback()
        # Delete newly uploaded image if commit fails
        if image_relative_path:
            full_path = os.path.join(os.getcwd(), image_relative_path.lstrip("/").replace('/', os.sep))
            if os.path.exists(full_path):
                os.remove(full_path)
        return jsonify({"message": "Error updating product", "error": str(e), "status": 500}), 500


@app.delete('/api/admin/product/<int:id>')
@jwt_required()
@admin_or_staff_required
def admin_delete_product(id):
    try:
        product = Product.query.get(id)
        if not product:
            return jsonify({
                "message": "Product not found",
                "status": 404
            }), 404

        # Prevent deletion if product has orders
        if product.order_items and len(product.order_items) > 0:
            return jsonify({
                "message": "Cannot delete product because it has orders.",
                "status": 400
            }), 400

        # Store image path to delete after DB operation
        image_path = product.image_path

        # Delete product
        db.session.delete(product)
        db.session.commit()

        # Delete image file
        if image_path:
            full_image_path = os.path.join(os.getcwd(), image_path.lstrip("/").replace('/', os.sep))
            if os.path.exists(full_image_path):
                os.remove(full_image_path)

        return jsonify({
            "message": "Product deleted successfully",
            "status": 200
        }), 200

    except Exception as e:
        db.session.rollback()
        return jsonify({
            "message": "Error deleting product",
            "error": str(e),
            "status": 500,
        }), 500
