from fastapi import Request, HTTPException
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
import logging

# Логгер для всего приложения
logger = logging.getLogger("food_delivery")

# Middleware для централизованной обработки исключений
class ExceptionHandlerMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        try:
            # Пропускаем запрос дальше по цепочке
            response = await call_next(request)
            return response
        except HTTPException as e:
            # HTTP-исключения (401, 404 и т.д.)
            logger.warning(f"HTTP error for {request.method} {request.url.path}: {e.detail}")
            return JSONResponse(
                status_code=e.status_code,
                content={"detail": e.detail}
            )
        except Exception as e:
            # Любые другие (непредвиденные) ошибки
            logger.error(f"Unexpected error for {request.method} {request.url.path}: {e}")
            return JSONResponse(
                status_code=500,
                content={"detail": "Внутренняя ошибка сервера"}
            )