# Blood Donation System (Flask + File Storage)

College-project friendly blood donation app with:
- Python Flask backend
- Multi-page frontend (Home/Login/Register/Search/Dashboard/Admin)
- Session auth (no JWT)
- JSON file storage instead of database

Data is stored in: `data/store.json`

## 1. Run Locally

### Prerequisites
- Python 3.10+

### Steps
1. Open terminal in project root:
   ```bash
   cd "/home/teet/Desktop/Blood Donation Sys"
   ```
2. Create and activate virtual env:
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   ```
3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
4. Start app:
   ```bash
   python app.py
   ```
5. Open in browser:
   - `http://127.0.0.1:5000/home`

### Demo Accounts
- Donor: `donor@demo.com` / `donor123`
- Requester: `requester@demo.com` / `req123`
- Admin: `admin@demo.com` / `admin123`

## 2. Deploy on Render

You can deploy either using `render.yaml` (Blueprint) or manual setup.

### Option A: Blueprint (recommended)
1. Push this project to GitHub.
2. In Render dashboard: `New` -> `Blueprint`.
3. Connect your repo.
4. Render will read `render.yaml` and create service.
5. Click `Apply`.

### Option B: Manual Web Service
1. Push project to GitHub.
2. In Render: `New` -> `Web Service`.
3. Select repo and use:
   - Runtime: `Python`
   - Build Command: `pip install -r requirements.txt`
   - Start Command: `gunicorn app:app`
4. Add env var:
   - `SECRET_KEY` = any random string
5. Deploy.

## 3. Important Note About File Storage on Render

`data/store.json` works for demo projects, but Render disk on free plans is ephemeral. This means data can reset on restart/redeploy.

If you need persistence later, move to:
- Render Persistent Disk, or
- a small database (Postgres/SQLite on persistent disk).

## 4. Routes

Frontend pages:
- `/home`
- `/login`
- `/register`
- `/search`
- `/dashboard`
- `/admin`

Backend APIs:
- `POST /api/auth/login`
- `POST /api/auth/register`
- `POST /api/auth/logout`
- `GET /api/auth/me`
- `GET /api/donors/search`
- `GET /api/donor/profile`
- `PUT /api/donor/profile`
- `POST /api/requests`
- `GET /api/requests/mine`
- `GET /api/admin/requests`
- `GET /api/admin/donors`
- `GET /api/admin/overview`
- `GET /api/admin/inventory`
- `PUT /api/admin/inventory`
- `GET /api/admin/reports`
- `PATCH /api/admin/requests/<id>/status`

## 5. DFD Diagrams (draw.io)

DFD diagrams are maintained in: `dfd/blood_donation_dfd.drawio`
