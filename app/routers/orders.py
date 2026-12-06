
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy.exc import SQLAlchemyError

from app.database import get_db
from app.schemas.order import (
    OrderCreate,
    OrderResponse,
    OrderStatusUpdate,
    OrderStatus
)
from app.models.book import Book
from app.models.order import Order
from app.models.order_item import OrderItem
from app.models.user import User
from app.core.dependencies import get_current_user, require_role


router = APIRouter(
    prefix="/api/v1/orders",
    tags=["Orders"]
)


# 1. GET all orders
# Admin: all orders
# Customer: only their own orders
@router.get("/", response_model=list[OrderResponse])
def get_all_orders(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    query = db.query(Order)

    if current_user.role != "admin":
        query = query.filter(Order.user_id == current_user.id)

    return query.order_by(Order.created_at.desc()).all()


# 2. GET order by ID
# Admin: any order
# Customer: only their own order
@router.get("/{order_id}", response_model=OrderResponse)
def get_order_by_id(
    order_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    order = db.query(Order).filter(
        Order.id == order_id
    ).first()

    if not order:
        raise HTTPException(
            status_code=404,
            detail="Order not found"
        )

    if current_user.role != "admin" and order.user_id != current_user.id:
        raise HTTPException(
            status_code=404,
            detail="Order not found"
        )

    return order


# 3. UPDATE order status
# Admin only
@router.patch("/{order_id}/status", response_model=OrderResponse)
def update_order_status(
    order_id: int,
    status_data: OrderStatusUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("admin"))
):
    order = db.query(Order).filter(
        Order.id == order_id
    ).first()

    if not order:
        raise HTTPException(
            status_code=404,
            detail="Order not found"
        )

    current_status = order.status
    new_status = status_data.status.value

    allowed_transitions = {
        "Pending": ["Confirmed"],
        "Confirmed": ["Shipped"],
        "Shipped": ["Delivered"],
        "Delivered": [],
        "Cancelled": [],
    }

    if new_status not in allowed_transitions.get(current_status, []):
        raise HTTPException(
            status_code=400,
            detail=(
                f"Cannot change order status from "
                f"{current_status} to {new_status}"
            )
        )

    order.status = new_status

    try:
        db.commit()
        db.refresh(order)

    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Order status update failed due to a database error."
        )

    return order


# 4. CANCEL order
# Customer: own order only
# Admin: any eligible order
@router.patch("/{order_id}/cancel", response_model=OrderResponse)
def cancel_order(
    order_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    try:
        order = db.query(Order).filter(
            Order.id == order_id
        ).first()

        if not order:
            raise HTTPException(
                status_code=404,
                detail="Order not found"
            )

        if current_user.role != "admin" and order.user_id != current_user.id:
            raise HTTPException(
                status_code=404,
                detail="Order not found"
            )

        if order.status == OrderStatus.CANCELLED.value:
            raise HTTPException(
                status_code=400,
                detail="Order is already cancelled"
            )

        if order.status not in [
            OrderStatus.PENDING.value,
            OrderStatus.CONFIRMED.value
        ]:
            raise HTTPException(
                status_code=400,
                detail=f"Cannot cancel an order with status {order.status}"
            )

        # Restore stock for each book in the order
        for item in order.items:
            book = db.query(Book).filter(
                Book.id == item.book_id
            ).first()

            if not book:
                raise HTTPException(
                    status_code=404,
                    detail=f"Book with ID {item.book_id} not found"
                )

            book.stock += item.quantity

        order.status = OrderStatus.CANCELLED.value

        db.commit()
        db.refresh(order)

        return order

    except HTTPException:
        db.rollback()
        raise

    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Order cancellation failed due to a database error."
        )


# 5. CREATE order
# Both customers and admins can create orders
@router.post("/", response_model=OrderResponse, status_code=201)
def create_order(
    order_data: OrderCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    try:
        total_amount = 0
        order_items = []

        # Check each requested book
        for item in order_data.items:

            book = (
                db.query(Book)
                .filter(Book.id == item.book_id)
                .with_for_update()
                .first()
            )

            if not book:
                raise HTTPException(
                    status_code=404,
                    detail=f"Book with ID {item.book_id} not found"
                )

            if book.stock < item.quantity:
                raise HTTPException(
                    status_code=400,
                    detail=f"Insufficient stock for book: {book.title}"
                )

            item_total = book.price * item.quantity
            total_amount += item_total

            order_items.append({
                "book": book,
                "quantity": item.quantity,
                "price": book.price
            })

        # Create order and associate it with the logged-in user
        new_order = Order(
            user_id=current_user.id,
            customer_name=order_data.customer_name,
            email=order_data.email,
            phone=order_data.phone,
            address=order_data.address,
            total_amount=total_amount,
            status=OrderStatus.PENDING.value
        )

        db.add(new_order)
        db.flush()

        # Create order items and reduce stock
        for item in order_items:

            order_item = OrderItem(
                order_id=new_order.id,
                book_id=item["book"].id,
                quantity=item["quantity"],
                price=item["price"]
            )

            item["book"].stock -= item["quantity"]

            db.add(order_item)

        db.commit()
        db.refresh(new_order)

        return new_order

    except HTTPException:
        db.rollback()
        raise

    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Order could not be created due to a database error."
        )
