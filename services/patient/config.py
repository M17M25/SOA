import os

# Set your assigned team number T (update once received)
TEAM_T = int(os.getenv("TEAM_T", "0"))

# Service port and base URLs
SERVICE_NAME = "patient"
HOST = os.getenv("PATIENT_HOST", "0.0.0.0")
PORT = int(os.getenv("PATIENT_PORT", "5004"))

BILLING_SERVICE_URL = os.getenv("BILLING_SERVICE_URL", "http://localhost:5003")
APPOINTMENT_SERVICE_URL = os.getenv("APPOINTMENT_SERVICE_URL", "http://localhost:5001")
REQUEST_TIMEOUT = 3

# MySQL database configuration (database: clinic_system)
DB_CONFIG = {
    "host": os.getenv("DB_HOST", "localhost"),
    "port": int(os.getenv("DB_PORT", "3306")),
    "user": os.getenv("DB_USER", "clinic_user"),
    "password": os.getenv("DB_PASSWORD", "choose_a_password"),
    "database": os.getenv("DB_NAME", "clinic_system"),
}
