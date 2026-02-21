from __future__ import annotations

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
PROVIDER = os.getenv("MODEL_PROVIDER", "anthropic").lower()
MODEL_NAME = os.getenv("MODEL_NAME", "claude-3-5-sonnet-2024-10-22")
API_KEY = os.getenv("API_KEY", "")
API_BASE_URL = os.getenv("API_BASE_URL", "https://api.openai.com/v1")
SYSTEM_PROMPT = os.getenv("SYSTEM_PROMPT", "")
MAX_PROMPT_CHARS = int(os.getenv("MAX_PROMPT_CHARS", "8000"))
MAX_BODY_BYTES = int(os.getenv("MAX_BODY_BYTES", "32768"))
DEBUG = os.getenv("DEBUG", "false").lower() == "true"
CORS_ORIGINS = [o.strip() for o in os.getenv("CORS_ORIGINS", "http://localhost:8000").split(",") if o.strip()]
LOG_FILE = os.getenv("LOG_FILE", "").strip()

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


app = FastAPI(title=APP_NAME)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS or ["*"],
    allow_credentials=True,
    allow_methods=["POST", "GET", "OPTIONS"],
    allow_headers=["*"]
)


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


@app.get("/health")
async def health():
    return {"status": "ok"}


@app.post("/chat", response_model=ChatResponse)
async def chat(req: ChatRequest):
    prompt = req.prompt.strip()
    if not prompt:
        raise HTTPException(status_code=400, detail="Prompt vacío")

    provider = PROVIDER
    if provider in ("anthropic", "claude"):
        reply = await call_anthropic(prompt)
    elif provider in ("openai", "openai-compatible"):
        reply = await call_openai_compatible(prompt)
    else:
        raise HTTPException(status_code=400, detail="Proveedor no soportado")

    return ChatResponse(reply=reply, model=MODEL_NAME, provider=provider)


app.mount("/", StaticFiles(directory="app/static", html=True), name="static")


@app.exception_handler(Exception)
async def unhandled_exception_handler(_request: Request, exc: Exception):
    log_event("unhandled_exception", error=str(exc))
    return JSONResponse(status_code=500, content={"error": "Internal server error"})


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=int(os.getenv("PORT", "8000")),
        reload=DEBUG,
    )
