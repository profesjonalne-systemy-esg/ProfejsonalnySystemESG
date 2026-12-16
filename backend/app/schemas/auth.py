from pydantic import BaseModel, EmailStr, Field, field_validator

from app.schemas.user import UserOut

# bcrypt uwzględnia tylko pierwsze 72 bajty hasła
BCRYPT_MAX_BYTES = 72


class RegisterIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8)
    full_name: str = Field(min_length=2, max_length=255)

    @field_validator("email")
    @classmethod
    def lower_email(cls, value: str) -> str:
        return value.lower()

    @field_validator("full_name", mode="before")
    @classmethod
    def strip_name(cls, value):
        return value.strip() if isinstance(value, str) else value

    @field_validator("password")
    @classmethod
    def check_password(cls, value: str) -> str:
        if len(value.encode()) > BCRYPT_MAX_BYTES:
            raise ValueError("Hasło jest za długie (maks. 72 bajty)")
        if not any(c.isdigit() for c in value) or not any(c.isalpha() for c in value):
            raise ValueError("Hasło musi zawierać co najmniej jedną literę i jedną cyfrę")
        return value


class LoginIn(BaseModel):
    # zwykły tekst zamiast EmailStr: zły adres ma dać ten sam błąd co złe hasło
    email: str = Field(max_length=255)
    password: str = Field(max_length=200)

    @field_validator("email")
    @classmethod
    def lower_email(cls, value: str) -> str:
        return value.strip().lower()


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int  # sekundy
    user: UserOut
