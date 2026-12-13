from pydantic import BaseModel, EmailStr, Field, field_validator, model_validator


class SignupRequest(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    email: EmailStr
    password: str = Field(min_length=8, max_length=64)
    confirm_password: str

    @model_validator(mode="after")
    def passwords_match(self):
        if self.password != self.confirm_password:
            raise ValueError("Passwords do not match")
        return self


class UserOut(BaseModel):
    id: int
    name: str
    email: EmailStr
    role: str

    # user.role ek Role object hai; response mein sirf uska naam bhejna hai
    @field_validator("role", mode="before")
    @classmethod
    def role_name(cls, v):
        return v.name if hasattr(v, "name") else v

    model_config = {"from_attributes": True}
