# Agenclaw

Agenclaw is a web app that lets you launch and manage your own [OpenClaw](https://github.com/openclaw/openclaw) AI agent from a browser. Sign up, click a button, and you get a personal OpenClaw Gateway running in an isolated Docker container — ready to chat with and connect to Telegram, Discord, Slack, and other services.

Each user gets their own containerized Gateway with dedicated config, workspace, and credentials. The FastAPI backend handles all the Docker orchestration, and the Next.js frontend gives you a chat interface plus an integrations page for connecting messaging platforms.

This was built as a learning exercise to explore what's involved in hosting AI agents as a multi-tenant service.

## Tech Stack

**Client:**
- [Next.js](https://nextjs.org/) 16 (App Router, Turbopack)
- TypeScript
- [Tailwind CSS](https://tailwindcss.com/)
- [Clerk](https://clerk.com/) for authentication

**Server:**
- [FastAPI](https://fastapi.tiangolo.com/) (Python)
- [Docker SDK for Python](https://docker-py.readthedocs.io/) for container orchestration
- [Motor](https://motor.readthedocs.io/) (async MongoDB driver)
- [httpx](https://www.python-httpx.org/) for proxying requests to Gateway containers

**Infrastructure:**
- [OpenClaw](https://github.com/openclaw/openclaw) Gateway (one Docker container per user)
- MongoDB Atlas for user/gateway records
- Docker for container isolation

## Prerequisites

- [Node.js](https://nodejs.org/) 20 or later
- [Python](https://www.python.org/) 3.11 or later
- [uv](https://docs.astral.sh/uv/) (Python package manager)
- [Docker](https://www.docker.com/) (with WSL2 integration if on Windows)
- A [Clerk](https://clerk.com/) application (for auth)
- A MongoDB database (local or [Atlas](https://www.mongodb.com/atlas))
- A Google AI API key (for the LLM powering agents)

## Getting Started

### 1. Clone the repository

```bash
git clone https://github.com/clone45/agenclaw.git
cd agenclaw
```

### 2. Pull the OpenClaw Docker image

```bash
docker pull ghcr.io/openclaw/openclaw:latest
```

### 3. Set up the client

```bash
cd client
npm install
cp .env.example .env.local
```

Edit `.env.local` with your Clerk keys and MongoDB URI.

### 4. Set up the server

```bash
cd ../server
uv sync
cp .env.example .env
```

Edit `.env` with your MongoDB URI, Clerk keys, Google API key, and preferred data directory.

### 5. Start both servers

In separate terminals:

```bash
# Terminal 1 — FastAPI server
cd server
uv run uvicorn api:app --host 0.0.0.0 --port 8000

# Terminal 2 — Next.js client
cd client
npm run dev
```

Open [http://localhost:3000](http://localhost:3000) in your browser.

### 6. Launch an agent

Sign in, click **Launch Agent**, and start chatting. Head to **Integrations** to connect your agent to Telegram or other platforms.

## Project Structure

```
agenclaw/
├── client/                    # Next.js frontend
│   ├── src/
│   │   ├── app/
│   │   │   ├── (marketing)/   # Public pages (home, login, signup)
│   │   │   └── dashboard/     # Authenticated pages (chat, integrations)
│   │   ├── components/        # Shared React components
│   │   └── lib/               # Utilities (MongoDB client)
│   ├── .env.example
│   └── package.json
├── server/                    # FastAPI backend
│   ├── api.py                 # Main API (gateway lifecycle, chat proxy, channels)
│   ├── gateway_manager.py     # Docker container orchestration
│   ├── channels.py            # Channel integration definitions
│   ├── db.py                  # MongoDB connection and queries
│   ├── config.py              # Pydantic settings
│   ├── .env.example
│   └── pyproject.toml
└── README.md
```

## Architecture

```
Browser → Next.js (Clerk auth) → FastAPI → Docker container (OpenClaw Gateway) → LLM API
                                    ↓
                                 MongoDB (gateway records, user data)
```

- Each user gets an isolated OpenClaw Gateway in its own Docker container
- FastAPI provisions, starts, stops, and proxies requests to these containers
- The Gateway's OpenAI-compatible HTTP API (`/v1/chat/completions`) handles chat with SSE streaming
- Channel integrations (Telegram, etc.) are configured by writing to the Gateway's `openclaw.json` and restarting

## License

MIT
