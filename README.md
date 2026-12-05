# MediBook

MediBook is a five-service clinic appointment system for IS434 SOA.

## Team setup

Set `TEAM_NUMBER` in every service and the web app to the team's assigned number:

- Clinic name: `MediBook-{TEAM_NUMBER}`
- Booking fee: `20 + TEAM_NUMBER`
- Loyalty threshold: `3 + (TEAM_NUMBER mod 3)`

Member 1 currently uses `TEAM_NUMBER = 1` as a placeholder. Replace it before submission.

## Database setup

Run these SQL files in MySQL 8.0:

```sql
SOURCE database/schema.sql;
SOURCE database/sample_data.sql;
```

The sample setup creates 5 doctors, 20 slots, 3 insurance plans, and the limited `clinic_user` account.

Do not insert patients into `sample_data.sql`; the Patient Service creates and hashes them through its API.

## Run the Member 1 services

```powershell
python -m pip install -r services/billing/requirements.txt

python services/billing/app.py
python services/appointment/app.py
python services/notification/app.py
```

Ports:

- Appointment: 5001
- Billing: 5003
- Notification: 5005

Health checks:

- `http://localhost:5001/health`
- `http://localhost:5003/health`
- `http://localhost:5005/health`

Billing plan lookup: `http://localhost:5003/api/billing/plans/GOLD`

                                                                    

