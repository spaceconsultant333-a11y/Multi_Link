
from pydantic import BaseModel, EmailStr, ConfigDict, Field, field_validator
from datetime import datetime
from typing import Optional


class AdminLogin(BaseModel):
    email: EmailStr
    password: str


class LinkCreate(BaseModel):
    name: str = Field(min_length=2, max_length=160)
    url: str
    description: Optional[str] = None
    category: Optional[str] = None


class LinkUpdate(BaseModel):
    name: Optional[str] = None
    url: Optional[str] = None
    description: Optional[str] = None
    category: Optional[str] = None
    is_active: Optional[bool] = None


class CredentialCreate(BaseModel):
    link_id: int = Field(gt=0)
    email: Optional[EmailStr] = None
    password: Optional[str] = Field(default=None, min_length=12)
    expires_at: Optional[datetime] = None
    notes: Optional[str] = None

    @field_validator("email", "password", "notes", mode="before")
    @classmethod
    def empty_to_none(cls, value):
        if isinstance(value, str) and not value.strip():
            return None
        return value

    @field_validator("password")
    @classmethod
    def validate_password(cls, value):
        if value is not None and len(value) < 12:
            raise ValueError("Password must contain at least 12 characters")
        return value


class CredentialStatus(BaseModel):
    is_active: bool


class ResetPassword(BaseModel):
    password: Optional[str] = Field(default=None, min_length=12)

    @field_validator("password", mode="before")
    @classmethod
    def empty_to_none(cls, value):
        if isinstance(value, str) and not value.strip():
            return None
        return value


class AdminPasswordChange(BaseModel):
    current_password: str
    new_password: str = Field(min_length=12)


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)
