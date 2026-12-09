from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session, joinedload
from typing import List, Optional
from ..database import get_db
from ..models import User, UserRole, Order, OrderStatus, OrderItem, Client, Courier
from ..schemas import UserResponse, UserRoleUpdate, AssignCourierRequest, OrderResponse
from ..dependencies import get_current_admin

router = APIRouter(prefix="/api/admin", tags=["Администрирование"])


# GET /api/admin/users — список всех пользователей (админ)
@router.get("/users", response_model=List[UserResponse])
def get_users(
    role: Optional[UserRole] = Query(None, description="Фильтр по роли"),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin)
):
    query = db.query(User)
    if role is not None:
        query = query.filter(User.role == role)
    return query.offset(skip).limit(limit).all()


# PUT /api/admin/users/{user_id}/role — изменить роль пользователя (админ)
@router.put("/users/{user_id}/role", response_model=UserResponse)
def change_user_role(
    user_id: int,
    role_data: UserRoleUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin)
):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="Пользователь не найден")
    # Защита: нельзя менять свою роль
    if user.id == current_user.id:
        raise HTTPException(status_code=400, detail="Нельзя менять свою роль")

    new_role = role_data.role
    user.role = new_role

    # Создаём профиль, если его нет для новой роли
    if new_role == UserRole.courier and not user.courier_profile:
        db.add(Courier(user_id=user.id))
    elif new_role == UserRole.client and not user.client_profile:
        db.add(Client(user_id=user.id))
        
    db.commit()
    db.refresh(user)
    return user


# DELETE /api/admin/users/{user_id} — заблокировать пользователя (админ)
@router.delete("/users/{user_id}")
def block_user(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin)
):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="Пользователь не найден")
    # Защита: нельзя заблокировать себя
    if user.id == current_user.id:
        raise HTTPException(status_code=400, detail="Нельзя заблокировать себя")

    # Мягкое удаление — просто блокируем
    user.is_active = False
    db.commit()
    return {"message": "Пользователь заблокирован", "user_id": user.id}


# PUT /api/admin/orders/{order_id}/assign-courier — назначить курьера на заказ
@router.put("/orders/{order_id}/assign-courier")
def assign_courier(
    order_id: int,
    courier_data: AssignCourierRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin)
):
    # Ищем заказ
    order = db.query(Order).filter(Order.id == order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Заказ не найден")

    # Нельзя назначать курьера на завершённый или отменённый заказ
    if order.status in (OrderStatus.delivered, OrderStatus.cancelled):
        raise HTTPException(
            status_code=400,
            detail=f"Нельзя назначить курьера на заказ в статусе '{order.status.value}'"
        )

    # Проверяем, что пользователь — активный курьер
    courier = db.query(User).filter(
        User.id == courier_data.courier_id,
        User.role == UserRole.courier,
        User.is_active == True
    ).first()
    if not courier:
        raise HTTPException(status_code=404, detail="Курьер не найден или неактивен")

    # Назначаем курьера
    order.courier_id = courier.id
    # Если заказ только что создан — переводим в статус "готовится"
    if order.status == OrderStatus.created:
        order.status = OrderStatus.cooking

    db.commit()
    db.refresh(order)
    return {
        "message": "Курьер назначен",
        "order_id": order.id,
        "courier_id": courier.id,
        "status": order.status,
    }

# GET /api/admin/orders — список всех заказов (админ)
@router.get("/orders", response_model=List[OrderResponse])
def get_all_orders(
    status: Optional[OrderStatus] = Query(None, description="Фильтр по статусу заказа"),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin)
):
    # Загружаем заказы вместе со строками состава и блюдами, чтобы Pydantic
    # мог прочитать dish_name без ошибок DetachedInstanceError
    query = db.query(Order).options(
        joinedload(Order.items).joinedload(OrderItem.dish)
    )
    
    # Фильтруем по статусу, если он передан
    if status is not None:
        query = query.filter(Order.status == status)
        
    # Сортируем от новых к старым и применяем пагинацию
    orders = query.order_by(Order.created_at.desc()).offset(skip).limit(limit).all()
    
    return orders