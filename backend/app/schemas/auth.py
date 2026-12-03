from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, EmailStr, Field


class LoginRequest(BaseModel):
    username: str = Field(..., min_length=2, max_length=100)
    password: str = Field(..., min_length=1, max_length=200)


class UserMeResponse(BaseModel):
    id: int
    username: str
    email: EmailStr
    role: str
    is_active: bool
    last_login_at: Optional[datetime] = None
    staff_id: Optional[int] = None
    staff_code: Optional[str] = None
    full_name: str
    specializations: List[str] = []
    profile_picture_url: Optional[str] = None


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserMeResponse


class ChangePasswordRequest(BaseModel):
    current_password: str = Field(..., min_length=1)
    new_password: str = Field(..., min_length=8, max_length=128)
