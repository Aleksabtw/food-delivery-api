from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from ..database import get_db
from ..models import User, Client, Courier, UserRole
from ..schemas import UserResponse, UserUpdate, ClientProfileUpdate
from ..dependencies import get_current_user

router = APIRouter(prefix="/api/users", tags=["Пользователи"])


# PUT /api/users/me — обновить свой профиль (общие поля)
@router.put("/me", response_model=UserResponse)
def update_my_profile(
    user_data: UserUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    # Обновляем только переданные поля (не None)
    update_data = user_data.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(current_user, key, value)
    db.commit()
    db.refresh(current_user)
    return current_user


# PUT /api/users/me/client-profile — обновить адрес клиента
@router.put("/me/client-profile")
def update_client_profile(
    profile_data: ClientProfileUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    # Только клиент может обновлять свой профиль клиента
    if current_user.role != UserRole.client:
        raise HTTPException(
            status_code=403,
            detail="Только клиенты могут обновлять профиль клиента"
        )
    if not current_user.client_profile:
        raise HTTPException(status_code=404, detail="Профиль клиента не найден")

    # Обновляем только переданные поля (не None)
    update_data = profile_data.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(current_user.client_profile, key, value)
    db.commit()
    db.refresh(current_user.client_profile)
    return {"message": "Адрес обновлён"}

