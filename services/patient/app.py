import re

import mysql.connector
import requests
from flask import Flask, jsonify, request
from mysql.connector import IntegrityError
from werkzeug.security import check_password_hash, generate_password_hash

import config


app = Flask(__name__)
HTTP = requests.Session()
HTTP.trust_env = False


# Return errors in the same format used by the Billing Service.
def error_response(status, code, message):
    return jsonify({"error": {"code": code, "message": message}}), status


def get_db_connection():
    return mysql.connector.connect(**config.DB_CONFIG)


def get_json_body():
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        return None
    return body


def public_patient(patient):
    """Remove private fields and make datetime values JSON-safe."""
    patient.pop("password_hash", None)
    if patient.get("created_at") is not None:
        patient["created_at"] = patient["created_at"].isoformat(sep=" ")
    return patient


def validate_registration(data):
    required = ("name", "email", "phone", "password")
    missing = [field for field in required if not data.get(field)]
    if missing:
        return "Missing required fields: " + ", ".join(missing)

    name = data["name"].strip() if isinstance(data["name"], str) else ""
    email = data["email"].strip().lower() if isinstance(data["email"], str) else ""
    phone = data["phone"].strip() if isinstance(data["phone"], str) else ""
    password = data["password"]

    if not name or len(name) > 100:
        return "Name must contain 1 to 100 characters"
    if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email):
        return "Enter a valid email address"
    if not re.fullmatch(r"01\d{9}", phone):
        return "Phone must be 11 digits and start with 01"
    if not isinstance(password, str) or len(password) < 6:
        return "Password must be at least 6 characters"

    return None


def validate_insurance_plan(plan_code):
    """Check a selected plan through Billing, with the required 3-second timeout."""
    if plan_code in (None, ""):
        return None, None

    if not isinstance(plan_code, str):
        return None, error_response(400, "INVALID_PLAN", "Insurance plan code must be text")

    code = plan_code.strip().upper()
    url = f"{config.BILLING_SERVICE_URL}/api/billing/plans/{code}"

    try:
        response = HTTP.get(
            url,
            timeout=config.BILLING_TIMEOUT,
        )
    except requests.RequestException as error:
        app.logger.warning("Request to %s failed: %s", url, error)
        return None, error_response(
            503, "SERVICE_UNAVAILABLE", "Billing service is unavailable"
        )

    if response.status_code == 404:
        return None, error_response(400, "INVALID_PLAN", "Insurance plan not found")
    if response.status_code != 200:
        return None, error_response(
            503, "SERVICE_UNAVAILABLE", "Billing service is unavailable"
        )

    try:
        plan = response.json()
    except ValueError:
        return None, error_response(
            503, "SERVICE_UNAVAILABLE", "Billing service returned an invalid response"
        )

    if not isinstance(plan, dict) or plan.get("plan_code", "").upper() != code:
        return None, error_response(
            503, "SERVICE_UNAVAILABLE", "Billing service returned an invalid response"
        )

    return code, None


@app.errorhandler(404)
def not_found(_error):
    return error_response(404, "NOT_FOUND", "Resource not found")


@app.errorhandler(405)
def method_not_allowed(_error):
    return error_response(405, "METHOD_NOT_ALLOWED", "Method not allowed")


@app.errorhandler(500)
def internal_error(_error):
    return error_response(500, "INTERNAL_ERROR", "Internal server error")


@app.get("/health")
def health():
    return jsonify({"service": "patient", "status": "UP"}), 200


@app.post("/api/patients/register")
def register_patient():
    data = get_json_body()
    if data is None:
        return error_response(400, "INVALID_JSON", "Request body must be a JSON object")

    validation_error = validate_registration(data)
    if validation_error:
        return error_response(400, "VALIDATION_ERROR", validation_error)

    name = data["name"].strip()
    email = data["email"].strip().lower()
    phone = data["phone"].strip()
    password_hash = generate_password_hash(data["password"])

    plan_code, plan_error = validate_insurance_plan(data.get("insurance_plan_code"))
    if plan_error:
        return plan_error

    connection = None
    cursor = None
    try:
        connection = get_db_connection()
        cursor = connection.cursor()
        cursor.execute(
            """
            INSERT INTO patients (name, email, phone, password_hash, insurance_plan_code)
            VALUES (%s, %s, %s, %s, %s)
            """,
            (name, email, phone, password_hash, plan_code),
        )
        connection.commit()
        patient_id = cursor.lastrowid
        return jsonify({
            "message": "Patient registered successfully",
            "patient": {
                "patient_id": patient_id,
                "name": name,
                "email": email,
                "phone": phone,
                "insurance_plan_code": plan_code,
                "completed_visits": 0,
            },
        }), 201
    except IntegrityError:
        if connection is not None:
            connection.rollback()
        return error_response(409, "EMAIL_EXISTS", "A patient with this email already exists")
    except mysql.connector.Error:
        if connection is not None:
            connection.rollback()
        return error_response(503, "DATABASE_UNAVAILABLE", "Database service unavailable")
    finally:
        if cursor is not None:
            cursor.close()
        if connection is not None and connection.is_connected():
            connection.close()


@app.post("/api/patients/login")
def login_patient():
    data = get_json_body()
    if data is None:
        return error_response(400, "INVALID_JSON", "Request body must be a JSON object")

    email = data.get("email")
    password = data.get("password")
    if not isinstance(email, str) or not isinstance(password, str) or not email.strip() or not password:
        return error_response(400, "VALIDATION_ERROR", "Email and password are required")

    connection = None
    cursor = None
    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)
        cursor.execute(
            """
            SELECT patient_id, name, email, phone, password_hash,
                   insurance_plan_code, completed_visits, created_at
            FROM patients WHERE email = %s
            """,
            (email.strip().lower(),),
        )
        patient = cursor.fetchone()
        if patient is None or not check_password_hash(patient["password_hash"], password):
            return error_response(401, "INVALID_CREDENTIALS", "Email or password is incorrect")

        public_patient(patient)
        return jsonify({"message": "Login successful", "patient": patient}), 200
    except mysql.connector.Error:
        return error_response(503, "DATABASE_UNAVAILABLE", "Database service unavailable")
    finally:
        if cursor is not None:
            cursor.close()
        if connection is not None and connection.is_connected():
            connection.close()


@app.get("/api/patients/<int:patient_id>")
def get_patient(patient_id):
    connection = None
    cursor = None
    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)
        cursor.execute(
            """
            SELECT patient_id, name, email, phone, insurance_plan_code,
                   completed_visits, created_at
            FROM patients WHERE patient_id = %s
            """,
            (patient_id,),
        )
        patient = cursor.fetchone()
        if patient is None:
            return error_response(404, "NOT_FOUND", "Patient not found")
        public_patient(patient)
        return jsonify(patient), 200
    except mysql.connector.Error:
        return error_response(503, "DATABASE_UNAVAILABLE", "Database service unavailable")
    finally:
        if cursor is not None:
            cursor.close()
        if connection is not None and connection.is_connected():
            connection.close()


@app.get("/api/patients/<int:patient_id>/appointments")
def get_patient_appointments(patient_id):
    connection = None
    cursor = None
    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)
        cursor.execute(
            """
            SELECT patient_id, name, email, phone, insurance_plan_code,
                   completed_visits
            FROM patients
            WHERE patient_id = %s
            """,
            (patient_id,),
        )
        patient = cursor.fetchone()
        if patient is None:
            return error_response(404, "NOT_FOUND", "Patient not found")
    except mysql.connector.Error:
        return error_response(503, "DATABASE_UNAVAILABLE", "Database service unavailable")
    finally:
        if cursor is not None:
            cursor.close()
        if connection is not None and connection.is_connected():
            connection.close()

    try:
        response = HTTP.get(
            f"{config.APPOINTMENT_SERVICE_URL}/api/appointments",
            params={"patient_id": patient_id},
            timeout=config.APPOINTMENT_TIMEOUT,
        )
        if response.status_code != 200:
            return error_response(
                503,
                "SERVICE_UNAVAILABLE",
                "Appointment service is unavailable",
            )
        appointments = response.json()
    except (requests.RequestException, ValueError) as error:
        app.logger.warning("Request to %s failed: %s", config.APPOINTMENT_SERVICE_URL, error)
        return error_response(
            503,
            "SERVICE_UNAVAILABLE",
            "Appointment service is unavailable",
        )

    if not isinstance(appointments, list):
        return error_response(
            503,
            "SERVICE_UNAVAILABLE",
            "Appointment service is unavailable",
        )

    patient["appointments"] = appointments
    return jsonify(patient), 200


@app.put("/api/patients/<int:patient_id>/visits")
def update_visits(patient_id):

    connection = None
    cursor = None
    try:
        connection = get_db_connection()
        cursor = connection.cursor()
        cursor.execute(
            """
            UPDATE patients
            SET completed_visits = completed_visits + 1
            WHERE patient_id = %s
            """,
            (patient_id,),
        )
        if cursor.rowcount == 0:
            connection.rollback()
            return error_response(404, "NOT_FOUND", "Patient not found")

        connection.commit()
        cursor.execute(
            "SELECT completed_visits FROM patients WHERE patient_id = %s",
            (patient_id,),
        )
        visits = cursor.fetchone()[0]
        return jsonify({
            "message": "Patient visit count updated successfully",
            "patient_id": patient_id,
            "completed_visits": visits,
        }), 200
    except mysql.connector.Error:
        if connection is not None:
            connection.rollback()
        return error_response(503, "DATABASE_UNAVAILABLE", "Database service unavailable")
    finally:
        if cursor is not None:
            cursor.close()
        if connection is not None and connection.is_connected():
            connection.close()


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=config.PATIENT_SERVICE_PORT, debug=False)
