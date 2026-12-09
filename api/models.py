from sqlalchemy import Column, Integer, String, Float, ForeignKey, DateTime, Enum, Boolean
from sqlalchemy.orm import relationship
from datetime import datetime, timezone
import enum
from .database import Base

# Роли пользователей
class UserRole(str, enum.Enum):
    client = "client"
    courier = "courier"
    admin = "admin"

# Статусы заказа
class OrderStatus(str, enum.Enum):
    created = "created"
    cooking = "cooking"
    delivering = "delivering"
    delivered = "delivered"
    cancelled = "cancelled"

# Пользователь (все роли в одной таблице)
class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True, nullable=False)  # логин
    hashed_password = Column(String, nullable=False)  # хеш пароля
    full_name = Column(String)
    phone_number = Column(String)
    role = Column(Enum(UserRole), default=UserRole.client, nullable=False)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    # Связи с профилями (1-к-1)
    client_profile = relationship("Client", back_populates="user", uselist=False)
    courier_profile = relationship("Courier", back_populates="user", uselist=False)

# Профиль клиента (доп. данные)
class Client(Base):
    __tablename__ = "clients"
    user_id = Column(Integer, ForeignKey("users.id"), primary_key=True)
    gender = Column(String)
    address = Column(String)
    date_of_birth = Column(DateTime)

    user = relationship("User", back_populates="client_profile")
    payment_methods = relationship("ClientPaymentMethod", back_populates="client")
    orders = relationship("Order", back_populates="client")

# Профиль курьера (доп. данные)
class Courier(Base):
    __tablename__ = "couriers"
    user_id = Column(Integer, ForeignKey("users.id"), primary_key=True)

    user = relationship("User", back_populates="courier_profile")
    orders = relationship("Order", back_populates="courier")

# Категория блюд
class Category(Base):
    __tablename__ = "categories"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, nullable=False)

    dishes = relationship("Dish", back_populates="category")

# Блюдо
class Dish(Base):
    __tablename__ = "dishes"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    description = Column(String)
    price = Column(Float, nullable=False)
    category_id = Column(Integer, ForeignKey("categories.id"))
    is_available = Column(Boolean, default=True)

    category = relationship("Category", back_populates="dishes")
    order_items = relationship("OrderItem", back_populates="dish")

# Справочник способов оплаты (Карта, СБП, Наличные)
class PaymentMethod(Base):
    __tablename__ = "payment_methods"
    id = Column(Integer, primary_key=True)
    name = Column(String, unique=True, nullable=False)

    client_payment_methods = relationship("ClientPaymentMethod", back_populates="payment_method")

# Конкретный способ оплаты клиента (с номером карты/счета)
class ClientPaymentMethod(Base):
    __tablename__ = "client_payment_methods"
    id = Column(Integer, primary_key=True)
    client_id = Column(Integer, ForeignKey("clients.user_id"))
    payment_method_id = Column(Integer, ForeignKey("payment_methods.id"))
    card_or_account_number = Column(String)

    client = relationship("Client", back_populates="payment_methods")
    payment_method = relationship("PaymentMethod", back_populates="client_payment_methods")
    orders = relationship("Order", back_populates="payment_method")

# Заказ
class Order(Base):
    __tablename__ = "orders"
    id = Column(Integer, primary_key=True, index=True)
    client_id = Column(Integer, ForeignKey("clients.user_id"))
    courier_id = Column(Integer, ForeignKey("couriers.user_id"), nullable=True)
    status = Column(Enum(OrderStatus), default=OrderStatus.created)
    total_price = Column(Float, default=0.0)
    delivery_cost = Column(Float, default=0.0)
    delivery_address = Column(String)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    delivered_at = Column(DateTime, nullable=True)
    payment_method_id = Column(Integer, ForeignKey("client_payment_methods.id"))

    client = relationship("Client", back_populates="orders")
    courier = relationship("Courier", back_populates="orders")
    payment_method = relationship("ClientPaymentMethod", back_populates="orders")
    items = relationship("OrderItem", back_populates="order", cascade="all, delete-orphan")

# Строка заказа (состав заказа)
class OrderItem(Base):
    __tablename__ = "order_items"
    id = Column(Integer, primary_key=True)
    order_id = Column(Integer, ForeignKey("orders.id"))
    dish_id = Column(Integer, ForeignKey("dishes.id"))
    quantity = Column(Integer, nullable=False)
    price = Column(Float, nullable=False)  # цена на момент заказа

    order = relationship("Order", back_populates="items")
    dish = relationship("Dish", back_populates="order_items")

    @property
    def dish_name(self) -> str:
        return self.dish.name if self.dish else None
