TEAM_NUMBER = 21

CLINIC_NAME = "MediBook-" + str(TEAM_NUMBER)
BOOKING_FEE = 20 + TEAM_NUMBER
LOYALTY_THRESHOLD = 3 + (TEAM_NUMBER % 3)

DB_CONFIG = {
    "host": "localhost",
    "port": 3306,
    "database": "clinic_system",
    "user": "clinic_user",
    "password": "clinic_pass_123",
}
