# IPO Ledger — IPO Tracker & Analytics Platform

An original, full-stack IPO research and analytics platform built with Flask, SQLAlchemy, and PostgreSQL (Supabase-ready). Track upcoming, open, and recently listed IPOs with GMP, subscription data, financial statements, listing gains, news, and rich analytics — plus a full admin panel, REST API, and a service layer ready to plug into live market-data providers.

> **Disclaimer:** This is an independent research and analytics tool. It is not affiliated with NSE, BSE, SEBI, or any listed company, and does not process real IPO applications — the "Apply" button is a UI placeholder pointing users to their broker.

---

## Table of Contents

- [Tech Stack](#tech-stack)
- [Key Features](#key-features)
- [Installation](#installation)
- [Supabase Setup](#supabase-setup)
- [Database Migrations](#database-migrations-flask-migrate)
- [Running Tests](#running-tests)
- [Project Structure](#project-structure)
- [API Documentation](#api-documentation)
- [Security](#security)
- [Deployment Guide](#deployment-guide)
- [Screenshots](#screenshots)

---

## Tech Stack

- **Backend:** Python 3.13+, Flask, SQLAlchemy, Flask-Migrate, Flask-Login, Flask-WTF, Flask-Mail, Flask-Limiter, Flask-Caching, python-dotenv
- **Frontend:** HTML5, CSS3 (custom design system, no frameworks beyond Bootstrap 5 + Bootstrap Icons), Vanilla JS, Chart.js
- **Database:** PostgreSQL (Supabase) — falls back to local SQLite automatically if `DATABASE_URL` isn't set, so you can try the app instantly
- **Infra:** Docker, Docker Compose, Nginx, Gunicorn, Redis (shared cache/rate-limit store), GitHub Actions CI

## Key Features

- **Auth:** registration, login/logout, remember-me, forgot/reset password, email verification, profile editing with avatar upload, notification/theme preferences
- **IPO CRUD:** full admin panel for adding/editing/deleting IPOs with 30+ fields (pricing, quotas, financial statements, pros/cons, prospectus upload)
- **Public IPO pages:** autocomplete search, multi-select filters (sector/exchange/status), price range, year, sorting, pagination, CSV export, comparison tool (up to 4 IPOs), calendar view
- **IPO detail page:** timeline, subscription progress bars + trend chart, reservation quota, year-over-year financial statements (revenue/profit/EPS/P/E/ROE/ROCE/dividend), pros/cons, objects of issue, community reviews, bookmarking, similar IPOs, related news
- **News module:** categorized articles, trending section, search, pagination, admin CRUD
- **Analytics:** sector distribution, top listing gains, monthly IPO stats, avg listing gain, highest/lowest GMP, most subscribed IPO — all via Chart.js
- **User dashboard:** saved IPOs (watchlist), sector allocation + subscription analytics charts, upcoming-dates calendar widget, notifications, recently viewed activity
- **Admin panel:** IPO/news/category CRUD, user management with search, audit log of every admin action, CSV data export hub, dashboard analytics
- **Notifications:** in-app + opt-in email reminders when a watched IPO opens/closes/lists (`flask check-notifications`, schedulable via cron)
- **Live data service layer:** documented, safely-no-op provider stubs for NSE/BSE/GMP/subscription/listing/news feeds — ready to wire up real API keys later (`app/services/live_data/`)
- **REST API:** `/api/ipos`, `/api/ipo/<id>`, `/api/search`, `/api/dashboard`, full CRUD for admins
- **UI:** custom design system (navy/gold fintech theme) across 7 CSS files, dark mode, glassmorphism, gradient buttons, animated counters, skeleton loaders, toast notifications, Bootstrap modals, fully responsive
- **Security & performance:** CSRF protection, rate limiting, bcrypt hashing, RBAC, audit logging, N+1-safe eager loading, cached analytics queries
- **Testing:** 63 pytest tests across models, auth, API, and database layers

---

## Installation

```bash
# 1. Clone and enter the project
git clone <your-fork-url> ipo_tracker
cd ipo_tracker

# 2. Create a virtual environment
python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Configure environment
cp .env.example .env
# Edit .env — leave DATABASE_URL blank to use local SQLite, or point it at Supabase (see below)

# 5. Initialize the database
python -c "from app import create_app; from app.extensions import db; app = create_app('development'); app.app_context().push(); db.create_all()"

# 6. (Optional) Load demo data — 6 sample IPOs, 6 news articles, admin/demo accounts
python seed.py

# 7. Run the dev server
python run.py
```

Visit **http://localhost:5000**.

### Demo accounts (after running `seed.py`)

| Role  | Email                  | Password      |
|-------|------------------------|---------------|
| Admin | admin@example.com      | Admin@12345   |
| User  | demo@example.com       | Demo@12345    |

### Troubleshooting: `pip install` fails to build `psycopg2-binary` (Windows)

`psycopg2-binary` is commented out in `requirements.txt` by default for exactly this reason — it's only needed to connect to a real PostgreSQL/Supabase database, and building it from source requires Microsoft C++ Build Tools on Windows. Local SQLite dev (the default when `DATABASE_URL` is unset) doesn't need it at all.

If you edited `requirements.txt` and uncommented it, or you're ready to connect to Supabase and hit a build error like `Microsoft Visual C++ 14.0 or greater is required`:

1. **Easiest:** re-comment the `psycopg2-binary==2.9.9` line and stick with local SQLite for now.
2. **If you need Postgres locally right now:** either install the [Microsoft C++ Build Tools](https://visualstudio.microsoft.com/visual-cpp-build-tools/) so pip can compile it, or switch your virtualenv to Python 3.12 or 3.13 — both have full prebuilt-wheel support for `psycopg2-binary`, avoiding the compile step entirely (very new Python versions like 3.14 often lag behind on prebuilt Windows wheels).

---

## Supabase Setup

1. Uncomment `psycopg2-binary==2.9.9` in `requirements.txt` and run `pip install -r requirements.txt` again (it's commented out by default — see the troubleshooting note above).
2. Create a project at [supabase.com](https://supabase.com).
3. Go to **Project Settings → Database → Connection String**, copy the **URI** using the **Session pooler** (port 5432) — this is important for compatibility with SQLAlchemy's connection pool.
4. Paste it into `.env` as `DATABASE_URL`.
5. Run the database initialization step from [Installation](#installation) above, or use Flask-Migrate (see below) for a versioned migration history.
6. If you deploy to a serverless/edge environment later, switch to the **Transaction pooler** (port 6543) instead, and set `SQLALCHEMY_ENGINE_OPTIONS = {"poolclass": NullPool}` in `config.py`.

## Database Migrations (Flask-Migrate)

This project has used `db.create_all()` for local development so far. For a real Supabase deployment (or any environment where the schema needs to evolve safely), initialize proper Alembic-tracked migrations:

```bash
flask db init                              # first time only
flask db migrate -m "Initial migration"
flask db upgrade
```

For any future schema change, repeat `flask db migrate -m "..."` + `flask db upgrade` instead of relying on `create_all()`, which only creates missing tables and never alters existing ones.

## Running Tests

The test suite covers models, authentication, the REST API, and database-level behavior (63 tests) using pytest with an in-memory SQLite database — no setup required.

```bash
pytest                             # run the full suite
pytest tests/test_auth.py -v       # run one file, verbose
pytest -k "test_login"             # run tests matching a name pattern
```

| File | Covers |
|---|---|
| `tests/test_models.py` | Password hashing, slug generation, computed status, cascade deletes |
| `tests/test_auth.py` | Registration, login/logout, password reset, email verification, profile updates |
| `tests/test_api.py` | REST API auth requirements and CRUD operations |
| `tests/test_database.py` | Filtering, pagination, joins, CSV export |

CI runs this suite automatically on every push/PR via `.github/workflows/ci.yml`.

---

## Project Structure

```
ipo_tracker/
├── app/
│   ├── auth/              # Registration, login, password reset, email verification, profile
│   ├── main/                # Landing page, about, contact, FAQ, news module
│   ├── ipo/                  # IPO listing, detail, search/autocomplete, compare, calendar, analytics
│   ├── dashboard/             # User dashboard (watchlist, charts, calendar, notifications)
│   ├── admin/                  # Admin panel (IPO/news/category CRUD, users, audit logs, exports)
│   ├── api/                     # REST JSON API
│   ├── services/
│   │   ├── analytics_service.py     # Cached aggregation queries for charts
│   │   ├── notification_service.py  # Watchlist event detection + email reminders
│   │   └── live_data/                # NSE/BSE/GMP/subscription/listing/news provider stubs + sync orchestrator + scheduler
│   ├── templates/                # Jinja2 templates, organized by blueprint
│   ├── static/
│   │   ├── css/                     # style, components, animations, responsive, auth, dashboard, admin
│   │   ├── js/                        # main.js — theme toggle, toasts, counters, autocomplete, skeletons
│   │   └── images/uploads/
│   ├── models.py, forms.py, utils.py, extensions.py, __init__.py
├── tests/                    # pytest suite (models, auth, API, database)
├── nginx/nginx.conf           # Reverse proxy config for the Docker deployment
├── .github/workflows/          # CI (tests) + deploy (Docker build/push template)
├── seed.py                      # Demo data loader
├── config.py
├── requirements.txt
├── run.py
├── Dockerfile
├── docker-compose.yml
└── .env.example
```

---

## API Documentation

All endpoints are under `/api`. Responses are JSON with a `success` boolean. Write endpoints (`POST`/`PUT`/`DELETE`) require an authenticated **admin** session (the API shares the web app's login session — log in via `/auth/login` first).

| Method | Endpoint | Auth | Description |
|---|---|---|---|
| GET | `/api/ipos` | Public | List IPOs. Query params: `status`, `sector`, `page`, `per_page` |
| GET | `/api/ipo/<id>` | Public | Full detail for one IPO, including financials and subscription history |
| POST | `/api/ipo` | Admin | Create an IPO (JSON body) |
| PUT | `/api/ipo/<id>` | Admin | Update an IPO (JSON body, partial updates supported) |
| DELETE | `/api/ipo/<id>` | Admin | Delete an IPO |
| GET | `/api/search` | Public | Search/filter. Query params: `q`, `sector`, `exchange`, `status` |
| GET | `/api/dashboard` | Logged-in user | Current user's bookmarked IPOs + count |

Non-API convenience endpoints used by the frontend (not versioned/stable, but usable):

| Method | Endpoint | Description |
|---|---|---|
| GET | `/ipo/autocomplete?q=` | Instant-search suggestions (min 2 chars, max 8 results) |
| GET | `/ipo/export.csv` | CSV export of the IPO directory |
| GET | `/admin/export/users.csv` | CSV export of users (admin only) |
| GET | `/admin/export/news.csv` | CSV export of news articles (admin only) |
| GET | `/admin/export/audit-logs.csv` | CSV export of the audit trail (admin only) |

---

## Security

- CSRF protection (Flask-WTF) on all forms
- Passwords hashed with bcrypt
- Parameterized queries via SQLAlchemy ORM (no raw SQL)
- Role-based access control (`admin_required` decorator, 403 on violation)
- Rate limiting (Flask-Limiter) — stricter limits on login, registration, password reset, review/contact submissions
- Audit logging of every admin action (actor, action, target, IP, timestamp)
- Secrets loaded from environment variables only
- Secure session cookies (HttpOnly, SameSite=Lax; Secure flag enabled in production)
- Email verification flow (non-blocking — gates email reminders, not core account access)

---

## Deployment Guide

### Option A — Docker Compose (recommended)

Ships with `web` (Gunicorn), `nginx` (reverse proxy + static file serving), and `redis` (shared cache/rate-limit store across Gunicorn's workers).

```bash
cp .env.example .env
# Set DATABASE_URL to your Supabase connection string, and a real SECRET_KEY

docker compose build
docker compose up -d

# Initialize the database inside the running container
docker compose exec web flask db upgrade   # if using migrations
# — or —
docker compose exec web python -c "from app import create_app; from app.extensions import db; app = create_app('production'); app.app_context().push(); db.create_all()"
```

Visit **http://localhost** (Nginx listens on port 80). Logs: `docker compose logs -f web`.

**Why Redis is included:** Gunicorn runs multiple worker processes; Flask-Limiter's and Flask-Caching's default in-memory backends are per-process, so without a shared store, each worker would enforce rate limits independently (making them ~3x looser than configured) and cache misses would multiply. `docker-compose.yml` points both at the bundled Redis service automatically.

### Option B — Bare-metal / VM with Gunicorn + Nginx

```bash
pip install -r requirements.txt
export FLASK_ENV=production
export SECRET_KEY=...
export DATABASE_URL=...

# Run migrations
flask db upgrade

# Start Gunicorn (never run `python run.py` in production)
gunicorn run:app --bind 0.0.0.0:5000 --workers 3 --timeout 60
```

Point Nginx at `127.0.0.1:5000` using the same `location` blocks as `nginx/nginx.conf`, and serve `app/static/` directly from Nginx for best performance.

### Environment Variables Reference

See `.env.example` for the full list with inline documentation. Required in production: `SECRET_KEY`, `DATABASE_URL`. Everything else (mail, live-data providers, scheduler, Redis) is optional and safely no-ops when unset.

### CI/CD

- `.github/workflows/ci.yml` — runs the full pytest suite on every push/PR to `main`
- `.github/workflows/deploy.yml` — manual-trigger template for building and pushing a Docker image; add registry secrets (`DOCKERHUB_USERNAME`, `DOCKERHUB_TOKEN`) and switch the trigger to `push: branches: [main]` once you're ready to automate deploys

### Scheduled jobs

Two management commands are designed to run on a schedule (cron, a hosting platform's scheduled-job feature, or GitHub Actions cron):

```bash
flask check-notifications   # daily — emails users about watchlist IPOs opening/closing/listing today
flask sync-live-data        # every 30 min — pulls from any configured live-data providers (see app/services/live_data/)
```

Both are safe to run even with nothing configured — they simply do nothing and log why.

---

## Screenshots

_Add screenshots here once deployed — e.g. homepage hero, IPO detail page, admin dashboard, and dark mode. A quick way to generate them locally:_

```bash
python run.py
# then screenshot http://localhost:5000/, /ipo/, /ipo/<slug>, /dashboard/, /admin/
```
