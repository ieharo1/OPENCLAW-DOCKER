from __future__ import annotations

import asyncio
import json
import logging
import os
import time
from typing import Any, Dict

import httpx
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, constr

load_dotenv()

APP_NAME = os.getenv("APP_NAME", "OpenClaw")
PROVIDER = os.getenv("MODEL_PROVIDER", "gemini").lower()
MODEL_NAME = os.getenv("MODEL_NAME", "gemini-2.5-flash")
API_KEY = os.getenv("API_KEY", "")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "") or API_KEY
API_BASE_URL = os.getenv("API_BASE_URL", "https://api.openai.com/v1")
SYSTEM_PROMPT = os.getenv("SYSTEM_PROMPT", "")
MAX_PROMPT_CHARS = int(os.getenv("MAX_PROMPT_CHARS", "8000"))
MAX_BODY_BYTES = int(os.getenv("MAX_BODY_BYTES", "32768"))
DEBUG = os.getenv("DEBUG", "false").lower() == "true"
CORS_ORIGINS = [o.strip() for o in os.getenv("CORS_ORIGINS", "http://localhost:8000").split(",") if o.strip()]
LOG_FILE = os.getenv("LOG_FILE", "").strip()

TELEGRAM_ENABLED = os.getenv("TELEGRAM_ENABLED", "false").lower() == "true"
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
TELEGRAM_POLL_TIMEOUT = int(os.getenv("TELEGRAM_POLL_TIMEOUT", "25"))
TELEGRAM_POLL_INTERVAL = float(os.getenv("TELEGRAM_POLL_INTERVAL", "1.5"))
TELEGRAM_ALLOWED_CHATS = {
    c.strip().lower()
    for c in os.getenv("TELEGRAM_ALLOWED_CHATS", "private").split(",")
    if c.strip()
}
TELEGRAM_ALLOWED_USER_IDS = {
    int(u) for u in os.getenv("TELEGRAM_ALLOWED_USER_IDS", "").split(",") if u.strip().isdigit()
}

ENABLE_GMAIL = os.getenv("ENABLE_GMAIL", "false").lower() == "true"
ENABLE_CALENDAR = os.getenv("ENABLE_CALENDAR", "false").lower() == "true"
ENABLE_SOCIAL = os.getenv("ENABLE_SOCIAL", "false").lower() == "true"
ENABLE_IMAGES = os.getenv("ENABLE_IMAGES", "false").lower() == "true"
ENABLE_WHATSAPP = os.getenv("ENABLE_WHATSAPP", "false").lower() == "true"

logger = logging.getLogger("app")
logging.basicConfig(level=logging.DEBUG if DEBUG else logging.INFO, format="%(message)s")
if LOG_FILE:
    file_handler = logging.FileHandler(LOG_FILE, encoding="utf-8")
    file_handler.setFormatter(logging.Formatter("%(message)s"))
    logger.addHandler(file_handler)


def log_event(event: str, **fields: Any) -> None:
    payload = {
        "ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "event": event,
        **fields,
    }
    logger.info(json.dumps(payload, ensure_ascii=True))


class ChatRequest(BaseModel):
    prompt: constr(min_length=1, max_length=MAX_PROMPT_CHARS) = Field(..., description="User prompt")


class ChatResponse(BaseModel):
    reply: str
    model: str
    provider: str


class ImageRequest(BaseModel):
    prompt: constr(min_length=1, max_length=MAX_PROMPT_CHARS)


class SocialPostRequest(BaseModel):
    text: constr(min_length=1, max_length=2000)
    platform: constr(min_length=2, max_length=50)


app = FastAPI(title=APP_NAME)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS or ["*"],
    allow_credentials=True,
    allow_methods=["POST", "GET", "OPTIONS"],
    allow_headers=["*"]
)


def is_allowed_telegram_chat(chat_type: str, user_id: int | None) -> bool:
    if TELEGRAM_ALLOWED_CHATS and chat_type.lower() not in TELEGRAM_ALLOWED_CHATS:
        return False
    if TELEGRAM_ALLOWED_USER_IDS and user_id is not None and user_id not in TELEGRAM_ALLOWED_USER_IDS:
        return False
    return True


async def telegram_send_message(chat_id: int, text: str) -> None:
    if not TELEGRAM_BOT_TOKEN:
        return
    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    payload = {"chat_id": chat_id, "text": text}
    async with httpx.AsyncClient(timeout=20) as client:
        await client.post(url, json=payload)


async def telegram_poll_loop() -> None:
    if not TELEGRAM_BOT_TOKEN:
        log_event("telegram_error", error="TELEGRAM_BOT_TOKEN not configured")
        return

    offset = 0
    while True:
        try:
            url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/getUpdates"
            params = {"timeout": TELEGRAM_POLL_TIMEOUT, "offset": offset}
            async with httpx.AsyncClient(timeout=TELEGRAM_POLL_TIMEOUT + 5) as client:
                r = await client.get(url, params=params)

            if r.status_code >= 400:
                log_event("telegram_error", status=r.status_code, body=r.text[:300])
                await asyncio.sleep(TELEGRAM_POLL_INTERVAL)
                continue

            data = r.json()
            updates = data.get("result", [])
            for update in updates:
                offset = max(offset, update.get("update_id", 0) + 1)
                message = update.get("message") or update.get("edited_message")
                if not message:
                    continue
                text = (message.get("text") or "").strip()
                if not text:
                    continue
                chat = message.get("chat", {})
                chat_id = chat.get("id")
                chat_type = chat.get("type", "private")
                user_id = (message.get("from") or {}).get("id")

                if not is_allowed_telegram_chat(chat_type, user_id):
                    continue

                if len(text) > MAX_PROMPT_CHARS:
                    await telegram_send_message(chat_id, "Mensaje demasiado largo.")
                    continue

                try:
                    reply = await route_prompt(text)
                    await telegram_send_message(chat_id, reply)
                except Exception:
                    await telegram_send_message(chat_id, "Error procesando tu solicitud.")

            await asyncio.sleep(TELEGRAM_POLL_INTERVAL)
        except Exception as exc:
            log_event("telegram_exception", error=str(exc))
            await asyncio.sleep(TELEGRAM_POLL_INTERVAL)


@app.middleware("http")
async def request_size_limit(request: Request, call_next):
    content_length = request.headers.get("content-length")
    if content_length and int(content_length) > MAX_BODY_BYTES:
        return JSONResponse(status_code=413, content={"error": "Request too large"})

    body = await request.body()
    if len(body) > MAX_BODY_BYTES:
        return JSONResponse(status_code=413, content={"error": "Request too large"})

    request._body = body
    return await call_next(request)


@app.middleware("http")
async def access_log(request: Request, call_next):
    start = time.perf_counter()
    response = await call_next(request)
    duration_ms = round((time.perf_counter() - start) * 1000, 2)
    log_event(
        "request",
        method=request.method,
        path=request.url.path,
        status=response.status_code,
        duration_ms=duration_ms,
        client=request.client.host if request.client else None,
    )
    return response


async def call_anthropic(prompt: str) -> str:
    if not API_KEY:
        raise HTTPException(status_code=500, detail="API_KEY not configured")

    url = "https://api.anthropic.com/v1/messages"
    headers = {
        "x-api-key": API_KEY,
        "anthropic-version": "2023-06-01",
        "content-type": "application/json",
    }
    payload: Dict[str, Any] = {
        "model": MODEL_NAME,
        "max_tokens": 1024,
        "messages": [{"role": "user", "content": prompt}],
    }
    if SYSTEM_PROMPT:
        payload["system"] = SYSTEM_PROMPT

    async with httpx.AsyncClient(timeout=30) as client:
        r = await client.post(url, headers=headers, json=payload)

    if r.status_code >= 400:
        log_event("upstream_error", provider="anthropic", status=r.status_code, body=r.text[:500])
        raise HTTPException(status_code=502, detail="Upstream provider error")

    data = r.json()
    content = data.get("content", [])
    if not content:
        raise HTTPException(status_code=502, detail="Empty response from provider")

    return "".join(part.get("text", "") for part in content if part.get("type") == "text")


async def call_openai_compatible(prompt: str) -> str:
    if not API_KEY:
        raise HTTPException(status_code=500, detail="API_KEY not configured")

    url = f"{API_BASE_URL.rstrip('/')}/chat/completions"
    headers = {
        "authorization": f"Bearer {API_KEY}",
        "content-type": "application/json",
    }
    messages = []
    if SYSTEM_PROMPT:
        messages.append({"role": "system", "content": SYSTEM_PROMPT})
    messages.append({"role": "user", "content": prompt})

    payload = {
        "model": MODEL_NAME,
        "messages": messages,
        "temperature": 0.2,
    }

    async with httpx.AsyncClient(timeout=30) as client:
        r = await client.post(url, headers=headers, json=payload)

    if r.status_code >= 400:
        log_event("upstream_error", provider="openai", status=r.status_code, body=r.text[:500])
        raise HTTPException(status_code=502, detail="Upstream provider error")

    data = r.json()
    choices = data.get("choices", [])
    if not choices:
        raise HTTPException(status_code=502, detail="Empty response from provider")

    return choices[0].get("message", {}).get("content", "")


async def call_gemini(prompt: str) -> str:
    if not GEMINI_API_KEY:
        raise HTTPException(status_code=500, detail="GEMINI_API_KEY not configured")

    url = (
        "https://generativelanguage.googleapis.com/v1beta/"
        f"models/{MODEL_NAME}:generateContent"
    )
    headers = {
        "x-goog-api-key": GEMINI_API_KEY,
        "content-type": "application/json",
    }
    payload: Dict[str, Any] = {
        "contents": [{"role": "user", "parts": [{"text": prompt}]}],
    }
    if SYSTEM_PROMPT:
        payload["system_instruction"] = {"parts": [{"text": SYSTEM_PROMPT}]}

    async with httpx.AsyncClient(timeout=30) as client:
        r = await client.post(url, headers=headers, json=payload)

    if r.status_code >= 400:
        log_event("upstream_error", provider="gemini", status=r.status_code, body=r.text[:500])
        raise HTTPException(status_code=502, detail="Upstream provider error")

    data = r.json()
    candidates = data.get("candidates", [])
    if not candidates:
        raise HTTPException(status_code=502, detail="Empty response from provider")

    parts = candidates[0].get("content", {}).get("parts", [])
    if not parts:
        raise HTTPException(status_code=502, detail="Empty response from provider")

    return "".join(part.get("text", "") for part in parts if part.get("text"))


async def route_prompt(prompt: str) -> str:
    provider = PROVIDER
    if provider in ("anthropic", "claude"):
        return await call_anthropic(prompt)
    if provider in ("openai", "openai-compatible"):
        return await call_openai_compatible(prompt)
    if provider in ("gemini", "google"):
        return await call_gemini(prompt)
    raise HTTPException(status_code=400, detail="Proveedor no soportado")


@app.get("/health")
async def health():
    return {"status": "ok"}


@app.get("/actions")
async def actions():
    return {
        "gmail": ENABLE_GMAIL,
        "calendar": ENABLE_CALENDAR,
        "social": ENABLE_SOCIAL,
        "images": ENABLE_IMAGES,
        "whatsapp": ENABLE_WHATSAPP,
        "telegram": TELEGRAM_ENABLED,
    }


@app.post("/chat", response_model=ChatResponse)
async def chat(req: ChatRequest):
    prompt = req.prompt.strip()
    if not prompt:
        raise HTTPException(status_code=400, detail="Prompt vacío")

    reply = await route_prompt(prompt)
    return ChatResponse(reply=reply, model=MODEL_NAME, provider=PROVIDER)


@app.post("/image/generate")
async def image_generate(req: ImageRequest):
    if not ENABLE_IMAGES:
        raise HTTPException(status_code=403, detail="Image generation disabled")
    raise HTTPException(status_code=501, detail="Image generation not configured")


@app.get("/gmail/read")
async def gmail_read():
    if not ENABLE_GMAIL:
        raise HTTPException(status_code=403, detail="Gmail integration disabled")
    raise HTTPException(status_code=501, detail="Gmail integration not configured")


@app.get("/calendar/events")
async def calendar_events():
    if not ENABLE_CALENDAR:
        raise HTTPException(status_code=403, detail="Calendar integration disabled")
    raise HTTPException(status_code=501, detail="Calendar integration not configured")


@app.post("/social/post")
async def social_post(req: SocialPostRequest):
    if not ENABLE_SOCIAL:
        raise HTTPException(status_code=403, detail="Social integration disabled")
    raise HTTPException(status_code=501, detail="Social integration not configured")


app.mount("/", StaticFiles(directory="app/static", html=True), name="static")


@app.exception_handler(Exception)
async def unhandled_exception_handler(_request: Request, exc: Exception):
    log_event("unhandled_exception", error=str(exc))
    return JSONResponse(status_code=500, content={"error": "Internal server error"})


@app.on_event("startup")
async def startup_event():
    if TELEGRAM_ENABLED:
        asyncio.create_task(telegram_poll_loop())


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=int(os.getenv("PORT", "8000")),
        reload=DEBUG,
    )
