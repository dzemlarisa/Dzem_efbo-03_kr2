from fastapi import FastAPI, HTTPException, Header, Depends
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from datetime import datetime
from typing import Optional

app = FastAPI(title="Headers Demo API with Pydantic")

class CommonHeaders(BaseModel):
    user_agent: str
    accept_language: str

    class Config:
        fields = {
            'user_agent': 'user-agent',
            'accept_language': 'accept-language'
        }

async def common_headers(
        user_agent: Optional[str] = Header(None, alias="user-agent"),
        accept_language: Optional[str] = Header(None, alias="accept-language")
) -> CommonHeaders:
    missing = []
    if not user_agent:
        missing.append("User-Agent")
    if not accept_language:
        missing.append("Accept-Language")

    if missing:
        raise HTTPException(
            status_code=400,
            detail=f"Missing required headers: {', '.join(missing)}"
        )

    return CommonHeaders(
        user_agent=user_agent,
        accept_language=accept_language
    )

@app.get("/headers")
async def get_headers(headers: CommonHeaders = Depends(common_headers)):
    return {
        "User-Agent": headers.user_agent,
        "Accept-Language": headers.accept_language
    }

@app.get("/info")
async def get_info(headers: CommonHeaders = Depends(common_headers)):
    response = JSONResponse({
        "User-Agent": headers.user_agent,
        "Accept-Language": headers.accept_language,
        "message": "Добро пожаловать! Ваши заголовки успешно обработаны."
    })
    response.headers["X-Server-Time"] = datetime.now().isoformat()
    return response