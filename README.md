
# Food Delivery API

Backend REST API для службы доставки еды.

## Технологии

- Python
- FastAPI
- SQLAlchemy
- SQLite
- Pydantic
- JWT

## Возможности

- Регистрация и авторизация пользователей
- Управление клиентами и курьерами
- Просмотр меню и категорий блюд
- Создание и управление заказами
- Управление способами оплаты
- Разграничение доступа по ролям

## Установка

1. Клонировать репозиторий:

   git clone https://github.com/USERNAME/food-delivery-api.git

2. Перейти в папку проекта:

   cd food-delivery-api

3. Создать виртуальное окружение:

   python -m venv venv

4. Активировать виртуальное окружение:
   
   .venv\Scripts\activate

5. Установить зависимости:

   pip install -r requirements.txt

## Запуск

Команда запуска приложения:

uvicorn api.main:app --reload

## Документация API

После запуска приложения Swagger UI доступен по адресу:

http://127.0.0.1:8000/docs

## Тестовый администратор

Для проверки административных эндпоинтов через Swagger UI можно использовать тестовую учётную запись:

- Email: admin@test.com
- Password: Admin1234
