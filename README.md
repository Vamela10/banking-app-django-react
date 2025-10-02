# Banking Application

Full-stack banking platform that supports role-based management of bankers, clients, accounts, debit cards, and transactions. The backend exposes a Django REST API backed by PostgreSQL, and the frontend is a React (Vite + TypeScript) dashboard that adapts to the signed-in user's role.

## Tech Stack

- **Backend:** Python 3.9, Django 4.2, Django REST Framework, Simple JWT, PostgreSQL
- **Frontend:** React 18 with Vite, TypeScript, Axios, React Router
- **Tooling:** Docker Compose, pytest/Django `APITestCase`, dotenv, CORS headers

## Repository Layout

```
.
├── backend/              # Django project (`banking`) and core app
│   ├── core/
│   └── manage.py
├── frontend/             # Vite React application (TypeScript)
├── requirements.txt      # Python dependencies
├── docker-compose.yml    # Multi-service setup (db, backend, frontend)
├── .env / .env.example   # Backend environment variables
└── README.md
```

## Getting Started (Local Shell)

### 1. Backend setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env  # adjust secrets/DB host as needed
```

Create the PostgreSQL database (local server or container) that matches the credentials in `.env`. For example using Docker:

```bash
docker run --name banking-db \
  -e POSTGRES_DB=banking_db \
  -e POSTGRES_USER=banking_user \
  -e POSTGRES_PASSWORD=banking_pass \
  -p 5432:5432 -d postgres:16
```

Apply migrations and create an administrator:

```bash
source .venv/bin/activate
python backend/manage.py migrate
python backend/manage.py createsuperuser --username admin --email admin@example.com
# Or use the included seed command to create demo users/accounts:
python backend/manage.py seed_initial_data
```

Start the backend API:

```bash
source .venv/bin/activate
python backend/manage.py runserver 0.0.0.0:8000
```

### 2. Frontend setup

```bash
cd frontend
cp .env.example .env
npm install
npm run dev -- --host 0.0.0.0 --port 5173
```

The dashboard will be available at http://localhost:5173 and expects the backend at `http://localhost:8000/api/` (configurable via `VITE_API_BASE_URL`).

### 3. Default Roles & Flow

1. **Admin** (superuser) logs in via `/api/token/` (or the login screen) and uses `/api/admin/bankers/` to create banker accounts.
2. **Bankers** manage clients with `/api/bankers/clients/`, review account requests `/api/accounts/{id}/approve|reject/`, and review card requests `/api/cards/{id}/approve|reject/`.
3. **Clients** request accounts (`POST /api/accounts/`), request debit cards (`POST /api/cards/`), and perform transactions (`POST /api/transactions/`).


## Running with Docker Compose

```bash
docker compose up --build
```

Services:

- **db** – PostgreSQL 16 exposed on `5432`
- **backend** – Django API on `http://localhost:8000`
- **frontend** – React dev server on `http://localhost:5173`

The compose file mounts the local source directories for live development. Stop with `docker compose down` (add `-v` to remove the database volume).

## REST API Highlights

| Endpoint | Method(s) | Role | Description |
|----------|-----------|------|-------------|
| `/api/token/`, `/api/token/refresh/`, `/api/logout/` | POST | All | Authenticate via JWT and blacklist refresh tokens on logout. |
| `/api/me/` | GET | All | Current user profile. |
| `/api/admin/bankers/` | CRUD | Admin | Create, update, delete banker accounts. |
| `/api/bankers/clients/` | CRUD | Banker | Manage client accounts. |
| `/api/accounts/` | GET/POST | Client (POST) / Admin & Banker (GET) | List accounts (scope by role), clients request new accounts. |
| `/api/accounts/{id}/approve|reject/` | POST | Banker | Approve or reject pending account requests. |
| `/api/cards/` | GET/POST | Client (POST) / Admin & Banker (GET) | List or request debit cards. Requests with a monthly salary < €500 are auto-rejected. |
| `/api/cards/{id}/approve|reject/` | POST | Banker | Review debit card requests with optional rejection reason. |
| `/api/transactions/` | GET/POST | Client (POST) / Banker (GET) | Create transfers between approved accounts with card requirement and balance validation; returns paired debit and credit records. |

Interactive API docs are available at `/api/docs/` (Swagger UI) and `/api/schema/` (OpenAPI JSON).

## Testing

Unit tests cover critical client flows (account requests and transactions). Run them with SQLite to avoid needing a Postgres test database:

```bash
source .venv/bin/activate
DJANGO_TEST=1 python backend/manage.py test core.tests
```

## Logging & Observability

- Structured console logging (see `LOGGING` in `banking/settings.py`).
- DRF validation errors return informative messages surfaced in the React UI.

## Environment Variables

Backend `.env` keys:

- `DJANGO_SECRET_KEY`, `DJANGO_DEBUG`, `DJANGO_ALLOWED_HOSTS`
- `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_HOST`, `POSTGRES_PORT`
- `JWT_ACCESS_MINUTES`, `JWT_REFRESH_DAYS`
- `CORS_ALLOW_ALL_ORIGINS`

Frontend `.env` keys:

- `VITE_API_BASE_URL` – defaults to `http://localhost:8000/api/`
