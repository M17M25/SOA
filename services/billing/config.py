TEAM_NUMBER = 21

CLINIC_NAME = "MediBook-" + str(TEAM_NUMBER)
BOOKING_FEE = 20.00 + TEAM_NUMBER
LOYALTY_THRESHOLD = 3 + (TEAM_NUMBER % 3)
LOYALTY_DISCOUNT_RATE = 0.10
DOCTOR_SERVICE_URL = "http://localhost:5002"
PATIENT_SERVICE_URL = "http://localhost:5004"
REQUEST_TIMEOUT = 3

DB_CONFIG = {
    "host": "localhost",
    "port": 3306,
    "database": "clinic_system",
    "user": "clinic_user",
    "password": "clinic_pass_123",
}
