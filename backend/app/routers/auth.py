from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session, joinedload

from app.core.database import get_db
from app.core.deps import get_client_ip, get_current_user
from app.core.security import create_access_token, hash_password, verify_password
from app.core.timezone import now_ist
from app.models.staff import StaffStatus
from app.models.user import User, UserRole
from app.schemas.auth import ChangePasswordRequest, LoginRequest, TokenResponse, UserMeResponse
from app.services.audit_service import log_audit

router = APIRouter(prefix="/auth", tags=["Authentication"])


def _build_user_me(user: User) -> UserMeResponse:
    sp = user.staff_profile
    default_name = "Main Administrator" if user.role == UserRole.MAIN_ADMIN.value else "Manager"
    return UserMeResponse(
        id=user.id,
        username=user.username,
        email=user.email,
        role=user.role,
        is_active=user.is_active,
        last_login_at=user.last_login_at,
        staff_id=sp.id if sp else None,
        staff_code=sp.staff_code if sp else None,
        full_name=sp.full_name if sp else default_name,
        specializations=sp.specializations if sp else [],
        profile_picture_url=sp.profile_picture_url if sp else None,
    )


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, request: Request, db: Session = Depends(get_db)):
    user = (
        db.query(User)
        .options(joinedload(User.staff_profile))
        .filter((User.username == payload.username) | (User.email == payload.username))
        .first()
    )
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username/email or password",
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Your account is deactivated. Please contact the Main Admin.",
        )
    if user.role == UserRole.STAFF.value:
        if not user.staff_profile or user.staff_profile.status != StaffStatus.ACTIVE.value:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Your staff account is inactive. Please contact the Main Admin.",
            )
    elif user.role == UserRole.MANAGER.value:
        if user.staff_profile and user.staff_profile.status != StaffStatus.ACTIVE.value:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Your manager account is inactive. Please contact the Main Admin.",
            )

    user.last_login_at = now_ist()
    log_audit(
        db,
        actor_user_id=user.id,
        action="USER_LOGIN",
        entity_type="user",
        entity_id=user.id,
        ip_address=get_client_ip(request),
    )
    db.commit()
    db.refresh(user)

    token = create_access_token(
        subject=user.id,
        extra_claims={"role": user.role, "username": user.username},
    )
    return TokenResponse(access_token=token, user=_build_user_me(user))


@router.get("/me", response_model=UserMeResponse)
def get_me(current_user: User = Depends(get_current_user)):
    return _build_user_me(current_user)


@router.post("/change-password", status_code=status.HTTP_200_OK)
def change_password(
    payload: ChangePasswordRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not verify_password(payload.current_password, current_user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Current password is incorrect",
        )
    current_user.password_hash = hash_password(payload.new_password)
    log_audit(
        db,
        actor_user_id=current_user.id,
        action="PASSWORD_CHANGED",
        entity_type="user",
        entity_id=current_user.id,
        ip_address=get_client_ip(request),
    )
    db.commit()
    return {"message": "Password updated successfully"}
