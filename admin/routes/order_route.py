from datetime import datetime, timedelta

from app import app, db
from flask import request, jsonify

from helper.helper import admin_or_staff_required
from models import Order
from flask_jwt_extended import jwt_required

def order_to_dict(order):
    return {
        "id": order.id,
        'user_name': order.user.user_name,
        "status": order.status,
        "total_price": order.total_price,
        "created_at": order.created_at.isoformat(),
        "total_items": sum(item.quantity for item in order.items)
    }

def order_detail_to_dict(order):
    return {
        "id": order.id,
        "user_id": order.user_id,
        'user_name': order.user.user_name,
        "status": order.status,
        "total_price": order.total_price,
        "created_at": order.created_at.isoformat(),
        "total_items": sum(item.quantity for item in order.items),
        "items": [
            {
                "id": item.id,
                "product_id": item.product_id,
                "product_name": item.product.product_name,
                "price": item.price,          # price at checkout time
                "quantity": item.quantity,
                "subtotal": item.price * item.quantity,
                "image_path": item.product.image_path if item.product else None
            }
            for item in order.items
        ]
    }
@app.get("/api/admin/order")
@jwt_required()
@admin_or_staff_required
def admin_get_all_orders():
    try:
        orders = Order.query.all()
        orders_data = [order_to_dict(order) for order in orders]
        return jsonify({
            "message": "Orders fetched successfully.",
            "status": 200,
            "data": orders_data
        }), 200
    except Exception as e:
        return jsonify({
            "message": "Something went wrong.",
            "status": 500,
            "error": str(e)
        }), 500

@app.get("/api/admin/order/<int:order_id>")
@jwt_required()
@admin_or_staff_required
def admin_get_order_detail_by_id(order_id):
    try:
        order = Order.query.get(order_id)
        if not order:
            return jsonify({
                "message": "Order not found.",
                "status": 404
            }), 404

        order_data = order_detail_to_dict(order)
        return jsonify({
            "message": "Order fetched successfully.",
            "status": 200,
            "data": order_data
        }), 200
    except Exception as e:
        return jsonify({
            "message": "Something went wrong.",
            "status": 500,
            "error": str(e)
        }), 500

@app.get("/api/admin/order/user/<int:user_id>")
@jwt_required()
@admin_or_staff_required
def admin_get_orders_by_user(user_id):
    try:
        orders = Order.query.filter_by(user_id=user_id).all()
        orders_data = [order_to_dict(order) for order in orders]

        if not orders_data:
            return jsonify({
                "message": "No orders found for this user.",
                "status": 404,
                "data": []
            }), 404

        return jsonify({
            "message": "Orders fetched successfully.",
            "status": 200,
            "data": orders_data
        }), 200
    except Exception as e:
        return jsonify({
            "message": "Something went wrong.",
            "status": 500,
            "error": str(e)
        }), 500

@app.get("/api/admin/order/<int:order_id>/user/<int:user_id>")
@jwt_required()
@admin_or_staff_required
def admin_get_order_details_by_user(order_id,user_id):
    try:
        orders = Order.query.filter_by(user_id=user_id, id=order_id).all()
        orders_data = [order_detail_to_dict(order) for order in orders]

        if not orders_data:
            return jsonify({
                "message": "No orders found for this user.",
                "status": 404,
                "data": []
            }), 404

        return jsonify({
            "message": "Orders fetched successfully.",
            "status": 200,
            "data": orders_data
        }), 200
    except Exception as e:
        return jsonify({
            "message": "Something went wrong.",
            "status": 500,
            "error": str(e)
        }), 500

@app.put("/api/admin/order/<int:order_id>/status")
@jwt_required()
@admin_or_staff_required
def admin_update_order_status(order_id):
    try:
        order = Order.query.get(order_id)
        if not order:
            return jsonify({
                "message": "Order not found.",
                "status": 404
            }), 404
        data = request.get_json(silent=True) or {}
        new_status = data.get("status")
        if not new_status:
            return jsonify({
                "message": "Status is required.",
                "status": 400
            }), 400


        if data['status'] not in ["completed", "cancelled","pending"]:
                return jsonify({
                    "message": "Invalid status value.",
                    "status": 400
                }), 400
        order = Order.query.get(order_id)
        if not order:
            return jsonify({
                "message": "Order not found.",
                "status": 404
            }), 404

        order.status = new_status
        db.session.commit()

        order_data = order_to_dict(order)
        return jsonify({
            "message": "Order status updated successfully.",
            "status": 200,
            "data": order_data
        }), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({
            "message": "Something went wrong.",
            "status": 500,
            "error": str(e)
        }), 500


# ------------------- reports -------------------
@app.get("/api/admin/report")
@jwt_required()
@admin_or_staff_required
def admin_get_order_report():
    try:
        sort_type = request.args.get("type")  # day | week | month
        now = datetime.utcnow()

        query = Order.query

        if sort_type == "day":
            start = now.replace(hour=0, minute=0, second=0, microsecond=0)
            query = query.filter(Order.created_at >= start)

        elif sort_type == "week":
            start = now - timedelta(days=7)
            query = query.filter(Order.created_at >= start)

        elif sort_type == "month":
            start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
            query = query.filter(Order.created_at >= start)

        elif sort_type is not None:
            return jsonify({
                "message": "Invalid type. Use day, week, or month.",
                "status": 400
            }), 400

        orders = query.order_by(Order.created_at.desc()).all()
        orders_data = [order_to_dict(order) for order in orders]

        return jsonify({
            "message": "Order report fetched successfully",
            "status": 200,
            "total_orders": len(orders_data),
            "data": orders_data
        }), 200

    except Exception as e:
        return jsonify({
            "message": "Something went wrong",
            "status": 500,
            "error": str(e)
        }), 500






