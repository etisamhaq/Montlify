# Git Commit Plan for AI Writing Platform

## Commit Order and Structure

### 1. Initial Setup & Configuration
- `.gitignore`
- `LICENSE`
- `README.md`
- `.env.example`

### 2. Documentation
- `CLAUDE.md`
- `PRODUCT_SUMMARY.md`
- `PRODUCTION_CHECKLIST.md`
- `POLAR_INTEGRATION.md`
- `README_AI_SETUP.md`
- `docs/`

### 3. Infrastructure & DevOps
- `docker-compose.yml`
- `docker-compose.dev.yml`
- `nginx/`
- `scripts/`
- `.github/`

### 4. Backend Core
- `backend/core/`
- `backend/manage.py`
- `backend/requirements.txt`
- `backend/pytest.ini`
- `backend/Dockerfile`
- `backend/Dockerfile.dev`
- `backend/setup.sh`

### 5. Backend Apps - Authentication
- `backend/accounts/`

### 6. Backend Apps - API Base
- `backend/api/`

### 7. Backend Apps - Payments
- `backend/payments/`

### 8. Backend Apps - Tools
- `backend/tools/`

### 9. Backend Apps - Research
- `backend/research/`

### 10. Backend Apps - Monitoring
- `backend/monitoring/`

### 11. Backend Templates & Static
- `backend/templates/`
- `backend/staticfiles/` (if any non-ignored files)
- `backend/mediafiles/` (if any non-ignored files)

### 12. Backend Tests & Utils
- `backend/tests/`
- `backend/init_db.py`
- `backend/test_*.py`

### 13. Frontend Core
- `frontend/package.json`
- `frontend/package-lock.json`
- `frontend/tsconfig.json`
- `frontend/tailwind.config.js`
- `frontend/postcss.config.js`
- `frontend/nginx.conf`
- `frontend/Dockerfile`
- `frontend/README.md`

### 14. Frontend Public Assets
- `frontend/public/`

### 15. Frontend Source - Core
- `frontend/src/index.tsx`
- `frontend/src/index.css`
- `frontend/src/App.tsx`
- `frontend/src/App.css`
- `frontend/src/App.test.tsx`
- `frontend/src/setupTests.ts`
- `frontend/src/reportWebVitals.ts`
- `frontend/src/react-app-env.d.ts`

### 16. Frontend Source - Types & Utils
- `frontend/src/types/`
- `frontend/src/utils/`
- `frontend/src/hooks/`

### 17. Frontend Source - Services & Store
- `frontend/src/services/`
- `frontend/src/store/`
- `frontend/src/contexts/`

### 18. Frontend Source - Components
- `frontend/src/components/` (excluding tools)

### 19. Frontend Source - Tool Components
- `frontend/src/components/tools/`

### 20. Frontend Source - Pages
- `frontend/src/pages/`

### 21. Frontend Source - Assets
- `frontend/src/assets/`
- `frontend/src/logo.svg`

### 22. Frontend Tests
- `frontend/src/__tests__/`

### 23. E2E Tests
- `e2e/`

### 24. Root Test Files
- `test_*.py` (in root)
- `generate_dashboard_data.py`