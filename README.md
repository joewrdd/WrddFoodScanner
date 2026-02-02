<div align="center">

# Wrdd Food Scanner API

**Lebanon-focused food & supplements scanning backend with gamification**

[![Python](https://img.shields.io/badge/Python-3.11+-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.109+-009688?style=for-the-badge&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-15+-4169E1?style=for-the-badge&logo=postgresql&logoColor=white)](https://postgresql.org)
[![Redis](https://img.shields.io/badge/Redis-7+-DC382D?style=for-the-badge&logo=redis&logoColor=white)](https://redis.io)
[![Docker](https://img.shields.io/badge/Docker-Ready-2496ED?style=for-the-badge&logo=docker&logoColor=white)](https://docker.com)

[![License](https://img.shields.io/badge/License-MIT-green?style=flat-square)](LICENSE)
[![Code Style](https://img.shields.io/badge/Code%20Style-Black-000000?style=flat-square)](https://black.readthedocs.io)
[![Linting](https://img.shields.io/badge/Linting-Ruff-D7FF64?style=flat-square)](https://docs.astral.sh/ruff/)

---

[Features](#-features) •
[Quick Start](#-quick-start) •
[API Reference](#-api-reference) •
[Configuration](#-configuration) •
[Architecture](#-architecture)

</div>

---

## Overview

Wrdd Food Scanner is a comprehensive REST API that empowers users to scan product barcodes and access detailed nutritional information, allergen alerts, and health scores. Built specifically for the Lebanese market, it combines data from multiple international databases with a gamified user experience.

---

## Features

### Core Functionality

| Feature | Description |
|---------|-------------|
| **Barcode Scanning** | Instant product lookup via barcode with automatic data fetching |
| **Nutri-Score 2024** | Industry-standard nutritional grading (A-E) with detailed breakdowns |
| **Allergen Alerts** | Personalized warnings based on user preferences and severity levels |
| **Product Search** | Full-text search across products by name, brand, or category |

### User Experience

| Feature | Description |
|---------|-------------|
| **Multi-Auth Support** | Email/password, Google OAuth, Apple Sign In, Guest mode |
| **Scan History** | Complete history with product snapshots and location data |
| **Favorites** | Save frequently scanned products with personal notes |
| **Gamification** | Progress tracking, milestones, avatar skins, and daily streaks |

### Administration

| Feature | Description |
|---------|-------------|
| **Product Management** | Override scores, refresh data, manage additive database |
| **User Management** | View and manage user accounts |
| **Audit Logging** | Complete trail of administrative actions |
| **Dashboard Stats** | Real-time system metrics and analytics |

---

## Tech Stack

### Backend Framework
| Technology | Purpose |
|------------|---------|
| ![FastAPI](https://img.shields.io/badge/-FastAPI-009688?style=flat-square&logo=fastapi&logoColor=white) | Async REST API framework |
| ![Uvicorn](https://img.shields.io/badge/-Uvicorn-499848?style=flat-square&logo=gunicorn&logoColor=white) | ASGI server |
| ![Pydantic](https://img.shields.io/badge/-Pydantic-E92063?style=flat-square&logo=pydantic&logoColor=white) | Data validation & settings |

### Database & Caching
| Technology | Purpose |
|------------|---------|
| ![PostgreSQL](https://img.shields.io/badge/-PostgreSQL-4169E1?style=flat-square&logo=postgresql&logoColor=white) | Primary database (async) |
| ![SQLAlchemy](https://img.shields.io/badge/-SQLAlchemy-D71F00?style=flat-square&logo=sqlalchemy&logoColor=white) | Async ORM |
| ![Redis](https://img.shields.io/badge/-Redis-DC382D?style=flat-square&logo=redis&logoColor=white) | Caching & message broker |
| ![Celery](https://img.shields.io/badge/-Celery-37814A?style=flat-square&logo=celery&logoColor=white) | Background task queue |

### External Integrations
| Technology | Purpose |
|------------|---------|
| ![Open Food Facts](https://img.shields.io/badge/-Open%20Food%20Facts-FF6F00?style=flat-square) | Global food database |
| ![NIH](https://img.shields.io/badge/-DSLD%20(NIH)-1D4ED8?style=flat-square) | Dietary supplements database |
| ![AWS S3](https://img.shields.io/badge/-AWS%20S3-232F3E?style=flat-square&logo=amazons3&logoColor=white) | Image storage |
| ![Google](https://img.shields.io/badge/-Google%20OAuth-4285F4?style=flat-square&logo=google&logoColor=white) | Social authentication |
| ![Apple](https://img.shields.io/badge/-Apple%20Sign%20In-000000?style=flat-square&logo=apple&logoColor=white) | Social authentication |

---

## Quick Start

### Prerequisites

- Python 3.11+
- PostgreSQL 15+
- Redis 7+
- Docker & Docker Compose (optional)

### Option 1: Docker Compose (Recommended)

```bash
# Clone and navigate to backend
cd backend

# Copy environment template
cp .env.example .env

# Start all services
docker compose up -d

# Run database migrations
docker compose exec api alembic upgrade head

# API is now running at http://localhost:8000
```

### Option 2: Local Development

```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env with your database credentials

# Run migrations
alembic upgrade head

# Start development server
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### Option 3: Poetry

```bash
# Install dependencies with Poetry
poetry install

# Activate virtual environment
poetry shell

# Run migrations and start server
alembic upgrade head
uvicorn app.main:app --reload
```

---

## API Reference

**Base URL:** `http://localhost:8000/api/v1`

### Authentication

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/auth/signup` | Create email/password account |
| `POST` | `/auth/login` | Login with credentials |
| `POST` | `/auth/logout` | Revoke refresh token |
| `POST` | `/auth/refresh-token` | Refresh access token |
| `POST` | `/auth/google` | Authenticate with Google |
| `POST` | `/auth/apple` | Authenticate with Apple |
| `POST` | `/auth/guest` | Create guest account |
| `POST` | `/auth/convert-guest` | Upgrade guest to full account |
| `POST` | `/auth/forgot-password` | Request password reset |
| `POST` | `/auth/reset-password` | Reset with token |
| `GET` | `/auth/me` | Get current user |

### Products

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/products/{barcode}` | Get product by barcode |
| `POST` | `/products/{barcode}/scan` | Record scan & get alerts |
| `GET` | `/search?q={query}` | Search products |

### User Data

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/users/profile` | Get user profile |
| `PATCH` | `/users/profile` | Update profile |
| `GET` | `/users/allergens` | Get allergen preferences |
| `PUT` | `/users/allergens` | Update allergen preferences |
| `GET` | `/history` | Get scan history |
| `DELETE` | `/history/{scan_id}` | Delete from history |
| `GET` | `/favorites` | Get favorites |
| `POST` | `/favorites` | Add to favorites |
| `DELETE` | `/favorites/{id}` | Remove from favorites |

### Avatar & Gamification

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/avatar/progress` | Get user progress stats |
| `GET` | `/avatar/skins` | Get all avatar skins |
| `GET` | `/avatar/inventory` | Get unlocked skins |
| `POST` | `/avatar/equip` | Equip a skin |
| `GET` | `/avatar/milestones` | Get milestones & progress |

### Admin (Requires admin role)

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/admin/products` | List all products |
| `PATCH` | `/admin/products/{id}` | Update product |
| `POST` | `/admin/products/{id}/override-score` | Override Nutri-Score |
| `GET` | `/admin/additives` | List additives |
| `POST` | `/admin/additives` | Create additive |
| `GET` | `/admin/users` | List users |
| `GET` | `/admin/audit-logs` | View audit trail |
| `GET` | `/admin/stats` | System statistics |

### Health Checks

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/health` | Basic health check |
| `GET` | `/health/ready` | Readiness (DB + Redis) |
| `GET` | `/health/live` | Liveness check |

> **Interactive Docs:** Visit `/docs` for Swagger UI or `/redoc` for ReDoc documentation.

---

## Configuration

### Environment Variables

Create a `.env` file based on `.env.example`:

```env
# Application
APP_NAME="Wrdd Food Scanner"
APP_VERSION="1.0.0"
DEBUG=true
ENVIRONMENT=development  # development | staging | production

# Database
POSTGRES_HOST=localhost
POSTGRES_PORT=5432
POSTGRES_USER=wrdd
POSTGRES_PASSWORD=your_secure_password
POSTGRES_DB=wrdd

# Redis
REDIS_HOST=localhost
REDIS_PORT=6379
REDIS_PASSWORD=
REDIS_DB=0

# Security (CHANGE IN PRODUCTION)
JWT_SECRET_KEY=your-super-secret-key-change-in-production
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=15
REFRESH_TOKEN_EXPIRE_DAYS=7
BCRYPT_ROUNDS=12

# Rate Limiting
RATE_LIMIT_AUTHENTICATED=100  # per minute
RATE_LIMIT_GUEST=20           # per minute
RATE_LIMIT_SCAN=10            # per minute
GUEST_SCAN_LIMIT=3            # total scans

# External APIs
OPEN_FOOD_FACTS_URL=https://world.openfoodfacts.net/api/v2
DSLD_API_URL=https://api.ods.od.nih.gov/dsld/v9
EXTERNAL_API_TIMEOUT=15
EXTERNAL_API_RETRIES=3

# Caching (seconds)
CACHE_PRODUCT_TTL=86400       # 24 hours
CACHE_EXTERNAL_TTL=21600      # 6 hours
CACHE_PROGRESS_TTL=3600       # 1 hour

# AWS S3 (Optional)
AWS_ACCESS_KEY_ID=
AWS_SECRET_ACCESS_KEY=
AWS_REGION=us-east-1
S3_BUCKET_NAME=wrdd-images

# OAuth (Optional)
GOOGLE_CLIENT_ID=
APPLE_CLIENT_ID=
APPLE_TEAM_ID=
APPLE_KEY_ID=

# CORS
CORS_ORIGINS=["http://localhost:3000","http://localhost:8080"]
```

---

## Architecture

```
backend/
├── app/
│   ├── main.py                    # Application entry point
│   ├── config.py                  # Settings management
│   │
│   ├── api/                       # API Layer
│   │   ├── deps.py                # Shared dependencies
│   │   ├── middleware/            # Request processing
│   │   │   ├── rate_limit.py      # Token bucket rate limiting
│   │   │   └── request_id.py      # Request tracing
│   │   └── v1/
│   │       ├── router.py          # Route composition
│   │       └── endpoints/         # Route handlers
│   │
│   ├── domain/                    # Business Logic Layer
│   │   └── services/              # Domain services
│   │       ├── auth_service.py    # Authentication logic
│   │       ├── product_service.py # Product operations
│   │       ├── avatar_service.py  # Gamification logic
│   │       ├── allergen_service.py# Allergen detection
│   │       └── scoring_service.py # Nutri-Score algorithm
│   │
│   ├── persistence/               # Data Layer
│   │   ├── database.py            # Database configuration
│   │   ├── models/                # SQLAlchemy models
│   │   └── repositories/          # Data access patterns
│   │
│   ├── adapters/                  # External Integrations
│   │   ├── external/              # Third-party APIs
│   │   ├── oauth/                 # OAuth providers
│   │   └── storage/               # File storage
│   │
│   ├── schemas/                   # Pydantic schemas
│   ├── utils/                     # Utilities
│   └── workers/                   # Background tasks
│       ├── celery_app.py          # Celery configuration
│       └── tasks/                 # Task definitions
│
├── alembic/                       # Database migrations
├── docker/                        # Container configs
├── tests/                         # Test suite
└── scripts/                       # Utility scripts
```

### Design Patterns

| Pattern | Implementation |
|---------|---------------|
| **Clean Architecture** | Separation of API, Domain, and Persistence layers |
| **Repository Pattern** | Data access abstraction |
| **Service Layer** | Business logic encapsulation |
| **Dependency Injection** | FastAPI's `Depends()` system |
| **Circuit Breaker** | External API resilience |
| **Token Bucket** | Rate limiting |

---

## Background Jobs

The application uses Celery with Redis for background task processing:

### Scheduled Tasks

| Task | Schedule | Description |
|------|----------|-------------|
| `calculate_streaks` | Daily 00:05 UTC | Recalculate user streaks |
| `cleanup_sessions` | Daily 02:00 UTC | Remove expired sessions |
| `refresh_products` | Daily 03:00 UTC | Update stale product data |

### Running Celery Workers

```bash
# Start worker
celery -A app.workers.celery_app worker --loglevel=info

# Start beat scheduler
celery -A app.workers.celery_app beat --loglevel=info

# Start both (development)
celery -A app.workers.celery_app worker --beat --loglevel=info
```

---

## Database Migrations

```bash
# Create new migration
alembic revision --autogenerate -m "description"

# Apply migrations
alembic upgrade head

# Rollback one step
alembic downgrade -1

# View migration history
alembic history
```

---

## Testing

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=app --cov-report=html

# Run specific test file
pytest tests/test_auth.py -v

# Run with async support
pytest --asyncio-mode=auto
```

---

## Docker Deployment

### Development

```bash
docker compose -f docker/docker-compose.yml up -d
```

### Production

```bash
docker compose -f docker/docker-compose.prod.yml up -d
```

### Services

| Service | Port | Description |
|---------|------|-------------|
| `api` | 8000 | FastAPI application |
| `postgres` | 5432 | PostgreSQL database |
| `redis` | 6379 | Redis cache/broker |
| `celery-worker` | - | Background worker |
| `celery-beat` | - | Task scheduler |

---

## Security

### Authentication Flow

```
┌─────────────┐     ┌─────────────┐     ┌─────────────┐
│   Client    │────>│   Login     │────>│   Server    │
└─────────────┘     └─────────────┘     └─────────────┘
                           │
                    ┌──────┴──────┐
                    │             │
              Access Token   Refresh Token
               (15 min)        (7 days)
                    │             │
                    └──────┬──────┘
                           │
              ┌────────────┴────────────┐
              │  JWT (HS256) Signed     │
              │  user_id + is_admin     │
              └─────────────────────────┘
```

### Security Features

- **Password Hashing:** bcrypt with 12 rounds
- **JWT Tokens:** Short-lived access tokens, rotatable refresh tokens
- **Session Tracking:** Device info, IP address, revocation support
- **Rate Limiting:** Different limits for authenticated/guest/scan endpoints
- **CORS:** Configurable allowed origins
- **Input Validation:** Pydantic schemas on all endpoints

---

## API Response Formats

### Success Response

```json
{
  "data": { ... },
  "meta": {
    "page": 1,
    "page_size": 20,
    "total": 100
  }
}
```

### Error Response

```json
{
  "detail": "Error message",
  "error_code": "ERROR_CODE",
  "timestamp": "2024-01-15T10:30:00Z"
}
```

---

## Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit changes (`git commit -m 'Add amazing feature'`)
4. Push to branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

### Code Standards

- **Formatting:** Black (line length 88)
- **Linting:** Ruff
- **Type Checking:** Mypy (strict mode)
- **Testing:** Pytest with async support

```bash
# Format code
black app/

# Lint code
ruff check app/

# Type check
mypy app/
```

---

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

---

<div align="center">

**Built with modern Python for health-conscious users**

[![Python](https://img.shields.io/badge/Made%20with-Python-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://python.org)

</div>
