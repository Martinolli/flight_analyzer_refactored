# Flight Analyzer (Refactored)

This repository contains a refactored Flight Data Analyzer with a Python backend and a JavaScript frontend. This README walks you through initializing the GitHub repository, setting up environments, and pushing your first commit.

> Note: Some provided files are placeholders (e.g., empty `requirements.txt`, `package.json`). The steps below still apply and will keep your repo clean and ready to evolve.

---

## 1) Initialize the local git repository

From the repository root (`flight_analyzer_refactored`):

```powershell
# Initialize git and set default branch
git init
git checkout -b main

# Optional: set your local identity for this repo
# (omit if you have global git config already)
git config user.name "Your Name"
git config user.email "your.email@example.com"
```

### .gitignore and .env handling

- A root `.gitignore` is included. It ignores Python/Node build artifacts and any `.env` files by default.
- Example environment files are provided:
  - `backend/.env.example`
  - `frontend/.env.example`

Create your real env files locally (these are untracked by git):

```powershell
Copy-Item backend/.env.example backend/.env
Copy-Item frontend/.env.example frontend/.env
```

Then edit the new `.env` files with your actual secrets.

---

## 2) Create the GitHub repository

You can create the repo either via the GitHub CLI or on the web.

### Option A: GitHub CLI (recommended)

```powershell
# If you haven't installed GitHub CLI: https://cli.github.com/
# Log in once
gh auth login

# Create a new private repo under your user (adjust flags as desired)
# Replace "flight_analyzer_refactored" if you want a different remote name
gh repo create flight_analyzer_refactored --private --source . --remote origin --push
```

This will create the repo on GitHub, set `origin` to that remote, and push `main`.

### Option B: Web UI

1. Go to `https://github.com/new`
2. Set Repository name: `flight_analyzer_refactored` (or your preferred name)
3. Choose Private or Public
4. Do NOT initialize with README, .gitignore, or license (we already have them locally)
5. Create repository

Then connect your local repo to the new remote and push:

```powershell
# Replace the URL below with the one GitHub shows you
git remote add origin https://github.com/<your-username>/flight_analyzer_refactored.git

git add .
git commit -m "chore: initialize repo with ignores and env examples"

git push -u origin main
```

---

## 3) Set up local development environments

The project has two parts:

- Backend (Python) at `backend/`
- Frontend (JavaScript) at `frontend/`

> Adjust versions as needed. If `python` isn’t on PATH on Windows, try `py -3` instead of `python`.

### Backend (Python)

```powershell
cd backend

# Create and activate a virtual environment
python -m venv .venv
. .venv/Scripts/Activate.ps1

# Install dependencies (file may be empty initially)
pip install --upgrade pip
if (Test-Path requirements.txt) { pip install -r requirements.txt }

# Create your local env file if you haven't already
if (-not (Test-Path .env)) { Copy-Item .env.example .env }

# Typical run command if using Uvicorn/FastAPI (adjust to your app)
# uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### Frontend (Node.js)

Use Node.js 18+ or 20 LTS.

```powershell
cd frontend

# If package.json exists, install dependencies
if (Test-Path package.json) {
  npm install
} else {
  # Initialize a package.json if starting from scratch
  npm init -y
}

# Create your local env file if you haven't already
if (-not (Test-Path .env)) { Copy-Item .env.example .env }

# Typical dev server commands (adjust to your tooling)
# npm run dev    # Vite
# npm start      # Create React App / Next
```

---

## 4) Using Docker (optional)

Both `backend/` and `frontend/` include Dockerfiles. `.dockerignore` files are included to keep images slim.

### Build and run backend

```powershell
cd backend
# Build (replace tag as desired)
docker build -t flight-backend:dev .
# Run
# docker run --rm -p 8000:8000 --env-file .env flight-backend:dev
```

### Build and run frontend

```powershell
cd frontend
# Build (replace tag as desired)
docker build -t flight-frontend:dev .
# Run (adjust port if your dev server uses a different one)
# docker run --rm -p 3000:3000 --env-file .env flight-frontend:dev
```

---

## 5) Recommended GitHub settings (after first push)

- Protect `main` branch: require PR reviews before merging, block force pushes
- Add collaborators and set team permissions if applicable
- Optionally set up CI later (lint, type-check, tests, build)

---

## 6) Daily workflow

```powershell
# Pull latest
git pull --rebase origin main

# Create a feature branch
git switch -c feat/some-change

# Make changes, then commit and push
git add -A
git commit -m "feat: describe your change"
git push -u origin HEAD

# Open a PR
# gh pr create --fill
```

---

## Troubleshooting

- If line endings flip/flop on Windows, this repo includes a `.gitattributes` that normalizes text files.
- If Docker builds are slow/huge, check `.dockerignore` covers large folders like `node_modules`, `.venv`, `__pycache__`.
- If `python` command isn’t found on Windows, try `py -3`.
