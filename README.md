# OPENCLAW DOCKER

---

## Descripcion

**OpenClaw Docker** es un chatbot web tipo Claude/MoltBot, listo para producción local, con backend en FastAPI y frontend HTML+JS. Permite enviar prompts desde el navegador y recibe respuestas del modelo configurado (Claude o API compatible OpenAI).

Incluye la identidad de OpenClaw:

- The AI that actually does things.
- Clears your inbox, sends emails, manages your calendar, checks you in for flights.
- All from WhatsApp, Telegram, or any chat app you already use.
- New OpenClaw partners with VirusTotal for skill security.

---

## Características

- ✅ Backend Python con FastAPI + Uvicorn
- ✅ Endpoint `POST /chat` con validación
- ✅ Frontend web tipo ChatGPT
- ✅ Integración Claude o API compatible OpenAI
- ✅ Logs estructurados JSON
- ✅ `.env` para configuración segura
- ✅ Healthcheck en el contenedor
- ✅ Límite de tamaño de request
- ✅ CORS configurable
- ✅ Dockerfile optimizado (multi-stage)
- ✅ `docker-compose.yml` listo
- ✅ Modo debug + auto-reload

---

## Arquitectura del Sistema

```
┌────────────────────────────────────────────────────────────────────────────┐
│                            OPENCLAW DOCKER                                │
├────────────────────────────────────────────────────────────────────────────┤
│                                                                            │
│  ┌───────────────────────────┐    HTTP/REST    ┌────────────────────────┐  │
│  │  Frontend HTML + JS        │ ─────────────▶ │   FastAPI / Uvicorn     │  │
│  │  Chat UI en navegador      │                │   POST /chat, /health   │  │
│  └───────────────────────────┘                └──────────────┬─────────┘  │
│                                                              │            │
│                                                              ▼            │
│                                                   ┌────────────────────┐  │
│                                                   │  Provider LLM       │  │
│                                                   │  Claude / OpenAI    │  │
│                                                   └────────────────────┘  │
│                                                                            │
└────────────────────────────────────────────────────────────────────────────┘
```

---

## Stack Tecnologico

| Componente | Version | Descripcion |
|------------|---------|-------------|
| Python | 3.11 | Backend |
| FastAPI | 0.115.6 | Framework API |
| Uvicorn | 0.30.6 | Servidor ASGI |
| httpx | 0.27.2 | Cliente HTTP |
| Docker | 24+ | Contenedores |

---

## Estructura del Proyecto

```
OPENCLAW-DOCKER/
│
├── app/
│   ├── main.py
│   └── static/
│       └── index.html
│
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
├── .env.example
└── README.md
```

---

## Requisitos Previos

- Docker Desktop instalado
- Docker Compose v2
- API Key válida (Claude u OpenAI compatible)

---

## Instalacion

### 1. Clonar el repositorio
```bash
git clone https://github.com/ieharo1/OPENCLAW-DOCKER.git
cd OPENCLAW-DOCKER
```

### 2. Configurar variables
```bash
copy .env.example .env
```
Edita `.env` y coloca tu `API_KEY`.

### 3. Construir imagen
```bash
docker compose build
```

### 4. Levantar contenedor
```bash
docker compose up
```

### 5. Acceder desde navegador
```
http://localhost:8000
```

---

## Uso del Endpoint

### Probar con curl
```bash
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d "{\"prompt\": \"Hola, OpenClaw\"}"
```

---

## Modo Desarrollo

Para auto-reload en desarrollo:

1. En `.env` cambia `DEBUG=true`
1. Agrega este volumen en `docker-compose.yml`:

```bash
services:
  openclaw:
    volumes:
      - ./app:/app/app
```

---

## Variables de Entorno

| Variable | Descripcion | Ejemplo |
|----------|-------------|---------|
| `API_KEY` | Clave del proveedor | `sk-...` |
| `MODEL_PROVIDER` | `anthropic` u `openai` | `anthropic` |
| `MODEL_NAME` | Modelo a usar | `claude-3-5-sonnet-2024-10-22` |
| `API_BASE_URL` | Base URL OpenAI compatible | `https://api.openai.com/v1` |
| `SYSTEM_PROMPT` | Prompt del sistema | `You are OpenClaw...` |
| `PORT` | Puerto expuesto | `8000` |
| `DEBUG` | Modo debug | `true` / `false` |
| `CORS_ORIGINS` | Orígenes permitidos | `http://localhost:8000` |
| `MAX_PROMPT_CHARS` | Máximo de caracteres | `8000` |
| `MAX_BODY_BYTES` | Máximo de bytes | `32768` |
| `LOG_FILE` | Archivo de logs (opcional) | `/var/log/openclaw/app.log` |

---

## Flujo de Peticion

1. El usuario envía un prompt desde el navegador
2. Frontend hace `POST /chat`
3. FastAPI valida input y tamaño
4. El backend consulta al proveedor LLM
5. Retorna la respuesta al navegador

---

## Desarrollado por Isaac Esteban Haro Torres

**Ingeniero en Sistemas · Full Stack Developer · Automatizacion · Data**

- Email: zackharo1@gmail.com
- WhatsApp: 098805517
- GitHub: https://github.com/ieharo1
- Portafolio: https://ieharo1.github.io/portafolio-isaac.haro/

---

## Licencia

© 2026 Isaac Esteban Haro Torres - Todos los derechos reservados.
