from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session
from .database import get_db
from .auth import decode_access_token
from .models import User, UserRole

# Схема OAuth2: FastAPI ждёт токен в заголовке Authorization: Bearer ...
# tokenUrl указывает, куда идти за токеном 
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login")

# Достаёт текущего пользователя из токена
def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db)
) -> User:
    # Ошибка 401, если токен невалиден
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Не удалось проверить учетные данные",
        headers={"WWW-Authenticate": "Bearer"},
    )
    token_data = decode_access_token(token)
    if token_data is None:
        raise credentials_exception
    # Ищем пользователя в БД по user_id из токена
    user = db.query(User).filter(User.id == token_data.user_id).first()
    if user is None:
        raise credentials_exception
    if not user.is_active:  # блокировка
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Пользователь заблокирован"
        )
    return user

# Фабрика проверок роли: require_role(UserRole.courier) и т.п.
def require_role(required_role: UserRole):
    def role_checker(current_user: User = Depends(get_current_user)):
        # Пропускаем, если роль совпадает ИЛИ пользователь — админ
        if current_user.role != required_role and current_user.role != UserRole.admin:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Недостаточно прав для выполнения операции"
            )
        return current_user
    return role_checker

# Готовые зависимости по ролям
def get_current_client(current_user: User = Depends(require_role(UserRole.client))):
    return current_user

def get_current_courier(current_user: User = Depends(require_role(UserRole.courier))):
    return current_user

def get_current_admin(current_user: User = Depends(require_role(UserRole.admin))):
    return current_user