from pydantic import BaseModel, EmailStr, Field, field_validator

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
