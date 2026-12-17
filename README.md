# ResearchPilot

> Ask anything, get a cited research brief. ResearchPilot recruits a panel of AI analyst personas, has each one interview a web-grounded expert in parallel, and synthesizes the findings into a sourced Markdown report.

[![Python](https://img.shields.io/badge/Python-3.12+-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-Backend-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![LangGraph](https://img.shields.io/badge/LangGraph-Orchestration-1C3C3C)](https://www.langchain.com/langgraph)
[![Next.js](https://img.shields.io/badge/Next.js-Frontend-000000?logo=nextdotjs&logoColor=white)](https://nextjs.org/)
[![Render](https://img.shields.io/badge/Backend-Render-46E3B7?logo=render&logoColor=white)](https://render.com/)
[![Vercel](https://img.shields.io/badge/Frontend-Vercel-000000?logo=vercel&logoColor=white)](https://vercel.com/)

---

## How it works

1. **Recruit a panel.** An LLM reads the topic and proposes distinct expert personas.
2. **Human checkpoint.** The graph pauses (`interrupt()`) so you can approve the panel or ask for changes.
3. **Parallel interviews.** One interview subgraph per analyst asks questions, searches the web with Tavily, and answers from the retrieved context.
4. **Synthesis.** The sections are merged into an introduction, insights, a conclusion, and a deduplicated source list.

While the interviews run, graph nodes emit progress events that the API streams to the browser over **Server-Sent Events**. The UI shows them on a live "research map" and in an activity feed.

## Repository layout

```text
ResearchPilot/
├── backend/                     FastAPI + LangGraph service  → deployed to Render
│   ├── app/
│   │   ├── main.py              FastAPI app factory (`app.main:app`)
│   │   ├── api/                 router, dependencies, routes (health, research)
│   │   ├── schemas/             HTTP request/response models
│   │   ├── services/            ResearchService (jobs, streaming, cancel, TTL), report store
│   │   ├── graph/               LangGraph: models, state, prompts, nodes, edges, tools, events
│   │   │   └── workflows/       compiled graphs: analysts, interview, research
│   │   └── core/                settings, Neon Auth token verification, LLM factory, logging
│   ├── tests/                   API tests against the real graph with a fake LLM
│   ├── Dockerfile               production image (uv, non-root, single worker)
│   ├── langgraph.json           LangGraph Studio registration
│   └── pyproject.toml / uv.lock
├── frontend/                    Next.js 16 App Router UI     → deployed to Vercel
│   ├── app/                     layout, page, /login, /auth/callback, global styles, icon
│   ├── proxy.ts                 redirects signed-out visitors to /login (Neon Auth)
│   ├── components/
│   │   ├── auth/                auth provider, login form (email + Google), user menu
│   │   ├── layout/              header, background, theme, providers
│   │   ├── landing/             hero, composer, how-it-works
│   │   ├── research/            review, mission control, constellation, report, history
│   │   └── ui/                  primitives (button, segmented, spotlight card…)
│   ├── hooks/                   useResearchJob (SSE + polling), useBackendHealth, …
│   └── lib/                     typed API client, Neon Auth client, history, utils
├── db/migrations/               `reports` table
├── render.yaml                  Render Blueprint for the backend
├── run.py                       local helper: start backend + frontend together
└── .github/workflows/ci.yml     lint, type-check, test, build
```

## UI highlights

- An aurora background with a cursor spotlight, glass surfaces, and dark and light themes.
- A composer with a spinning glow border, a typewriter placeholder, sliding segmented controls, and a live cost estimate.
- Analyst cards that tilt in 3D, with gradient avatars that keep the same color everywhere a persona appears.
- **Mission control**: a live SVG constellation in which data packets fly to the core on every event, sources orbit each analyst as satellites, and progress rings fill up. It sits alongside a streaming activity feed with favicons and animated counters.
- A report view with a reading-progress bar, a scroll-spy table of contents, a confetti finish, a sources gallery, and copy, `.md` download, and print-to-PDF actions.
- Sign-in with email/password or Google (Neon Auth), and a per-account report history that follows you across devices.
- Graceful handling of Render cold starts: a "waking server" state with automatic retries.
- Honors `prefers-reduced-motion`.

---

## Local development

**Prerequisites:** Python 3.12+, [uv](https://docs.astral.sh/uv/), Node.js 20.9+, a [Groq](https://console.groq.com/) API key, a [Tavily](https://tavily.com/) API key, and a [Neon](https://neon.com/) project with Auth enabled (see [Authentication and history](#authentication-and-history)).

```bash
# 1. Backend
cd backend
cp .env.example .env          # add GROQ_API_KEY, TAVILY_API_KEY, DATABASE_URL, NEON_AUTH_BASE_URL
uv sync
uv run uvicorn app.main:app --reload --port 8000   # or: uv run python -m app

# 2. Frontend (second terminal)
cd frontend
cp .env.local.example .env.local   # add NEON_AUTH_BASE_URL and NEON_AUTH_COOKIE_SECRET
npm install
npm run dev                   # http://localhost:3000
```

To start both at once from the repo root, run `python run.py` (add `--backend-only` or `--frontend-only` to start one). It only needs `uv` and `npm` on your PATH.

| Task | Command |
|---|---|
| Backend tests | `cd backend && uv run pytest` |
| Backend lint / format | `uv run ruff check . && uv run ruff format .` |
| Frontend lint / types / build | `cd frontend && npm run lint && npm run typecheck && npm run build` |
| LangGraph Studio | `cd backend && uv run langgraph dev` |
| API docs (dev only) | <http://localhost:8000/docs> |

---

## Authentication and history

Users sign in with **Neon Auth** (Neon's hosted Better Auth), using email and password or **Google**. Every research run belongs to the account that started it, and each finished report is saved to that user's history.

```text
browser ──▶ Next.js /api/auth proxy ──▶ Neon Auth      # session cookie on the app's own domain
   │  Authorization: Bearer <Neon Auth JWT>
   ▼
FastAPI ── verifies the JWT against Neon Auth's JWKS
   │       scopes every job and report to the token's user id
   └── reads and writes public.reports in Neon Postgres
```

### Neon setup

1. Create a Neon project and enable **Auth** on its branch (Managed Better Auth).
2. **Create the table.** In the Neon SQL Editor, run [`db/migrations/0001_reports.sql`](db/migrations/0001_reports.sql).
3. **Settings:**
   - Frontend: `NEON_AUTH_BASE_URL` (the Auth URL) and `NEON_AUTH_COOKIE_SECRET` (32+ random characters). Both are server-only.
   - Backend: `NEON_AUTH_BASE_URL` and `DATABASE_URL` (the pooled connection string).
4. **Trusted domains** (Auth → Configuration → Domains): add your production URL. Localhost is allowed by default.
5. **Google sign-in** works with Neon's shared development credentials. For production, create an OAuth client in Google Cloud Console with `<NEON_AUTH_BASE_URL>/callback/google` as the redirect URI, and paste its ID and secret into Neon under Auth → OAuth providers → Google.
6. **Email sign-up** works out of the box.

---

## Deployment

Deploy the **backend first**, because the frontend needs its URL.

### Backend on Render

1. Push this repo to GitHub.
2. In Render, choose **New → Blueprint** and select the repo. Render reads [`render.yaml`](render.yaml), which builds `backend/Dockerfile` and health-checks `/api/health`.
3. When prompted, set the secrets:
   - `GROQ_API_KEY`, `TAVILY_API_KEY`
   - `DATABASE_URL`, `NEON_AUTH_BASE_URL`
   - `CORS_ORIGINS`: your Vercel URL, e.g. `https://researchpilot.vercel.app` (comma-separated for several; no trailing slash)
   - `CORS_ORIGIN_REGEX` (optional): to allow preview deploys, e.g. `https://researchpilot-[a-z0-9-]+\.vercel\.app`. Leave it empty otherwise.
4. Once the service is live, check `https://<your-service>.onrender.com/api/health`.

To set up the service by hand instead: create a Web Service, set the root directory to `backend`, the runtime to Docker, and the health check path to `/api/health`, then add the same environment variables.

> **Run exactly one instance and one worker.** Jobs and graph checkpoints live in process memory. On the free plan the service sleeps when idle; the UI shows "Waking server" and retries until it answers (about a minute).

### Frontend on Vercel

1. In Vercel, choose **Add New → Project** and import the repo.
2. Set the **Root Directory** to `frontend`. The framework (Next.js) is detected automatically.
3. Add environment variables: `NEXT_PUBLIC_API_URL=https://<your-service>.onrender.com` (no trailing slash), `NEON_AUTH_BASE_URL`, and `NEON_AUTH_COOKIE_SECRET`.
4. Deploy. If your final Vercel domain differs from what you put in `CORS_ORIGINS`, update it on Render.

`NEXT_PUBLIC_*` values are baked in at build time, so redeploy the frontend after changing them.

---

## API

Every `/api/research` and `/api/reports` endpoint requires `Authorization: Bearer <Neon Auth JWT>`. The stream endpoint also accepts `?access_token=`, because `EventSource` cannot send headers. A job or report owned by another user returns `404`.

| Method | Path | Purpose |
|---|---|---|
| `GET` | `/api/health` | Status, missing keys, model, active jobs |
| `POST` | `/api/research` | Start a job `{topic, max_analysts 1–6, max_num_turns 1–4}` |
| `GET` | `/api/research/{id}` | Full job snapshot (analysts, progress, activity, sources, report) |
| `GET` | `/api/research/{id}/stream` | SSE: a `job` event per change (activity is incremental), plus `end` |
| `POST` | `/api/research/{id}/resume` | `{feedback: null}` approves the panel; text regenerates it |
| `POST` | `/api/research/{id}/cancel` | Stop a run |
| `GET` | `/api/reports` | The signed-in user's finished reports, newest first (no report bodies) |
| `GET` | `/api/reports/{id}` | One saved report, with its body |
| `DELETE` | `/api/reports/{id}` | Delete a saved report |

Statuses: `queued → generating_analysts → awaiting_feedback → researching → writing_report → completed`, or `failed` / `cancelled`.

## Configuration (backend)

| Variable | Default | Purpose |
|---|---|---|
| `GROQ_API_KEY`, `TAVILY_API_KEY` | none (required) | Provider credentials |
| `NEON_AUTH_BASE_URL` | none (required) | Neon Auth URL; the JWT issuer, audience and JWKS are derived from it |
| `NEON_AUTH_JWKS_URL` | derived | Override for the JWKS URL |
| `DATABASE_URL` | none (required) | Neon pooled connection string; stores reports in `public.reports` |
| `GROQ_MODEL` | `openai/gpt-oss-120b` | Chat model |
| `GROQ_TEMPERATURE` | `0` | Sampling temperature |
| `GROQ_MAX_RETRIES` | `6` | Retries with `retry-after` back-off (helps with tokens-per-minute limits) |
| `TAVILY_MAX_RESULTS` | `3` | Results per search |
| `GRAPH_MAX_CONCURRENCY` | `3` | Max graph tasks in flight per job |
| `ENVIRONMENT` | `development` | `production` hides `/docs` and `/openapi.json` |
| `CORS_ORIGINS` / `CORS_ORIGIN_REGEX` | localhost:3000 | Allowed browser origins |
| `MAX_ACTIVE_JOBS` | `4` | Concurrent running jobs before `429` |
| `JOB_TTL_MINUTES` | `180` | How long idle jobs are kept in memory |
| `LANGSMITH_*` | unset | Optional tracing |

## Limitations

- In-flight job state is in memory, so a restart or redeploy drops running jobs. Finished reports are safe in each user's history in Neon. For durability of running jobs, swap `InMemorySaver` for a Postgres checkpointer.
- Sign-in is required, but any account can still spend your Groq and Tavily credits; `MAX_ACTIVE_JOBS` caps concurrent runs, not per-user usage. Add per-user rate limits (or turn off sign-ups in Neon Auth) before sharing widely.
- On Groq's free tier, large panels at high depth can still hit tokens-per-minute limits. The API retries with back-off and reports a clear error if it still fails.
- Output is AI-generated. Verify sources before relying on it.
