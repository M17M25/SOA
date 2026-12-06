# MediBook Patient Service

The Patient Service uses Flask and runs on port `5004`.

## 1. Install dependencies (Windows PowerShell)

Run these commands from the repository root:

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
py -m pip install -r services/patient/requirements.txt
```

If PowerShell blocks activation, run this once in the same terminal and activate again:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

## 2. Start the required services

Start MySQL in XAMPP, then make sure the database setup scripts have been run in this order:

```sql
SOURCE database/schema.sql;
SOURCE database/sample_data.sql;
```

Start the Billing Service in a separate terminal because registration checks selected insurance plans through Billing:

```powershell
py services/billing/app.py
```

Then start the Patient Service in another terminal:

```powershell
py services/patient/app.py
```

The Patient Service is available at `http://localhost:5004`.

## 3. Endpoints

| Method | URL | Purpose |
|---|---|---|
| GET | `/health` | Service health |
| POST | `/api/patients/register` | Create a patient |
| POST | `/api/patients/login` | Check patient credentials |
| GET | `/api/patients/{id}` | Return public patient details |
| PUT | `/api/patients/{id}/visits` | Increase completed visits by one |

### Register patient

Send JSON to `POST http://localhost:5004/api/patients/register`:

```json
{
  "name": "Ahmed Ali",
  "email": "ahmed@example.com",
  "phone": "01012345678",
  "password": "secret123",
  "insurance_plan_code": "BASIC"
}
```

Use `null` or omit `insurance_plan_code` for no insurance plan. Valid plan codes are checked by calling Billing's `/api/billing/plans/{code}` endpoint with a 3-second timeout. A Billing failure returns HTTP 503.

### Login

Send JSON to `POST http://localhost:5004/api/patients/login`:

```json
{
  "email": "ahmed@example.com",
  "password": "secret123"
}
```

### Get patient

Open `GET http://localhost:5004/api/patients/1`.

### Update visits

Send `PUT http://localhost:5004/api/patients/1/visits` to increment patient 1's visit count.

This increments `completed_visits` by one.

## 4. Three test patients

Register these separately through the API. Do not insert them directly into `sample_data.sql`.

```json
{
  "name": "Ahmed Ali",
  "email": "ahmed.test@example.com",
  "phone": "01012345678",
  "password": "secret123",
  "insurance_plan_code": "BASIC"
}
```

```json
{
  "name": "Mariam Hassan",
  "email": "mariam.test@example.com",
  "phone": "01123456789",
  "password": "mariam123",
  "insurance_plan_code": "GOLD"
}
```

```json
{
  "name": "Omar Samir",
  "email": "omar.test@example.com",
  "phone": "01234567890",
  "password": "omar1234",
  "insurance_plan_code": null
}
```

The database stores Werkzeug password hashes. API responses never include `password_hash`.

## Configuration

Edit `config.py` if your MySQL settings differ. The current configuration uses the shared project's `clinic_user` account and the Billing Service URL `http://localhost:5003`.
