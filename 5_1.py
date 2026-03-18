from fastapi import FastAPI, HTTPException, Response, Request, Cookie, status
from fastapi.responses import JSONResponse
from pydantic import BaseModel
import uuid
import hmac
import hashlib
import time
from typing import Optional, Dict
import os

app = FastAPI()

SECRET_KEY = os.getenv("SECRET_KEY", "my-super-secret-key-change-in-production")
TIMESTAMP_SECRET = os.getenv("TIMESTAMP_SECRET", "timestamp-secret-key-change-in-production")

class LoginRequest(BaseModel):
    username: str
    password: str

class UserProfile(BaseModel):
    user_id: str
    username: str
    email: str
    full_name: str

fake_users_db = {
    "user123": {
        "username": "user123",
        "password": "password123",
        "email": "user123@example.com",
        "full_name": "User One",
        "user_id": str(uuid.uuid4())
    },
    "alice": {
        "username": "larisa",
        "password": "larisapass",
        "email": "larisa@example.com",
        "full_name": "Larisa Jam",
        "user_id": str(uuid.uuid4())
    }
}

user_id_index = {user["user_id"]: user for user in fake_users_db.values()}

class SessionManager:
    @staticmethod
    def create_signature(user_id: str, timestamp: int) -> str:
        message = f"{user_id}.{timestamp}".encode('utf-8')
        signature = hmac.new(
            key=SECRET_KEY.encode('utf-8'),
            msg=message,
            digestmod=hashlib.sha256
        ).hexdigest()
        return signature

    @staticmethod
    def verify_signature(user_id: str, timestamp: int, signature: str) -> bool:
        expected_signature = SessionManager.create_signature(user_id, timestamp)
        return hmac.compare_digest(expected_signature, signature)

    @staticmethod
    def create_session_token(user_id: str) -> str:
        timestamp = int(time.time())
        signature = SessionManager.create_signature(user_id, timestamp)
        return f"{user_id}.{timestamp}.{signature}"

    @staticmethod
    def parse_session_token(token: str) -> tuple[Optional[str], Optional[int], Optional[str]]:
        try:
            parts = token.split('.')
            if len(parts) != 3:
                return None, None, None

            user_id = parts[0]
            timestamp = int(parts[1])
            signature = parts[2]

            uuid.UUID(user_id)

            return user_id, timestamp, signature
        except (ValueError, IndexError, AttributeError):
            return None, None, None

    @staticmethod
    def should_refresh(last_activity: int, current_time: int) -> bool:
        elapsed = current_time - last_activity

        if elapsed > 300:
            return False, "expired"

        if elapsed >= 180 and elapsed <= 300:
            return True, "refresh"

        return False, "valid"

@app.post("/login")
async def login(
        request: LoginRequest,
        response: Response
):
    """
    Вход в систему
    """
    if request.username not in fake_users_db:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password"
        )

    user = fake_users_db[request.username]

    if user["password"] != request.password:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password"
        )

    session_token = SessionManager.create_session_token(user["user_id"])

    response.set_cookie(
        key="session_token",
        value=session_token,
        httponly=True,
        secure=False,
        samesite="lax",
        max_age=300,
        path="/"
    )

    return {
        "message": "Login successful",
        "username": request.username,
        "user_id": user["user_id"],
        "session_token": session_token,
        "expires_in": "5 minutes",
        "last_activity": int(time.time())
    }

@app.get("/profile")
async def get_profile(
        response: Response,
        session_token: Optional[str] = Cookie(None)
):
    """
    Проверяет подпись session_token
    """
    if not session_token:
        return JSONResponse(
            status_code=status.HTTP_401_UNAUTHORIZED,
            content={"message": "No session token provided"}
        )

    user_id, timestamp, signature = SessionManager.parse_session_token(session_token)

    if not all([user_id, timestamp, signature]):
        return JSONResponse(
            status_code=status.HTTP_401_UNAUTHORIZED,
            content={"message": "Invalid session format"}
        )

    if not SessionManager.verify_signature(user_id, timestamp, signature):
        return JSONResponse(
            status_code=status.HTTP_401_UNAUTHORIZED,
            content={"message": "Invalid session signature"}
        )

    current_time = int(time.time())
    should_refresh, status_code = SessionManager.should_refresh(timestamp, current_time)

    if status_code == "expired":
        return JSONResponse(
            status_code=status.HTTP_401_UNAUTHORIZED,
            content={"message": "Session expired"}
        )

    if user_id not in user_id_index:
        return JSONResponse(
            status_code=status.HTTP_401_UNAUTHORIZED,
            content={"message": "User not found"}
        )

    user = user_id_index[user_id]

    if should_refresh:
        new_session_token = SessionManager.create_session_token(user_id)

        response.set_cookie(
            key="session_token",
            value=new_session_token,
            httponly=True,
            secure=False,
            samesite="lax",
            max_age=300,
            path="/"
        )

        return {
            "message": "Profile accessed (session refreshed)",
            "user": UserProfile(
                user_id=user["user_id"],
                username=user["username"],
                email=user["email"],
                full_name=user["full_name"]
            ),
            "session_refreshed": True,
            "previous_activity": timestamp,
            "new_activity": current_time,
            "time_elapsed": current_time - timestamp
        }
    else:
        return {
            "message": "Profile accessed",
            "user": UserProfile(
                user_id=user["user_id"],
                username=user["username"],
                email=user["email"],
                full_name=user["full_name"]
            ),
            "session_refreshed": False,
            "last_activity": timestamp,
            "time_elapsed": current_time - timestamp
        }

@app.get("/user")
async def get_user_legacy(
        response: Response,
        session_token: Optional[str] = Cookie(None)
):
    """
    Получение профиля пользователя
    """
    return await get_profile(response, session_token)
