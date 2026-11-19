# School ERP

Django REST API (`backend/`) + React/Vite/Tailwind SPA (`frontend/`), deployed separately.
One school per install, PostgreSQL 14+, JWT auth.

## What's in it

- **Users**: `staff`, `student`, `parent`. Staff have a role (Super Admin, Principal, Teacher, Accountant, or your own).
- **Menu permissions**: per role and per screen, View / Add / Edit / Delete, enforced in the API and the UI.
- **All 20 modules** have entry forms, lists, search, filters, CSV export and approve/post actions where they apply:
  admissions, students, accounting (vouchers, budgets, fees, trial balance / income statement / balance sheet),
  HR & attendance, payroll entries, HR reports, inventory (with live stock), email log, HR settings,
  basic settings, student attendance, calendar, library (with fines), incidents, meetings, activities,
  cafeteria, grade book (marks → check → HOK → HOA approval).
- **Academic calendar** on every dashboard: events, exams, result dates and holidays (staff also see meetings and activities).
- 252 of 299 screens are live. The rest (salary processing, bank files, approval engine, system config) show "coming soon".

## Run it (first time)

### 1. Prerequisites
Python 3.11+, Node 20+, PostgreSQL 14+.

### 2. Database
Create a database, e.g. in pgAdmin: **Databases → Create → Database**, name `school_erp`, owner your user.

### 3. Backend
```bash
cd backend
python3 -m venv venv
source venv/bin/activate            # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env                # Windows: copy .env.example .env
```
Edit `.env` → `DB_NAME`, `DB_USER`, `DB_PASSWORD` to match your database. Then:
```bash
python manage.py migrate
python manage.py setup_erp --username admin --password admin123
python manage.py runserver
```

### 4. Demo data (pick one)
- **pgAdmin**: open Query Tool on `school_erp`, load `backend/demo_data/school_erp_demo_data.sql`, press Execute (F5).
- **Command line**: `python manage.py seed_demo --flush`

Both **empty the ERP data tables first** (users, roles and menus are kept).

### 5. Frontend (second terminal)
```bash
cd frontend
npm install
npm run dev
```
Open http://localhost:5173 and sign in as `admin` / `admin123`.

## Updating an existing install
After replacing the code:
```bash
cd backend && source venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_menus          # refreshes menu paths and "built" flags
cd ../frontend && npm install
```

## Tests
`cd backend && python manage.py test apps` (27 tests, uses the demo data).

## How it's built

### Backend: declarative resources
Each module lists its tables in `apps/<module>/api.py`:
```python
Resource(
    "employees", Employee,
    menu=["hr-and-attendance.employee.employee-list", "hr-and-attendance.employee.create-employee"],
    search=["employee_id", "first_name", "phone"],
    filters={"designation": ["exact"], "status": ["exact"], "join_date": ["gte", "lte"]},
    transitions={"release": release_employee, "reappoint": {"status": "active"}},
)
```
That gives list/search/filter/create/update/delete, `POST /<id>/release/` actions, readable `*_label` / `*_display`
fields, model `clean()` validation, and permission checks. Access is allowed if the role has the flag on **any** listed screen.

| App | Contents |
|---|---|
| `core` | `LookupItem` (designations, units, banks, fee heads, ... one table), `/api/options/` dropdowns, resource framework |
| `accounts`, `menus` | users, roles, menu tree, permissions |
| `academics` | sessions, classes, sections, subject types, subjects |
| `hr` | employees, shifts, holidays, leave, attendance, increments, payroll adjustments, loans |
| `students` | students, attendance, leave, documents, pickup people, worksheets, forms, subject assignment |
| `admissions` | enquiries, applications |
| `accounting` | chart of accounts, vouchers (post/unpost), budgets, fee structure, schedules, fee collection, financial reports |
| `inventory` | suppliers, items (stock on hand), stock transactions (requisition, PO, GRR, issue, return, sale, adjustment) |
| `library` | books (available copies), issues/returns/fines |
| `campus` | calendar events + feed, exams, marks & grades, comment bank, teacher assignments, activities, cafeteria, incidents, meetings, email log |

### Frontend: screen registry
Every staff menu points to `/m/<module>/<screen>`. `src/pages/ResourcePage.jsx` looks the menu code up in
`src/screens/*.jsx` and renders `CrudPage` with that config (columns, form fields, filters, row actions,
fixed params like `{ voucher_type: 'cash_payment' }`). Reports reuse the same data with `readOnly` and preset filters.

### Adding a screen
1. Backend: add a model, then a `Resource(...)` in the app's `api.py` with the menu codes it serves; `makemigrations`, `migrate`.
2. `python manage.py seed_menus` marks those menus as built.
3. Frontend: add `'menu.code': { endpoint, columns, fields, filters }` in the module's `src/screens/*.jsx`.

## API quick reference
| Endpoint | |
|---|---|
| `POST /api/auth/login/`, `/refresh/`, `GET /api/auth/me/` | auth, sidebar, permissions |
| `GET /api/options/?include=students,employees,lk.designation` | dropdown data |
| `GET /api/campus/calendar/?start=2026-11-01&end=2026-11-30` | merged calendar feed |
| `GET /api/accounting/reports/{trial-balance,income-statement,balance-sheet}/?start=&end=` | financial reports |
| `/api/<app>/<resource>/` | CRUD, `?search=`, `?<field>=`, `?<date>__gte=`, `?ordering=`, `?page=`, `?page_size=` |

## Production
`DEBUG=False`, real `SECRET_KEY`, `ALLOWED_HOSTS`, `CORS_ALLOWED_ORIGINS`; gunicorn + nginx; `collectstatic`;
build the frontend with `VITE_API_URL=https://api.yourschool.com npm run build` and serve `dist/` with SPA fallback.
