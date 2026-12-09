from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import Optional, List
from ..database import get_db
from ..models import Dish, Category, User
from ..schemas import DishCreate, DishResponse
from ..dependencies import get_current_admin

# Роутер с префиксом /api/dishes
router = APIRouter(prefix="/api/dishes", tags=["Блюда"])

# GET /api/dishes — список блюд с фильтрацией по категории и поиском
@router.get("/", response_model=List[DishResponse])
def get_dishes(
    category_id: Optional[int] = Query(None, description="Фильтр по ID категории"),
    search: Optional[str] = Query(None, description="Поиск по названию или описанию"),
    skip: int = Query(0, ge=0),          # пропустить N записей (пагинация)
    limit: int = Query(20, ge=1, le=100),  # взять N записей
    db: Session = Depends(get_db)
):
    query = db.query(Dish)
    if category_id is not None:
        query = query.filter(Dish.category_id == category_id)
    if search:
        search_pattern = f"%{search}%"  # % — wildcard
        query = query.filter(
            (Dish.name.ilike(search_pattern)) |      # поиск по имени
            (Dish.description.ilike(search_pattern)) # или по описанию
        )
    return query.offset(skip).limit(limit).all()

# GET /api/dishes/{dish_id} — одно блюдо по ID
@router.get("/{dish_id}", response_model=DishResponse)
def get_dish(dish_id: int, db: Session = Depends(get_db)):
    dish = db.query(Dish).filter(Dish.id == dish_id).first()
    if not dish:
        raise HTTPException(status_code=404, detail="Блюдо не найдено")
    return dish

# POST /api/dishes — создание блюда (только админ)
@router.post("/", response_model=DishResponse, status_code=201)
def create_dish(
    dish_data: DishCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin)
):
    # Проверяем, что категория существует
    category = db.query(Category).filter(Category.id == dish_data.category_id).first()
    if not category:
        raise HTTPException(status_code=404, detail="Категория не найдена")
    dish = Dish(**dish_data.model_dump())
    db.add(dish)
    db.commit()
    db.refresh(dish)  # подгружаем сгенерированный ID
    return dish

# PUT /api/dishes/{dish_id} — обновление блюда (только админ)
@router.put("/{dish_id}", response_model=DishResponse)
def update_dish(
    dish_id: int,
    dish_data: DishCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin)
):
    dish = db.query(Dish).filter(Dish.id == dish_id).first()
    if not dish:
        raise HTTPException(status_code=404, detail="Блюдо не найдено")
    
    if dish_data.category_id != dish.category_id:
        category = db.query(Category).filter(Category.id == dish_data.category_id).first()
        if not category:
            raise HTTPException(status_code=404, detail="Категория не найдена")
    
    # Обновляем поля по одному
    for key, value in dish_data.model_dump().items():
        setattr(dish, key, value)
    db.commit()
    db.refresh(dish)
    return dish

# DELETE /api/dishes/{dish_id} — удаление блюда (только админ)
@router.delete("/{dish_id}", status_code=204)
def delete_dish(
    dish_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin)
):
    dish = db.query(Dish).filter(Dish.id == dish_id).first()
    if not dish:
        raise HTTPException(status_code=404, detail="Блюдо не найдено")
    dish.is_available = False  # мягкое удаление
    db.commit()