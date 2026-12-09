from .database import SessionLocal
from .models import PaymentMethod, Category, User, UserRole
from .auth import get_password_hash


def seed():
    db = SessionLocal()

    try:
        # Способы оплаты
        if db.query(PaymentMethod).count() == 0:
            for name in ["Карта", "СБП", "Наличные", "Сбер Пэй"]:
                db.add(PaymentMethod(name=name))

        # Категории блюд
        if db.query(Category).count() == 0:
            for name in ["Пицца", "Роллы", "Напитки", "Десерты"]:
                db.add(Category(name=name))

        # Тестовый администратор
        admin_email = "admin@test.com"

        existing_admin = (
            db.query(User)
            .filter(User.email == admin_email)
            .first()
        )

        if existing_admin is None:
            admin = User(
                email=admin_email,
                hashed_password=get_password_hash("Admin1234"),
                full_name="Администратор",
                role=UserRole.admin,
            )
            db.add(admin)

        db.commit()

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


if __name__ == "__main__":
    seed()