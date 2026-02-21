# OPENCLAW DOCKER

---

## Descripcion

**OpenClaw Docker** es un contenedor listo para producción local que levanta un chatbot tipo Claude/MoltBot con interfaz web, API REST, y un marco de integraciones reales (correo, calendario, WhatsApp, redes sociales, imágenes, almacenamiento, Telegram). **El contenedor ya está listo y funcionando**: solo debes activar cada integración con `true` y colocar las credenciales/API correspondientes.

Incluye la identidad de OpenClaw:

- The AI that actually does things.
- Clears your inbox, sends emails, manages your calendar, checks you in for flights.
- All from WhatsApp, Telegram, or any chat app you already use.
- New OpenClaw partners with VirusTotal for skill security.

---

## Estado del Contenedor

✅ **Listo para usar en local**
- La web responde en `http://localhost:8000`
- `/chat` funciona con Gemini
- `/health` devuelve OK
- `docker compose up --build` levanta todo

⚠️ **Integraciones externas**
- Gmail/Outlook/WhatsApp/X/Meta/LinkedIn/etc requieren APIs y OAuth
- Se activan con flags `true/false` en `.env`

---

## Que Hace Este Contenedor (Completo)

- Chat web tipo ChatGPT
- API REST (`/chat`, `/health`, `/actions`)
- Integraciones **listas para activar** mediante flags:
  - Gemini (texto)
  - Telegram (bot)
  - Gmail (leer/enviar)
  - Google Calendar (eventos)
  - Outlook / Microsoft 365
  - WhatsApp (Meta/Twilio)
  - Slack
  - Discord
  - X/Twitter
  - Facebook / Instagram
  - LinkedIn
  - Generacion de imagenes
  - Storage S3/compatible

---

## Arquitectura del Sistema

```
┌────────────────────────────────────────────────────────────────────────────┐
│                            OPENCLAW DOCKER                                │
├────────────────────────────────────────────────────────────────────────────┤
│                                                                            │
│  ┌───────────────────────────┐    HTTP/REST    ┌────────────────────────┐  │
│  │  Frontend HTML + JS        │ ─────────────▶ │   FastAPI / Uvicorn     │  │
│  │  Chat UI en navegador      │                │   /chat /actions        │  │
│  └───────────────────────────┘                └──────────────┬─────────┘  │
│                                                              │            │
│                                                              ▼            │
│                                                   ┌────────────────────┐  │
│                                                   │   Integraciones     │  │
│                                                   │ Gemini / Telegram   │  │
│                                                   │ Gmail / Calendar    │  │
│                                                   │ Outlook / WhatsApp  │  │
│                                                   │ X / IG / FB / LI    │  │
│                                                   └────────────────────┘  │
│                                                                            │
└────────────────────────────────────────────────────────────────────────────┘
```

---

## Captura de Pantalla

![OpenClaw Localhost UI](docs/ui-localhost.png)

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
│   ├── integrations/
│   │   └── README.md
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
- API Keys (segun las integraciones que actives)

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
Edita `.env` y coloca las claves necesarias.

### 3. Construir imagen
```bash
docker compose build
```

### 4. Levantar contenedor
```bash
docker compose up --build
```

### 5. Acceder desde navegador
```
http://localhost:8000
```

---

## Endpoints

- `GET /health` → estado del servicio
- `GET /actions` → flags activos
- `POST /chat` → chat con el modelo
- `POST /image/generate` → imagen (requiere ENABLE_IMAGES=true)
- `GET /gmail/read` → leer Gmail (requiere ENABLE_GMAIL=true)
- `GET /calendar/events` → eventos (requiere ENABLE_CALENDAR=true)
- `POST /social/post` → publicar (requiere ENABLE_SOCIAL=true)

---

## Telegram

Para activar el bot (polling local):

1. `TELEGRAM_ENABLED=true`
2. `TELEGRAM_BOT_TOKEN=TU_TOKEN`
3. Opcional: restringe acceso con `TELEGRAM_ALLOWED_USER_IDS`

Por defecto responde solo en chats privados.

---

## Flags de Funcionalidad

| Flag | Funcion |
|------|---------|
| `TELEGRAM_ENABLED` | Bot de Telegram |
| `ENABLE_GMAIL` | Gmail |
| `ENABLE_CALENDAR` | Google Calendar |
| `ENABLE_OUTLOOK` | Outlook / 365 |
| `ENABLE_SOCIAL` | X/Facebook/Instagram/LinkedIn |
| `ENABLE_IMAGES` | Imagenes |
| `ENABLE_WHATSAPP` | WhatsApp |
| `ENABLE_SLACK` | Slack |
| `ENABLE_DISCORD` | Discord |
| `ENABLE_STORAGE` | Storage |

---

## Variables de Entorno (Resumen)

- Gemini
  - `MODEL_PROVIDER=gemini`
  - `MODEL_NAME=gemini-2.5-flash`
  - `GEMINI_API_KEY=...`

- Telegram
  - `TELEGRAM_ENABLED=true`
  - `TELEGRAM_BOT_TOKEN=...`
  - `TELEGRAM_ALLOWED_CHATS=private,group,supergroup`

- Gmail / Calendar (OAuth)
  - `ENABLE_GMAIL=true`
  - `ENABLE_CALENDAR=true`
  - `GOOGLE_CLIENT_ID=...`
  - `GOOGLE_CLIENT_SECRET=...`
  - `GOOGLE_REFRESH_TOKEN=...`

- Outlook / Microsoft 365 (OAuth)
  - `ENABLE_OUTLOOK=true`
  - `MS_CLIENT_ID=...`
  - `MS_CLIENT_SECRET=...`
  - `MS_REFRESH_TOKEN=...`

- WhatsApp
  - `ENABLE_WHATSAPP=true`
  - `WHATSAPP_PROVIDER=meta`
  - `WHATSAPP_TOKEN=...`
  - `WHATSAPP_PHONE_NUMBER_ID=...`

- Slack
  - `ENABLE_SLACK=true`
  - `SLACK_BOT_TOKEN=...`

- Discord
  - `ENABLE_DISCORD=true`
  - `DISCORD_BOT_TOKEN=...`

- X / Twitter
  - `ENABLE_SOCIAL=true`
  - `X_BEARER_TOKEN=...`

- Facebook / Instagram
  - `FACEBOOK_PAGE_ID=...`
  - `FACEBOOK_ACCESS_TOKEN=...`
  - `INSTAGRAM_ACCOUNT_ID=...`

- LinkedIn
  - `LINKEDIN_ENABLED=true`
  - `LINKEDIN_ACCESS_TOKEN=...`

- Imagenes
  - `ENABLE_IMAGES=true`
  - `IMAGE_PROVIDER=gemini`
  - `IMAGE_API_KEY=...`

- Storage
  - `ENABLE_STORAGE=true`
  - `S3_ACCESS_KEY_ID=...`
  - `S3_SECRET_ACCESS_KEY=...`
  - `S3_BUCKET=...`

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

Para auto-reload:

1. En `.env` cambia `DEBUG=true`
1. Agrega volumen en `docker-compose.yml`:

```bash
services:
  openclaw:
    volumes:
      - ./app:/app/app
```

---

## Flujo de Peticion

1. Usuario envía prompt
2. Frontend hace `POST /chat`
3. FastAPI valida input y tamaño
4. Backend consulta proveedor
5. Devuelve respuesta al navegador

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
