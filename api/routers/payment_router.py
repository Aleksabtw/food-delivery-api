from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from ..database import get_db
from ..models import PaymentMethod, ClientPaymentMethod, Order, User
from ..schemas import (
    PaymentMethodResponse,
    ClientPaymentMethodCreate,
    ClientPaymentMethodResponse,
    ClientPaymentMethodUpdate,
)
from ..dependencies import get_current_user, get_current_client

router = APIRouter(prefix="/api/payment-methods", tags=["Способы оплаты"])


# GET /api/payment-methods — справочник способов оплаты (Карта, СБП, Наличные)
@router.get("/", response_model=List[PaymentMethodResponse])
def get_payment_methods(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return db.query(PaymentMethod).all()


# GET /api/payment-methods/my — свои способы оплаты (клиент)
@router.get("/my", response_model=List[ClientPaymentMethodResponse])
def get_my_payment_methods(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_client)
):
    return db.query(ClientPaymentMethod).filter(
        ClientPaymentMethod.client_id == current_user.id
    ).all()


# POST /api/payment-methods — добавить способ оплаты (клиент)
@router.post("/", response_model=ClientPaymentMethodResponse, status_code=201)
def create_payment_method(
    data: ClientPaymentMethodCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_client)
):
    # Проверяем, что способ из справочника существует
    method = db.query(PaymentMethod).filter(
        PaymentMethod.id == data.payment_method_id
    ).first()
    if not method:
        raise HTTPException(status_code=404, detail="Способ оплаты не найден")

    # Для карты/СБП/СберПэй нужен номер
    if method.name in ("Карта", "СБП", "Сбер Пэй") and not data.card_or_account_number:
        raise HTTPException(
            status_code=400,
            detail="Для этого способа оплаты нужен номер карты/счёта"
        )

    cpm = ClientPaymentMethod(
        client_id=current_user.id,
        payment_method_id=data.payment_method_id,
        card_or_account_number=data.card_or_account_number,
    )
    db.add(cpm)
    db.commit()
    db.refresh(cpm)
    return cpm


# PUT /api/payment-methods/{method_id} — обновить способ оплаты (клиент)
@router.put("/{method_id}", response_model=ClientPaymentMethodResponse)
def update_payment_method(
    method_id: int,
    data: ClientPaymentMethodUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_client)
):
    cpm = db.query(ClientPaymentMethod).filter(
        ClientPaymentMethod.id == method_id,
        ClientPaymentMethod.client_id == current_user.id,  # только свой
    ).first()
    if not cpm:
        raise HTTPException(status_code=404, detail="Способ оплаты не найден")

    update_data = data.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(cpm, key, value)
    db.commit()
    db.refresh(cpm)
    return cpm


# DELETE /api/payment-methods/{method_id} — удалить способ оплаты (клиент)
@router.delete("/{method_id}", status_code=204)
def delete_payment_method(
    method_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_client)
):
    cpm = db.query(ClientPaymentMethod).filter(
        ClientPaymentMethod.id == method_id,
        ClientPaymentMethod.client_id == current_user.id,
    ).first()
    if not cpm:
        raise HTTPException(status_code=404, detail="Способ оплаты не найден")

    # Нельзя удалить способ оплаты, использованный в заказах
    used = db.query(Order).filter(Order.payment_method_id == cpm.id).first()
    if used:
        raise HTTPException(
            status_code=400,
            detail="Нельзя удалить способ оплаты, использованный в заказах"
        )

    db.delete(cpm)
    db.commit()