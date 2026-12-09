from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

# URL для подключения к SQLite (файл создается в текущей папке)
SQLALCHEMY_DATABASE_URL = "sqlite:///./food_delivery.db"

# Движок БД (check_same_thread=False нужен для FastAPI)
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})

# Фабрика сессий
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Базовый класс для моделей
Base = declarative_base()

# Зависимость: выдает сессию и закрывает после запроса
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()