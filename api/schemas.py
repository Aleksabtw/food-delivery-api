from pydantic import BaseModel, EmailStr, Field, field_validator
from typing import Optional, List
from datetime import datetime
from .models import UserRole, OrderStatus

# Пользователи 
# Базовая схема (общие поля)
class UserBase(BaseModel):
    email: EmailStr
    full_name: Optional[str] = None
    phone_number: Optional[str] = None

# Для регистрации (с паролем и ролью)
class UserCreate(UserBase):
    password: str = Field(..., min_length=8)

    # Валидация: пароль должен содержать букву и цифру
    @field_validator('password')
    def validate_password(cls, v):
        if not any(c.isalpha() for c in v) or not any(c.isdigit() for c in v):
            raise ValueError('Пароль должен содержать хотя бы одну букву и одну цифру')
        return v

# Для ответа (без пароля)
class UserResponse(UserBase):
    id: int
    role: UserRole
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True  # Позволяет читать данные из ORM-объектов

# Токены 
# Ответ с токенами
class Token(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"

# Данные, извлекаемые из токена
class TokenData(BaseModel):
    user_id: Optional[int] = None

# Блюда 
# Базовая схема блюда
class DishBase(BaseModel):
    name: str = Field(..., max_length=100)
    description: Optional[str] = None
    price: float = Field(..., gt=0)  # цена > 0
    category_id: int
    is_available: bool = True

# Для создания блюда
class DishCreate(DishBase):
    pass

# Для ответа с ID
class DishResponse(DishBase):
    id: int
    class Config:
        from_attributes = True

# Заказы 
# Строка заказа при создании
class OrderItemCreate(BaseModel):
    dish_id: int
    quantity: int = Field(..., gt=0)  # количество > 0

# Создание заказа
class OrderCreate(BaseModel):
    delivery_address: str
    payment_method_id: int
    items: List[OrderItemCreate]

# Строка заказа в ответе
class OrderItemResponse(BaseModel):
    id: int
    dish_id: int
    dish_name: str
    quantity: int
    price: float
    class Config:
        from_attributes = True

# Заказ в ответе
class OrderResponse(BaseModel):
    id: int
    client_id: int
    courier_id: Optional[int]
    status: OrderStatus
    total_price: float
    delivery_cost: float
    delivery_address: str
    payment_method_id: Optional[int] = None
    created_at: datetime
    delivered_at: Optional[datetime] = None
    items: List[OrderItemResponse]
    class Config:
        from_attributes = True

# Для PUT /api/users/me — обновление профиля
class UserUpdate(BaseModel):
    full_name: Optional[str] = None
    phone_number: Optional[str] = None

# Обновление профиля клиента 
class ClientProfileUpdate(BaseModel):
    gender: Optional[str] = None
    address: Optional[str] = None
    date_of_birth: Optional[datetime] = None

# Для POST /api/auth/login — вход
class LoginRequest(BaseModel):
    email: EmailStr
    password: str

# Для POST /api/auth/refresh — обновление токена
class RefreshTokenRequest(BaseModel):
    refresh_token: str

# Категории
class CategoryCreate(BaseModel):
    name: str = Field(..., max_length=50)

class CategoryResponse(BaseModel):
    id: int
    name: str
    class Config:
        from_attributes = True

# Способы оплаты
# Справочник
class PaymentMethodResponse(BaseModel):
    id: int
    name: str
    class Config:
        from_attributes = True

# Способ оплаты клиента (создание)
class ClientPaymentMethodCreate(BaseModel):
    payment_method_id: int
    card_or_account_number: Optional[str] = Field(None, max_length=20)

    @field_validator('card_or_account_number')
    def mask_card(cls, v):
        if v is None:
            return v
        # Оставляем только последние 4 цифры, остальное маскируем
        digits = ''.join(c for c in v if c.isdigit())
        if len(digits) < 4:
            raise ValueError('Номер карты должен содержать минимум 4 цифры')
        return f"****{digits[-4:]}"

# Способ оплаты клиента (ответ)
class ClientPaymentMethodResponse(BaseModel):
    id: int
    payment_method_id: int
    card_or_account_number: Optional[str] = None
    class Config:
        from_attributes = True

# Обновление статуса заказа (курьером) 
class OrderStatusUpdate(BaseModel):
    status: OrderStatus

# Изменение роли пользователя (админ) 
class UserRoleUpdate(BaseModel):
    role: UserRole

# Способ оплаты клиента (обновление)
class ClientPaymentMethodUpdate(BaseModel):
    payment_method_id: Optional[int] = None
    card_or_account_number: Optional[str] = Field(None, max_length=20)

    @field_validator('card_or_account_number')
    def mask_card(cls, v):
        if v is None:
            return v
        # Оставляем только последние 4 цифры, остальное маскируем
        digits = ''.join(c for c in v if c.isdigit())
        if len(digits) < 4:
            raise ValueError('Номер карты должен содержать минимум 4 цифры')
        return f"****{digits[-4:]}"

# Назначение курьера на заказ (админ)
class AssignCourierRequest(BaseModel):
    courier_id: int