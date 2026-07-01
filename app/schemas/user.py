from pydantic import BaseModel, EmailStr

class UserSignupSchema(BaseModel):
    name: str
    email: EmailStr
    password: str

class UserLoginSchema(BaseModel):
    email: EmailStr
    password: str
