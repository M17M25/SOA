# Patient Service configuration
TEAM_NUMBER = 21

DB_CONFIG = {
    "host": "localhost",
    "port": 3306,
    "database": "clinic_system",
    "user": "clinic_user",
    "password": "clinic_pass_123",
}

BILLING_SERVICE_URL = "http://127.0.0.1:5003"
BILLING_TIMEOUT = 3
APPOINTMENT_SERVICE_URL = "http://127.0.0.1:5001"
APPOINTMENT_TIMEOUT = 3
PATIENT_SERVICE_PORT = 5004
