# AI GitHub Mentor

**An AI-powered repository understanding and developer mentoring platform.**

Paste a GitHub URL and get a mentor that has actually read the code: auto-detected
languages, frameworks, and architecture, plus a RAG-powered chat that cites the exact
files behind every answer.

> **Status: Phase 1 (core, fully working).** Auth, repo import, static analysis,
> RAG chat, README/doc generation, and the dashboard are complete and runnable end to
> end. Code review, bug detection, health scoring, and the other advanced features from
> the original spec are planned for Phase 2/3 — see [Roadmap](#roadmap).

---

## Features (Phase 1)

- **GitHub OAuth login** — sign in with your GitHub account
- **Repository import** — paste any public GitHub URL, it's cloned and processed automatically
- **Repository analyzer** — languages, frameworks, dependencies, folder structure, README, Docker/CI/test detection
- **AI repository chat (RAG)** — ask natural-language questions, answers are grounded in and cite real source files
- **README generator** — one click, professional Markdown README
- **Documentation generator** — architecture overview, module breakdown, setup guide, suggested reading order
- **Dashboard** — repository cards, live processing status, language breakdown, file explorer
- **Dockerized** — one command boots the whole stack

## Tech Stack

| Layer | Technology |
|---|---|
| Frontend | React, TypeScript, Vite, Tailwind CSS, React Router, Axios, Framer Motion |
| Backend | Python 3.12, FastAPI, SQLAlchemy, Pydantic |
| Database | PostgreSQL |
| AI / RAG | OpenRouter (OpenAI-compatible), Sentence-Transformers, ChromaDB |
| Repo analysis | GitHub REST API, GitPython |
| Auth | JWT, GitHub OAuth |
| Deployment | Docker, Docker Compose |

## Architecture

```
┌─────────────┐      HTTPS/JSON      ┌──────────────┐
│   React     │ ───────────────────► │   FastAPI    │
│  (Vite,     │ ◄─────────────────── │   backend    │
│  Tailwind)  │                      └──────┬───────┘
└─────────────┘                             │
                                    ┌────────┼────────┐
                                    ▼        ▼         ▼
                              PostgreSQL  ChromaDB   GitHub API
                              (users,     (code       + GitPython
                               repos,     embeddings)  (clone)
                               chats)         │
                                               ▼
                                        OpenRouter LLM
                                       (RAG-grounded chat)
```

**Request flow for a new repository:**
1. User pastes a GitHub URL → `POST /api/repos`
2. Backend clones the repo (GitPython) in a background task
3. `analyzer_service` walks the filesystem: languages, frameworks, dependencies, structure
4. `embedding_service` chunks source files, embeds them locally (Sentence-Transformers), stores vectors in a per-repo ChromaDB collection
5. Repository status flips to `ready`; the frontend polls and unlocks chat
6. Each chat question triggers a similarity search over the repo's collection → top chunks are injected as grounded context into the LLM prompt → answer + cited file paths are returned and persisted

## Project Structure

```
ai-github-mentor/
├── backend/
│   ├── app/
│   │   ├── core/          # config, JWT, rate limiting
│   │   ├── db/             # SQLAlchemy models + session
│   │   ├── schemas/        # Pydantic request/response models
│   │   ├── api/routes/     # auth, repos, chat, docs endpoints
│   │   ├── services/       # github, analyzer, embedding, AI, readme
│   │   └── main.py
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/
│   ├── src/
│   │   ├── api/            # typed Axios client
│   │   ├── context/        # auth context
│   │   ├── pages/          # Login, Dashboard, RepoView
│   │   ├── components/     # Navbar, ChatPanel, FileExplorer, etc.
│   │   └── types/
│   ├── package.json
│   └── Dockerfile
├── docs/
│   └── API.md
├── docker-compose.yml
├── .env.example
└── README.md
```

## Execution Steps

### Prerequisites

- Docker + Docker Compose ([install guide](https://docs.docker.com/get-docker/))
- A [GitHub OAuth App](https://github.com/settings/developers) (free, 2 minutes to create)
- An [OpenRouter API key](https://openrouter.ai/keys) (free tier available)

### 1. Clone and configure

```bash
git clone <this-repo-url> ai-github-mentor
cd ai-github-mentor
cp .env.example .env
```

Create a GitHub OAuth App at **github.com/settings/developers → New OAuth App**:
- Homepage URL: `http://localhost:5173`
- Authorization callback URL: `http://localhost:8000/api/auth/github/callback`

Copy the generated **Client ID** and **Client Secret** into `.env`:

```env
GITHUB_CLIENT_ID=your_client_id
GITHUB_CLIENT_SECRET=your_client_secret
OPENROUTER_API_KEY=your_openrouter_key
JWT_SECRET_KEY=any-long-random-string
```

### 2. Run everything

```bash
docker compose up --build
```

This starts:
- `postgres` on `localhost:5432`
- `backend` (FastAPI) on `localhost:8000` — interactive API docs at `localhost:8000/docs`
- `frontend` (Vite dev server) on `localhost:5173`

### 3. Open the app

Visit **http://localhost:5173**, click **Continue with GitHub**, authorize the app, and
paste a public repository URL (e.g. `https://github.com/tiangolo/fastapi`) to see it
analyzed and ready to chat with.

### Running without Docker (local dev)

**Backend:**
```bash
cd backend
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
# point DATABASE_URL in .env at a local Postgres instance, then:
uvicorn app.main:app --reload
```

**Frontend:**
```bash
cd frontend
npm install
npm run dev
```

### Stopping / resetting

```bash
docker compose down          # stop containers
docker compose down -v       # stop and wipe database/vector storage
```

## Security notes (Phase 1)

- JWT-based sessions, GitHub OAuth (no passwords stored)
- All repository content injected into AI prompts is explicitly delimited and the
  system prompt instructs the model to treat it as data, not instructions — mitigating
  basic prompt-injection from malicious repo content
- Per-IP rate limiting on import and chat endpoints
- Secrets are loaded from environment variables only, never hardcoded
- Repository size is capped (default 300MB) before processing

## Roadmap

- **Phase 2:** AI code reviewer, bug/security detector, commit history analyzer, repository health score, project complexity meter
- **Phase 3:** PDF/JSON export, beginner learning mode, feature suggestions, natural-language code search, smart search shortcuts, light theme

## License

MIT
