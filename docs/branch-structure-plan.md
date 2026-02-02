# Git Branch Structure Plan

## Main Branch
**Purpose**: Contains only essential project files and acts as integration point
**Files to commit**:
- `.gitignore`
- `LICENSE`
- `README.md`
- `.env.example`

## Feature Branches

### 1. `backend`
**Purpose**: Django backend application
**Files to include**:
- `backend/` (entire directory)
- Backend-specific test files from root:
  - `test_system.py`
  - `test_dashboard.py`
  - `test_registration.py`
  - `test_valid_registration.py`
  - `test_preferences.py`
  - `generate_dashboard_data.py`

### 2. `frontend`
**Purpose**: React frontend application
**Files to include**:
- `frontend/` (entire directory)
- Frontend-specific test files from root:
  - `test_frontend_registration.py`

### 3. `infrastructure`
**Purpose**: Docker, nginx, deployment configurations
**Files to include**:
- `docker-compose.yml`
- `docker-compose.dev.yml`
- `nginx/`
- `scripts/`
- `.github/` (CI/CD workflows)

### 4. `documentation`
**Purpose**: All project documentation
**Files to include**:
- `CLAUDE.md`
- `PRODUCT_SUMMARY.md`
- `PRODUCTION_CHECKLIST.md`
- `POLAR_INTEGRATION.md`
- `README_AI_SETUP.md`
- `docs/`

### 5. `e2e-tests`
**Purpose**: End-to-end testing
**Files to include**:
- `e2e/`

## Merge Strategy
1. First, establish main branch with core files
2. Create each feature branch from main
3. Add respective files to each branch
4. Merge branches back to main in order:
   - documentation → main
   - backend → main
   - frontend → main
   - infrastructure → main
   - e2e-tests → main

## Commit Message Convention
- feat: New feature
- fix: Bug fix
- docs: Documentation changes
- chore: Maintenance tasks
- test: Testing related changes
- refactor: Code refactoring
- style: Code style changes