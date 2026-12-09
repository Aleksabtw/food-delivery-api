from datetime import datetime, timedelta, timezone
from jose import JWTError, jwt
from passlib.context import CryptContext
from .schemas import TokenData
from dotenv import load_dotenv
import os

# Загружаем переменные окружения из .env
load_dotenv()

# Секретный ключ для подписи JWT 
SECRET_KEY = os.getenv("SECRET_KEY", "secret_temp")
ALGORITHM = "HS256"  # алгоритм подписи
ACCESS_TOKEN_EXPIRE_MINUTES = 30  # время жизни access-токена
REFRESH_TOKEN_EXPIRE_DAYS = 7     # время жизни refresh-токена

# Контекст для хеширования паролей через bcrypt
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# Проверка пароля против хеша
def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)

# Хеширование пароля
def get_password_hash(password: str) -> str:
    return pwd_context.hash(password)

# Создание access-токена
def create_access_token(data: dict) -> str:
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire, "type": "access"})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)

# Создание refresh-токена
def create_refresh_token(data: dict) -> str:
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS)
    to_encode.update({"exp": expire, "type": "refresh"})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)

# Декодирование токена и извлечение user_id
def decode_access_token(token: str) -> TokenData:
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        if payload.get("type") != "access":  # проверка типа
            return None
        user_id = payload.get("sub")
        if user_id is None:
            return None
        return TokenData(user_id=int(user_id))
    except (JWTError, ValueError):
        return None

def decode_refresh_token(token: str) -> TokenData:
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        if payload.get("type") != "refresh":
            return None
        user_id = payload.get("sub")
        if user_id is None:
            return None
        return TokenData(user_id=int(user_id))
    except (JWTError, ValueError):
        return None