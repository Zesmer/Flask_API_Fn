from flask_jwt_extended import jwt_required

from app import app,db
from flask import request, jsonify
from models import Product, Order, OrderItem, User
from models.cart_model import Cart
from models.cart_item_model import CartItem

def cart_to_dict(cart):
    return {
        "id": cart.id,
        "user_id": cart.user_id,
        "items": [
            {
                "product_id": item.product_id,
                "product_name": item.product.product_name if item.product else None,
                "price": item.product.price if item.product else None,
                "quantity": item.quantity,
                "image_path": item.product.image_path if item.product else None
            } for item in cart.items
        ]
    }

@app.get('/api/front/cart/user/<int:user_id>')
@jwt_required()
def get_cart_by_user(user_id):
    try:
        cart = Cart.query.filter_by(user_id=user_id).first()
        if not cart:
            return jsonify({
                "message": "Cart is empty",
                "status": 200,
                "data": {"items": []}
            }), 200

        return jsonify({
            "message": "Cart fetched successfully",
            "status": 200,
            "data": cart_to_dict(cart)
        }), 200
    except Exception as e:
        return jsonify({"message": "Something went wrong", "status": 500, "error": str(e)}), 500

@app.get('/api/front/get-tracking/<int:user_id>')
@jwt_required()
def get_orders_by_user(user_id):
    try:
        orders = Order.query.filter_by(user_id=user_id)\
            .order_by(Order.created_at.desc())\
            .all()

        if not orders:
            return jsonify({
                "message": "No orders found",
                "status": 200,
                "data": []
            }), 200

        result = []

        for order in orders:
            items = []
            for item in order.items:
                product = Product.query.get(item.product_id)
                items.append({
                    "product_id": item.product_id,
                    "product_name": product.product_name if product else None,
                    "image_path": product.image_path if product else None,
                    "price": item.price,
                    "quantity": item.quantity,
                    "subtotal": item.price * item.quantity
                })

            result.append({
                "order_id": order.id,
                "status": order.status,
                "total_price": order.total_price,
                "created_at": order.created_at,
                "items": len(items)
            })

        return jsonify({
            "message": "User orders fetched successfully",
            "status": 200,
            "data": result
        }), 200

    except Exception as e:
        return jsonify({
            "message": "Something went wrong",
            "status": 500,
            "error": str(e)
        }), 500

@app.post('/api/front/cart/add')
@jwt_required()
def add_to_cart():
    try:
        data = request.get_json(silent=True) or request.form.to_dict() or {}
        user_id = data.get('user_id')
        product_id = data.get('product_id')
        quantity = data.get('quantity', 1)

        if not user_id :
            return jsonify({"message": "User is required", "status": 400}), 400

        if not product_id:
            return jsonify({"message": "Product is required", "status": 400}), 400

        if quantity <= 0:
            return jsonify({"message": "Quantity must be greater than zero", "status": 400}), 400

        # Check user exists
        user = User.query.get(data['user_id'])
        if not user:
            return jsonify({"message": "User not found", "status": 404}), 404

        # Check product exists
        product = Product.query.get(product_id)
        if not product:
            return jsonify({"message": "Product not found", "status": 404}), 404

        # Get or create cart
        cart = Cart.query.filter_by(user_id=user_id).first()
        if not cart:
            cart = Cart(user_id=user_id)
            db.session.add(cart)
            db.session.flush()

        # Check if item already in cart
        cart_item = CartItem.query.filter_by(cart_id=cart.id, product_id=product_id).first()
        if cart_item:
            cart_item.quantity += quantity
        else:
            cart_item = CartItem(cart_id=cart.id, product_id=product_id, quantity=quantity)
            db.session.add(cart_item)

        db.session.commit()

        return jsonify({
            "message": "Item added to cart successfully",
            "status": 201,
            "data": cart_to_dict(cart)
        }), 201

    except Exception as e:
        db.session.rollback()
        return jsonify({"message": "Error adding to cart", "status": 500, "error": str(e)}), 500

@app.put('/api/front/cart/update')
@jwt_required()
def update_cart_item():
    try:
        data = request.get_json() or request.form or {}
        user_id = data.get('user_id')
        product_id = data.get('product_id')
        change = data.get('change')

        if not user_id :
            return jsonify({"message": "User is required", "status": 400}), 400

        if not product_id:
            return jsonify({"message": "Product is required", "status": 400}), 400
        if not change:
            return jsonify({"message": "Change is required", "status": 400}), 400

        if change not in [1, -1, '1', '-1']:
            return jsonify({"message": "Change must be 1 or -1", "status": 400}), 400

        cart = Cart.query.filter_by(user_id=user_id).first()
        if not cart:
            return jsonify({"message": "Cart not found", "status": 404}), 404

        cart_item = CartItem.query.filter_by(cart_id=cart.id, product_id=product_id).first()
        if not cart_item:
            return jsonify({"message": "Product not in cart", "status": 404}), 404

        # Update quantity
        cart_item.quantity += int(change)
        if cart_item.quantity <= 0:
            db.session.delete(cart_item)

        db.session.commit()

        return jsonify({
            "message": "Cart item updated successfully",
            "status": 200
        }), 200

    except Exception as e:
        db.session.rollback()
        return jsonify({"message": "Error updating cart", "status": 500, "error": str(e)}), 500

@app.delete('/api/front/cart/remove')
@jwt_required()
def remove_cart_item():
    try:
        data = request.get_json(silent=True) or request.form.to_dict() or {}

        user_id = data.get('user_id')
        product_id = data.get('product_id')

        if not user_id :
            return jsonify({"message": "User is required", "status": 400}), 400

        if not product_id:
            return jsonify({"message": "Product is required", "status": 400}), 400

        cart = Cart.query.filter_by(user_id=user_id).first()
        if not cart:
            return jsonify({"message": "Cart not found", "status": 404}), 404

        cart_item = CartItem.query.filter_by(cart_id=cart.id, product_id=product_id).first()
        if not cart_item:
            return jsonify({"message": "Product not in cart", "status": 404}), 404

        db.session.delete(cart_item)
        db.session.commit()

        return jsonify({
            "message": "Item removed from cart successfully",
            "status": 200
        }), 200

    except Exception as e:
        db.session.rollback()
        return jsonify({"message": "Error removing item", "status": 500, "error": str(e)}), 500

@app.delete('/api/front/cart/clear/<int:user_id>')
@jwt_required()
def clear_cart(user_id):
    try:
        cart = Cart.query.filter_by(user_id=user_id).first()
        if not cart:
            return jsonify({"message": "Cart not found for this user", "status": 404}), 404

        # Delete all items
        CartItem.query.filter_by(cart_id=cart.id).delete()
        Cart.query.filter_by(id=cart.id).delete()
        db.session.commit()

        return jsonify({
            "message": "Cart cleared successfully",
            "status": 200
        }), 200

    except Exception as e:
        db.session.rollback()
        return jsonify({"message": "Error clearing cart", "status": 500, "error": str(e)}), 500

@app.post('/api/front/cart/checkout')
@jwt_required()
def checkout_cart():
    try:
        data = request.get_json(silent=True) or request.form.to_dict() or {}

        user_id = data.get('user_id')

        if not user_id:
            return jsonify({
                "message": "User is required",
                "status": 400
            }), 400

        cart = Cart.query.filter_by(user_id=user_id).first()
        if not cart or not cart.items:
            return jsonify({
                "message": "Cart is empty",
                "status": 400
            }), 400

        total_price = 0
        order_items = []

        # 1️⃣ Validate products & calculate total
        for item in cart.items:
            product = item.product
            if not product:
                return jsonify({
                    "message": "Product not found in cart",
                    "status": 404
                }), 404

            if product.stock < item.quantity:
                return jsonify({
                    "message": f"Not enough stock for {product.product_name}",
                    "status": 400
                }), 400

            total_price += product.price * item.quantity

            order_items.append({
                "product": product,
                "quantity": item.quantity,
                "price": product.price
            })

        # 2️⃣ Create order
        order = Order(
            user_id=user_id,
            total_price=total_price,
            status='pending'
        )
        db.session.add(order)
        db.session.flush()  # get order.id before commit

        # 3️⃣ Create order items & reduce stock
        for item in order_items:
            db.session.add(OrderItem(
                order_id=order.id,
                product_id=item["product"].id,
                quantity=item["quantity"],
                price=item["price"]
            ))
            item["product"].stock -= item["quantity"]

        # 4️⃣ Clear cart
        CartItem.query.filter_by(cart_id=cart.id).delete()
        Cart.query.filter_by(id=cart.id).delete()

        db.session.commit()

        return jsonify({
            "message": "Checkout successful",
            "status": 201,
            "data": {
                "order_id": order.id,
                "total_items": len(order_items),
                "total_price": total_price
            }
        }), 201

    except Exception as e:
        db.session.rollback()
        return jsonify({
            "message": "Checkout failed",
            "status": 500,
            "error": str(e)
        }), 500










