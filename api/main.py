# api/main.py
import logging
from fastapi import FastAPI
from .database import engine, Base
from .middleware import ExceptionHandlerMiddleware
from .routers import (
    auth_router, users_router, dishes_router, categories_router,
    orders_router, payment_router, admin_router
)

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)

# Создание таблиц
Base.metadata.create_all(bind=engine)

from .seed import seed
seed()

app = FastAPI(title="Food Delivery API", version="1.0.0")

app.add_middleware(ExceptionHandlerMiddleware)

app.include_router(auth_router.router)
app.include_router(users_router.router)
app.include_router(dishes_router.router)
app.include_router(orders_router.router)
app.include_router(orders_router.courier_router)
app.include_router(payment_router.router)
app.include_router(admin_router.router)
app.include_router(categories_router.router)

@app.get("/")
def root():
    return {"message": "Food Delivery API", "version": "1.0.0", "docs": "/docs"}

@app.get("/health")
def health_check():
    return {"status": "healthy"}