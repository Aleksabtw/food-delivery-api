from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from ..database import get_db
from ..models import User, Client, UserRole
from ..schemas import (
    UserCreate, UserResponse, Token, RefreshTokenRequest
)
from ..auth import (
    get_password_hash, verify_password,
    create_access_token, create_refresh_token,
    decode_refresh_token,
)
from ..dependencies import get_current_user

router = APIRouter(prefix="/api/auth", tags=["Аутентификация"])

# POST /api/auth/register — регистрация нового пользователя
@router.post("/register", response_model=UserResponse, status_code=201)
def register(user_data: UserCreate, db: Session = Depends(get_db)):
    # Проверяем, что email ещё не занят
    existing = db.query(User).filter(User.email == user_data.email).first()
    if existing:
        raise HTTPException(status_code=400, detail="Email уже зарегистрирован")

    # Создаём пользователя с хешированным паролем
    user = User(
        email=user_data.email,
        hashed_password=get_password_hash(user_data.password),
        full_name=user_data.full_name,
        phone_number=user_data.phone_number,
        role=UserRole.client,
    )
    db.add(user)
    db.flush()  # чтобы получить user.id до commit

    # Всегда создаём профиль клиента
    db.add(Client(user_id=user.id))

    db.commit()
    db.refresh(user)
    return user


# POST /api/auth/login — вход, получение токенов
@router.post("/login", response_model=Token)
def login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db)
):
    # Ищем пользователя по email (поле username в форме = email)
    user = db.query(User).filter(User.email == form_data.username).first()
    if not user or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Неверный email или пароль",
            headers={"WWW-Authenticate": "Bearer"},
        )
    if not user.is_active:
        raise HTTPException(status_code=403, detail="Пользователь заблокирован")

    # sub должен быть строкой (требование JWT)
    access_token = create_access_token(data={"sub": str(user.id)})
    refresh_token = create_refresh_token(data={"sub": str(user.id)})
    return Token(access_token=access_token, refresh_token=refresh_token)


# POST /api/auth/refresh — обновление access-токена по refresh-токену
@router.post("/refresh", response_model=Token)
def refresh(
    refresh_data: RefreshTokenRequest,
    db: Session = Depends(get_db)
):
    token_data = decode_refresh_token(refresh_data.refresh_token)
    if token_data is None:
        raise HTTPException(status_code=401, detail="Недействительный refresh-токен")

    user = db.query(User).filter(User.id == token_data.user_id).first()
    if user is None or not user.is_active:
        raise HTTPException(status_code=401, detail="Пользователь не найден или заблокирован")

    # Выдаём новую пару токенов
    new_access = create_access_token(data={"sub": str(user.id)})
    new_refresh = create_refresh_token(data={"sub": str(user.id)})
    return Token(access_token=new_access, refresh_token=new_refresh)


# GET /api/auth/me — профиль текущего пользователя
@router.get("/me", response_model=UserResponse)
def get_me(current_user: User = Depends(get_current_user)):
    return current_user