# JobBridge — Recruitment Platform

A full-stack job recruitment application bridging employers and job-seekers through platform-enforced verification.

## Stack
- **Backend:** Python 3.11 · Flask 3.0 · SQLAlchemy · MySQL 8.0 · JWT Auth
- **Frontend:** HTML5 · CSS3 (design tokens) · Vanilla ES6 JavaScript

## Quick Start

### 1. Database
```sql
mysql -u root -p < database/schema.sql
```

### 2. Backend
```bash
cd backend
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env          # fill in real values
python app.py                  # runs on http://localhost:5000
```

### 3. Frontend
Open `frontend/index.html` with VS Code Live Server (port 5500)
or serve via Nginx. Update `API_BASE` in `frontend/js/api.js` if needed.

## Roles
| Role | Key Capabilities |
|------|-----------------|
| employee | Browse jobs, apply, manage profile, get verified |
| employer | Post jobs, manage applicants, browse talent, get verified |
| admin | Review verifications, platform stats, user management |

## Reports
- `reports/JobBridge_Code_Report.docx` — technical code walkthrough
- `reports/JobBridge_Project_Report.docx` — full project documentation
