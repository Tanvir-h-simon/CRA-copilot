# CRA Copilot

CRA Copilot helps a software company meet the vulnerability reporting duties of the EU Cyber Resilience Act (CRA). It reads the dependency list of each product, checks every package against public vulnerability databases, opens an incident as soon as an actively exploited vulnerability shows up in a product sold in the EU, and counts down the legal reporting deadlines. An AI agent answers questions about the company's products and about the regulation itself, and the same capabilities are available to other AI tools through an MCP server.

**Live demo:** [cra-copilot.onrender.com](https://cra-copilot.onrender.com). Click **Try the demo** to sign in. The free instance sleeps when idle, so the first load can take up to a minute.

![Overview page](docs/images/overview.png)

## The problem

The Cyber Resilience Act (Regulation (EU) 2024/2847) makes manufacturers of software and connected products responsible for the security of everything they ship, including third-party libraries. Since 11 September 2026, Article 14 requires a manufacturer that becomes aware of an actively exploited vulnerability in one of its products to report it:

| Report | Deadline |
| --- | --- |
| Early warning | 24 hours after becoming aware |
| Vulnerability notification | 72 hours after becoming aware |
| Final report | 14 days after a fix or mitigation is available |

For a small team this means knowing at all times which products contain which package versions, which of those versions are vulnerable, which of the vulnerabilities are being exploited right now, and how much time is left before each report is due. Doing that by hand with spreadsheets is slow, and a missed clock can mean a fine.

## What it does

- **Products and SBOMs.** Each product has a software bill of materials. A pinned `requirements.txt` can be uploaded as a file, and every `package==version` line becomes a component of the product.
- **Vulnerability scanning.** A scan sends all components to [OSV.dev](https://osv.dev) in one batch request, downloads the advisories it hasn't stored yet, and records a finding for every affected component, with severity, CVSS score, CWE and the first fixed version.
- **Exploited vulnerability detection.** Every scan checks the CVEs against the [CISA Known Exploited Vulnerabilities](https://www.cisa.gov/known-exploited-vulnerabilities-catalog) catalog, which is the strongest public signal that a vulnerability is exploited in the wild.
- **CRA incidents and deadlines.** When a product on the EU market has an open finding that is in KEV, an incident is opened automatically and the 24 hour and 72 hour deadlines are set. Recording that a fix is available sets the 14 day deadline. The API always returns the next report due, its deadline, the hours left and whether it is overdue.
- **AI agent.** A LangChain agent on Google Gemini answers questions such as "Which products are affected by CVE-2023-4863?" or "What must the early warning contain?". It uses tools that query the database and a retrieval tool over the official CRA text, and it cites the Article it used.
- **MCP server.** The read-only tools, two resources and a ready-made prompt are published over the Model Context Protocol, both over stdio and over HTTP, so assistants like Claude Desktop or Cursor can use the same data.
- **Web interface.** A dashboard with live countdowns, incident tracking, product risk overview, SBOM upload by drag and drop, finding triage and a chat with the agent. It has light and dark mode and four colour themes.

## Architecture

```mermaid
flowchart LR
    UI[Web UI] --> API
    MC[MCP clients] --> MCP[MCP server]
    MCP --> Tools
    subgraph API[FastAPI application]
        Auth
        Products
        Scanner
        Incidents
        Chat --> Agent[LangChain agent]
        Agent --> Tools[Agent tools]
        Knowledge[Knowledge / RAG]
    end
    Scanner --> OSV[(OSV.dev)]
    Scanner --> KEV[(CISA KEV)]
    Agent --> Gemini[(Google Gemini)]
    Knowledge --> Gemini
    API --> DB[(PostgreSQL + pgvector)]
```

The backend is one FastAPI application split into modules. Every module follows the same layers:

| Layer | Responsibility |
| --- | --- |
| `models.py` | SQLAlchemy tables |
| `schemas.py` | Pydantic request and response models with validation |
| `repositories.py` | Database queries only |
| `services.py` | Business rules; raises domain errors such as `NotFoundError` or `ConflictError` |
| `dependencies.py` | FastAPI dependencies, for example loading a product from the path or returning 404 |
| `controllers.py` | HTTP routes; no logic beyond calling a service |

Errors are raised as typed exceptions in the services and turned into JSON responses in one place (`app/core/error_handlers.py`), so clients never see stack traces or raw SQL. All database access is asynchronous (SQLAlchemy 2 with asyncpg). Alembic and the vector store use the synchronous psycopg driver on the same database.

### How a scan works

1. Load the product's components.
2. Query OSV.dev with all `(package, version)` pairs in a single batch request.
3. Download full advisories only for vulnerabilities that are not in the database yet, up to ten requests in parallel.
4. Download the CISA KEV catalog (cached for 12 hours) and flag every vulnerability whose CVE is in it. The flag is refreshed on every scan because the catalog changes daily.
5. Store vulnerabilities and findings. A CVE that OSV reports twice for the same package (GitHub and PyPI advisories) is counted once.
6. If the product is sold in the EU, open an incident for every open KEV finding that doesn't have one.
7. Commit everything in one transaction.

### How the agent works

The agent is built with LangChain's `create_agent`. On each question the model decides which tools to call, reads their JSON results and writes the answer. The system prompt tells it to answer only from tool results, to repeat deadlines exactly as the tools report them instead of calculating them, and to cite the CRA Article for legal answers.

| Tool | What it returns |
| --- | --- |
| `list_products` | Products with slug, version and EU market status |
| `find_affected_products` | Every product and package affected by a CVE, with the fixed version and KEV status |
| `list_open_incidents` | Open incidents with the next report, its deadline and hours left |
| `get_product_security_summary` | Findings per severity, exploited CVEs and open incidents of one product |
| `search_cra_documents` | The most relevant passages of the CRA text, labelled with their Article or Annex |
| `scan_product` | Runs a new scan (only offered to admins and security engineers) |

The tools available to the agent depend on the role of the user asking, so a viewer can't start a scan through the chat. Conversations are stored with the tools used for each answer, which gives an audit trail of the advice the agent gave.

### How retrieval works

`scripts/ingest_docs.py` reads the CRA PDF, splits it at every `Article N` and `ANNEX N` heading, and splits long articles again into chunks of about 1,500 characters with 200 characters of overlap. Every chunk starts with its source and Article, for example `CRA (Regulation (EU) 2024/2847), Article 14: Reporting obligations of manufacturers`, so both the embedding and the agent know where it comes from. The chunks are embedded with Gemini (768 dimensions) and stored in PostgreSQL with pgvector through `langchain-postgres`. A search embeds the question and returns the closest chunks by cosine distance. Ingestion runs in small batches with automatic retry so it stays within the embedding API's rate limits.

## Tech stack

| Area | Tools |
| --- | --- |
| API | Python 3.12, FastAPI, Pydantic v2 |
| Database | PostgreSQL 17, pgvector, SQLAlchemy 2 (async), asyncpg, psycopg, Alembic |
| Auth | JWT (PyJWT), Argon2 password hashing (pwdlib), OAuth2 password flow |
| AI | LangChain, Google Gemini (chat and embeddings), langchain-postgres |
| Integrations | OSV.dev API, CISA KEV feed, httpx, cvss |
| MCP | Official MCP Python SDK (stdio and streamable HTTP) |
| Frontend | HTML, CSS and JavaScript without a framework, served by FastAPI |
| Tooling | uv, Ruff, Docker, Docker Compose |

## Project structure

```
app/
  core/            settings, security, exceptions, error handlers
  db/              declarative base and async session
  integrations/    OSV.dev, CISA KEV and LLM clients
  modules/
    auth/          users, login, roles
    products/      products, components, SBOM parsing
    scanner/       vulnerabilities, findings, scan pipeline
    incidents/     CRA incidents and deadline calculation
    knowledge/     PDF splitting, vector store, retrieval
    chat/          agent, tools, conversation history
  static/          web interface
  main.py          application entry point
  mcp_server.py    MCP tools, resources and prompt
  mcp_http.py      MCP over HTTP with API key check
alembic/           database migrations
data/
  docs/            CRA regulation PDF for retrieval
  sboms/           demo requirements files
scripts/           demo data, ingestion and command line helpers
```

## Getting started

### Requirements

- Docker Desktop
- [uv](https://docs.astral.sh/uv/) (only needed to run the app or the scripts outside Docker)
- A Google Gemini API key from [Google AI Studio](https://aistudio.google.com/apikey) for the agent and retrieval. Everything else works without it.

### Run with Docker

```bash
git clone https://github.com/Tanvir-h-simon/CRA-copilot.git
cd CRA-copilot
cp .env.example .env
```

Edit `.env`: set a database password (in both `POSTGRES_PASSWORD` and `DATABASE_URL`), a long random `JWT_SECRET_KEY`, and your `LLM_API_KEY`. A secret key can be generated with:

```bash
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

Then start the database and the API:

```bash
docker compose up --build -d
```

The container applies the migrations on start. Open http://localhost:8000 for the web interface and http://localhost:8000/docs for the interactive API documentation.

### Load demo data and the CRA text

The scripts run on your machine and connect to the database on port 5433:

```bash
uv sync
uv run python -m scripts.seed_demo
uv run python -m scripts.ingest_docs
```

`seed_demo` creates the admin account `admin@cra.dev` (unless an admin already exists), the demo account `demo@cra.dev` with the password `cra-demo-2026` and the security engineer role, three demo products with deliberately outdated dependencies, and scans them. The admin password comes from `SEED_ADMIN_PASSWORD`; when that is empty, a random password is generated and printed once. Running the script again resets the demo account and refreshes the demo data, and with `SEED_ADMIN_PASSWORD` set it also updates the admin password. `ingest_docs` indexes `data/docs/cra-regulation-2024-2847.pdf` for retrieval and takes a few minutes on the free Gemini tier.

### Run without Docker for the API

Keep only the database in Docker and run the API with hot reload:

```bash
docker compose up -d db
uv sync
uv run alembic upgrade head
uv run uvicorn app.main:app --reload
```

### Deploy on Render

1. Create a PostgreSQL database on Render (PostgreSQL 17, same region as the web service).
2. Create a web service from this repository with the Docker runtime. The container applies the migrations on every start and listens on Render's `PORT`.
3. Set the environment variables `DATABASE_URL` (the database's internal URL), `JWT_SECRET_KEY`, `LLM_API_KEY`, `MCP_API_KEY` and `ALLOW_REGISTRATION=false`.
4. Load the data from your machine against the database's external URL:

```bash
DATABASE_URL="<external database URL>" SEED_ADMIN_PASSWORD="<strong password>" uv run python -m scripts.seed_demo
DATABASE_URL="<external database URL>" uv run python -m scripts.ingest_docs
```

The login page then offers **Try the demo**, which signs in with the demo account. Visitors can scan, triage findings and use the agent, but cannot delete products or manage users.

## Configuration

All settings are read from environment variables or the `.env` file.

| Variable | Required | Description |
| --- | --- | --- |
| `DATABASE_URL` | yes | PostgreSQL URL. `postgres://` and `postgresql://` URLs from hosting providers are accepted. |
| `JWT_SECRET_KEY` | yes | Secret used to sign access tokens |
| `JWT_ALGORITHM` | no | Default `HS256` |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | no | Default `60` |
| `LLM_API_KEY` | for AI features | Google Gemini API key |
| `LLM_MODEL` | no | Chat model, default `gemini-3.8-flash` |
| `EMBEDDING_MODEL` | no | Default `gemini-embedding-2-preview` |
| `EMBEDDING_DIMENSIONS` | no | Default `768` |
| `RAG_COLLECTION` | no | Vector collection name, default `cra_docs` |
| `MCP_API_KEY` | no | Enables MCP over HTTP at `/mcp` when set |
| `ALLOW_REGISTRATION` | no | Default `true`. With `false`, only the first account can register itself |
| `SEED_ADMIN_PASSWORD` | no | Admin password used by `scripts/seed_demo.py` |
| `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB` | Docker only | Used by Docker Compose to create the database |

## Users and roles

The first account that registers becomes the admin. Every account after that starts as a viewer, and an admin can change roles. On a public deployment, set `ALLOW_REGISTRATION=false` so that strangers cannot create accounts; the demo account from `seed_demo` covers visitors.

| Action | Viewer | Security engineer | Admin |
| --- | :---: | :---: | :---: |
| View products, findings and incidents, use the agent | ✓ | ✓ | ✓ |
| Upload SBOMs, run scans, triage findings, update incidents | | ✓ | ✓ |
| Agent may start scans | | ✓ | ✓ |
| Create, edit and delete products, delete incidents, manage users | | | ✓ |

## API

All endpoints are under `/api/v1`. Protected endpoints expect `Authorization: Bearer <token>` from the login endpoint. The full schema is in Swagger UI at `/docs`.

| Method | Path | Description |
| --- | --- | --- |
| `POST` | `/auth/register` | Create an account (only the first one when `ALLOW_REGISTRATION=false`) |
| `POST` | `/auth/login` | Get an access token (form fields `username` and `password`) |
| `GET` | `/auth/me` | Current user |
| `GET` | `/auth/users` | List users (admin) |
| `PATCH` | `/auth/users/{id}/role` | Change a user's role (admin) |
| `GET` | `/products` | List products, with `search`, `on_eu_market`, `skip` and `limit` |
| `POST` | `/products` | Create a product (admin) |
| `GET` `PATCH` `DELETE` | `/products/{id}` | Read, update or delete a product |
| `GET` | `/products/{id}/components` | Components of a product |
| `POST` | `/products/{id}/sbom` | Upload a `requirements.txt` (max 1 MB) |
| `POST` | `/products/{id}/scan` | Scan against OSV.dev and CISA KEV |
| `GET` | `/products/{id}/findings` | Findings, with `status` and `only_kev` filters |
| `PATCH` | `/findings/{id}` | Set a finding to `open`, `fixed` or `not_affected` |
| `GET` | `/incidents` | Incidents, with `product_id`, `status` and `open_only` filters |
| `POST` | `/incidents` | Open an incident manually |
| `GET` `PATCH` `DELETE` | `/incidents/{id}` | Read, update (status, fix available) or delete |
| `POST` | `/chat` | Ask the agent; pass `conversation_id` to continue a conversation |
| `GET` | `/chat/conversations/{id}` | Stored messages of one of your conversations |
| `GET` | `/knowledge/documents` | Indexed documents |
| `POST` | `/knowledge/search` | Retrieval only: the passages closest to a question |
| `GET` | `/health` | Application and database health |

Errors always have the form `{"detail": "..."}` with a matching status code: 400, 401, 403, 404, 409, 413, 422, 429, 502 or 503.

### Example

```bash
TOKEN=$(curl -s -X POST http://localhost:8000/api/v1/auth/login \
  -d "username=demo@cra.dev&password=cra-demo-2026" | jq -r .access_token)

curl -s -X POST http://localhost:8000/api/v1/chat \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"message": "Which of our products are affected by CVE-2023-4863?"}'
```

## MCP server

The MCP server exposes five read-only tools (`list_products`, `find_affected_products`, `list_open_incidents`, `get_product_security_summary`, `search_cra_documents`), two resources (`cra://products`, `cra://incidents/open`) and the prompt `draft_early_warning`. Scans are not exposed, because MCP clients are not users of the application.

**Over stdio**, for example in Claude Desktop's `claude_desktop_config.json`:

```json
{
  "mcpServers": {
    "cra-copilot": {
      "command": "uv",
      "args": ["--directory", "/path/to/CRA-copilot", "run", "python", "-m", "app.mcp_server"]
    }
  }
}
```

**Over HTTP**, set `MCP_API_KEY` and connect to `http://localhost:8000/mcp/` with the header `Authorization: Bearer <MCP_API_KEY>`. Requests without the key get a 401.

`uv run python -m scripts.mcp_demo` starts the server like a client would and calls a tool and a resource.

## Scripts

| Command | Purpose |
| --- | --- |
| `uv run python -m scripts.seed_demo` | Admin and demo accounts, demo products, SBOMs and scans |
| `uv run python -m scripts.ingest_docs` | Index the documents in `data/docs` for retrieval |
| `uv run python -m scripts.ask_agent "question" [role]` | Ask the agent from the terminal, optionally as `viewer` |
| `uv run python -m scripts.rag_search "question"` | Show what retrieval returns for a question |
| `uv run python -m scripts.mcp_demo` | Check the MCP server over stdio |

## Development

```bash
uv sync
uv run ruff check .
uv run ruff format .
```

After changing a model, create and apply a migration:

```bash
uv run alembic revision --autogenerate -m "describe the change"
uv run alembic upgrade head
```

## Data sources

- [OSV.dev](https://osv.dev), the open source vulnerability database by Google
- [CISA Known Exploited Vulnerabilities Catalog](https://www.cisa.gov/known-exploited-vulnerabilities-catalog)
- [Regulation (EU) 2024/2847, the Cyber Resilience Act](https://eur-lex.europa.eu/eli/reg/2024/2847/oj/eng)

CRA Copilot supports the reporting process and does not replace legal advice. The reports themselves are submitted through the single reporting platform run by ENISA.
