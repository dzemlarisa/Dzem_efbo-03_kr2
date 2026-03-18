from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI()

class UserCreateReq(BaseModel):
    name: str
    email: str
    age: int
    is_subscribed: bool

class UserCreate(BaseModel):
    name: str
    email: str
    age: int
    is_subscribed: bool

@app.get("/")
def root():
    return {"message": "Hello from FastAPI!"}

@app.post("/create_user", response_model=UserCreate)
def create_user(user: UserCreateReq):
    return {
        "name": user.name,
        "email": user.email,
        "age": user.age,
        "is_subscribed": user.is_subscribed
    }