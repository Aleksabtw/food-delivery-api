from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session, joinedload
from typing import List
from datetime import datetime, timezone
from ..database import get_db
from ..models import (
    Order, OrderItem, Dish, ClientPaymentMethod,
    User, UserRole, OrderStatus
)
from ..schemas import OrderCreate, OrderResponse, OrderStatusUpdate
from ..dependencies import (
    get_current_user, get_current_client, get_current_courier
)

# Основной роутер для /api/orders
router = APIRouter(prefix="/api/orders", tags=["Заказы"])

# Дополнительный роутер для /api/couriers
courier_router = APIRouter(prefix="/api/couriers", tags=["Курьеры"])

# Стоимость доставки (фиксированная)
DELIVERY_COST = 100.0


# POST /api/orders — создание заказа (только клиент)
@router.post("/", response_model=OrderResponse, status_code=201)
def create_order(
    order_data: OrderCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_client)
):
    # Проверяем, что у клиента есть профиль
    if not current_user.client_profile:
        raise HTTPException(status_code=400, detail="Профиль клиента не найден")

    # Проверяем, что способ оплаты принадлежит клиенту
    payment_method = db.query(ClientPaymentMethod).filter(
        ClientPaymentMethod.id == order_data.payment_method_id,
        ClientPaymentMethod.client_id == current_user.id
    ).first()
    if not payment_method:
        raise HTTPException(status_code=404, detail="Способ оплаты не найден")

    if not order_data.items:
        raise HTTPException(status_code=400, detail="Заказ не может быть пустым")

    # Загружаем блюда, проверяем доступность, считаем сумму
    total_price = 0.0
    items_to_create = []
    for item in order_data.items:
        dish = db.query(Dish).filter(Dish.id == item.dish_id).first()
        if not dish:
            raise HTTPException(status_code=404, detail=f"Блюдо с ID {item.dish_id} не найдено")
        if not dish.is_available:
            raise HTTPException(status_code=400, detail=f"Блюдо '{dish.name}' недоступно")
        total_price += dish.price * item.quantity
        items_to_create.append({
            "dish_id": dish.id,
            "quantity": item.quantity,
            "price": dish.price,  # фиксируем цену на момент заказа
        })

    # Создаём заказ
    order = Order(
        client_id=current_user.id,
        status=OrderStatus.created,
        total_price=total_price,
        delivery_cost=DELIVERY_COST,
        delivery_address=order_data.delivery_address,
        payment_method_id=order_data.payment_method_id,
    )
    db.add(order)
    db.flush()  # получаем order.id до commit

    # Создаём строки заказа
    for item_data in items_to_create:
        db.add(OrderItem(order_id=order.id, **item_data))

    db.commit()

    # Подгружаем заказ с блюдами, чтобы dish_name попал в ответ
    order = db.query(Order).options(
        joinedload(Order.items).joinedload(OrderItem.dish)
    ).filter(Order.id == order.id).first()
    return order


# GET /api/orders/my — свои заказы (клиент)
@router.get("/my", response_model=List[OrderResponse])
def get_my_orders(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_client)
):
    orders = db.query(Order).options(
        joinedload(Order.items).joinedload(OrderItem.dish)
    ).filter(Order.client_id == current_user.id).order_by(Order.created_at.desc()).all()
    return orders


# GET /api/couriers/orders — назначенные заказы (курьер)
@courier_router.get("/orders", response_model=List[OrderResponse])
def get_courier_orders(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_courier)
):
    orders = db.query(Order).options(
        joinedload(Order.items).joinedload(OrderItem.dish)
    ).filter(Order.courier_id == current_user.id).order_by(Order.created_at.desc()).all()
    return orders


# GET /api/orders/{order_id} — детали заказа
@router.get("/{order_id}", response_model=OrderResponse)
def get_order(
    order_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    order = db.query(Order).options(
        joinedload(Order.items).joinedload(OrderItem.dish)
    ).filter(Order.id == order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Заказ не найден")

    # Проверка прав доступа
    is_admin = current_user.role == UserRole.admin
    is_owner = current_user.role == UserRole.client and order.client_id == current_user.id
    is_courier = current_user.role == UserRole.courier and order.courier_id == current_user.id
    if not (is_admin or is_owner or is_courier):
        raise HTTPException(status_code=403, detail="Доступ запрещён")

    return order


# PUT /api/orders/{order_id}/status — обновление статуса (курьер или админ)
@router.put("/{order_id}/status", response_model=OrderResponse)
def update_order_status(
    order_id: int,
    status_data: OrderStatusUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    order = db.query(Order).options(
        joinedload(Order.items).joinedload(OrderItem.dish)
    ).filter(Order.id == order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Заказ не найден")

    # Только админ или назначенный курьер
    is_admin = current_user.role == UserRole.admin
    is_assigned_courier = (
        current_user.role == UserRole.courier
        and order.courier_id == current_user.id
    )
    if not (is_admin or is_assigned_courier):
        raise HTTPException(
            status_code=403,
            detail="Только назначенный курьер или администратор может менять статус"
        )

    order.status = status_data.status
    # Если доставлен — фиксируем время доставки
    if status_data.status == OrderStatus.delivered:
        order.delivered_at = datetime.now(timezone.utc)

    db.commit()
    db.refresh(order)
    return order


# DELETE /api/orders/{order_id} — отмена заказа
@router.delete("/{order_id}")
def cancel_order(
    order_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    order = db.query(Order).filter(Order.id == order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Заказ не найден")

    is_admin = current_user.role == UserRole.admin
    is_owner = current_user.role == UserRole.client and order.client_id == current_user.id
    if not (is_admin or is_owner):
        raise HTTPException(status_code=403, detail="Доступ запрещён")

    # Нельзя отменить уже доставленный или отменённый заказ
    if order.status in (OrderStatus.delivered, OrderStatus.cancelled):
        raise HTTPException(
            status_code=400,
            detail=f"Заказ в статусе '{order.status.value}' нельзя отменить"
        )

    # Мягкое удаление — статус cancelled
    order.status = OrderStatus.cancelled
    db.commit()
    return {"message": "Заказ отменён", "order_id": order.id}