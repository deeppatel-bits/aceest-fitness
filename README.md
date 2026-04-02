# ACEest Fitness & Performance — DevOps Pipeline

> **BITS Pilani — Introduction to DevOps (CSIZG514 / SEZG514 / SEUSZG514) · Assignment 1**

A production-ready Flask REST API for gym and fitness management, wired up with a complete DevOps pipeline: Git version control, Docker containerisation, Pytest unit testing, GitHub Actions CI/CD, and a Jenkins BUILD gate.

---

## Project Structure

```
aceest-fitness/
│
├── src/                          # Application source code
│   ├── __init__.py
│   └── app.py                    # Flask REST API (all endpoints + DB logic)
│
├── tests/                        # Unit test suite
│   ├── __init__.py
│   └── test_app.py               # 30+ Pytest tests across 6 test classes
│
├── docker/                       # Containerisation
│   └── Dockerfile                # Multi-stage, non-root Docker build
│
├── jenkins/                      # Jenkins CI configuration
│   └── Jenkinsfile               # Declarative pipeline (6 stages)
│
├── .github/
│   └── workflows/
│       └── main.yml              # GitHub Actions CI/CD (3 stages)
│
├── docs/                         # Additional documentation (optional)
│
├── conftest.py                   # Pytest root config (path setup)
├── pytest.ini                    # Pytest settings
├── requirements.txt              # Python dependencies
├── .gitignore
└── README.md
```

---

## Local Setup & Execution

### Prerequisites

- Python 3.11+
- pip
- Docker Desktop (optional, for container steps)

### Steps

```bash
# 1. Clone the repository
git clone https://github.com/<your-username>/aceest-fitness.git
cd aceest-fitness

# 2. Create and activate virtual environment
python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Run the Flask development server
python src/app.py
```

API runs at **http://localhost:5001**

```bash
curl http://localhost:5001/health
# → {"status": "healthy"}
```

---

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/` | API status check |
| GET | `/health` | Health probe |
| GET | `/clients` | List all clients |
| POST | `/clients` | Add a new client |
| GET | `/clients/<name>` | Get single client |
| PUT | `/clients/<name>` | Update client |
| DELETE | `/clients/<name>` | Delete client |
| POST | `/clients/<name>/generate-program` | Auto-generate a fitness program |
| GET | `/clients/<name>/membership` | Check membership status |
| GET | `/clients/<name>/workouts` | List workouts |
| POST | `/clients/<name>/workouts` | Log a workout |
| GET | `/clients/<name>/progress` | View progress |
| POST | `/clients/<name>/progress` | Record progress |

### Example

```bash
curl -X POST http://localhost:5001/clients \
  -H "Content-Type: application/json" \
  -d '{"name":"Alice","age":28,"weight":65,"membership_status":"Active"}'
```

---

## Running Tests Manually

```bash
# Run all tests (from project root)
pytest tests/ -v

# With coverage report
pytest tests/ -v --cov=src/app --cov-report=term-missing

# Run a specific test class
pytest tests/test_app.py::TestClientCRUD -v
```

Tests use an **in-memory SQLite database** — fully isolated, no files left on disk.

---

## Docker

### Build

```bash
docker build -f docker/Dockerfile -t aceest-fitness:latest .
```

### Run

```bash
docker run -d --name aceest -p 5001:5001 aceest-fitness:latest
curl http://localhost:5001/health
```

### Dockerfile Highlights

- **Multi-stage build** — builder stage installs deps; final stage copies only runtime artifacts → smaller image
- **Non-root user** (`aceest`) — security best practice
- **Base image** `python:3.11-slim` — minimal attack surface

---

## GitHub Actions Pipeline

File: `.github/workflows/main.yml`

Triggers on every `push` and `pull_request` to any branch.

```
push / PR
    │
    ▼
┌─────────────────────────┐
│  Stage 1: Build & Lint  │  pip install + flake8 syntax check
└────────────┬────────────┘
             │ on success
             ▼
┌─────────────────────────────┐
│  Stage 2: Docker Assembly   │  docker build + /health smoke test
└────────────┬────────────────┘
             │ on success
             ▼
┌──────────────────────────────┐
│  Stage 3: Automated Testing  │  pytest tests/ + coverage report
└──────────────────────────────┘
```

Stages are chained with `needs:` — a lint failure stops Docker from building; a broken image stops tests from running.

---

## Jenkins Integration

File: `jenkins/Jenkinsfile`

Jenkins acts as the primary **BUILD gate** — a controlled, independent environment that validates the code before any deployment.

### Setup Steps

1. Install Jenkins: https://www.jenkins.io/doc/book/installing/
2. Install plugins: **Git**, **Pipeline**, **Docker Pipeline**
3. Create a new **Pipeline** job:
   - Definition → *Pipeline script from SCM*
   - SCM → Git → paste your GitHub repo URL
   - Script Path → `jenkins/Jenkinsfile`
4. Click **Build Now**

### Pipeline Stages

```
Checkout → Install Deps → Lint → Unit Tests → Docker Build → Smoke Test
```

### Auto-trigger on GitHub push

1. Jenkins job → **Build Triggers** → enable *GitHub hook trigger for GITScm polling*
2. GitHub repo → **Settings → Webhooks → Add webhook**
   - Payload URL: `http://<jenkins-host>/github-webhook/`
   - Content type: `application/json`
   - Event: *Just the push event*

---

## VCS Strategy

| Branch | Purpose |
|--------|---------|
| `main` | Stable, production-ready |
| `feature/flask-api` | Flask application development |
| `feature/docker` | Dockerfile + container config |
| `ci/github-actions` | GitHub Actions workflow |
| `ci/jenkins` | Jenkinsfile pipeline |
| `docs/readme` | Documentation updates |

### Commit Convention

```
<type>: <short description>
```

| Type | Use for |
|------|---------|
| `feat` | New feature or endpoint |
| `fix` | Bug fix |
| `test` | Adding or updating tests |
| `ci` | Pipeline / workflow changes |
| `docs` | Documentation |
| `refactor` | Code restructure, no behaviour change |
| `chore` | Dependency updates, config |

### Example Commit History

```
feat: convert tkinter app to Flask REST API
feat: add SQLite database with init_db()
feat: add client CRUD endpoints
feat: add workout and progress endpoints
test: add 30+ pytest unit tests with in-memory DB
feat: add multi-stage Dockerfile with non-root user
ci: add GitHub Actions three-stage CI/CD pipeline
ci: add Jenkins declarative pipeline (Jenkinsfile)
docs: add professional README with full setup guide
```
