import re
from datetime import datetime
from flask import Flask, jsonify, request
import mysql.connector
from mysql.connector import Error
import requests
from werkzeug.security import check_password_hash, generate_password_hash

import config

app = Flask(__name__)

PHONE_REGEX = re.compile(r"^01\d{9}$")


def error_response(status_code: int, code: str, message: str):
    return jsonify({"error": {"code": code, "message": message}}), status_code


def get_db_connection():
    return mysql.connector.connect(**config.DB_CONFIG)


def format_created_at(value):
    if value is None:
        return None
    if isinstance(value, datetime):
        return value.isoformat(sep=" ", timespec="seconds")
    return str(value)


def serialize_patient(row: dict) -> dict:
    return {
        "patient_id": int(row["patient_id"]),
        "name": row["name"],
        "email": row["email"],
        "phone": row["phone"],
        "insurance_plan_code": row["insurance_plan_code"],
        "completed_visits": int(row["completed_visits"]),
        "created_at": format_created_at(row.get("created_at")),
    }


def fetch_patient_by_id(patient_id: int):
    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            """
            SELECT patient_id, name, email, phone, insurance_plan_code, completed_visits, created_at
            FROM patients
            WHERE patient_id = %s
            """,
            (patient_id,),
        )
        return cursor.fetchone()
    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None and conn.is_connected():
            conn.close()


def validate_registration_payload(data: dict):
    if not isinstance(data, dict):
        return "Request body must be valid JSON"

    name = data.get("name")
    email = data.get("email")
    phone = data.get("phone")
    password = data.get("password")
    plan_code = data.get("insurance_plan_code")

    if not isinstance(name, str) or not name.strip():
        return "name is required and must not be empty"

    if not isinstance(email, str) or "@" not in email or not email.strip():
        return "email must be a valid address containing @"

    if not isinstance(phone, str) or not PHONE_REGEX.match(phone.strip()):
        return "phone must be an 11-digit number starting with 01"

    if not isinstance(password, str) or len(password) < 6:
        return "password must be at least 6 characters long"

    if plan_code is not None and plan_code != "":
        if not isinstance(plan_code, str):
            return "insurance_plan_code must be a string"

    return None


def verify_insurance_plan(plan_code: str):
    """
    Calls Billing GET /api/billing/plans/{plan_code} with timeout=3.
    Returns (True, None) if valid, or (False, error_tuple) otherwise.
    """
    url = f"{config.BILLING_SERVICE_URL.rstrip('/')}/api/billing/plans/{plan_code}"
    try:
        resp = requests.get(url, timeout=config.REQUEST_TIMEOUT)
    except requests.RequestException:
        return False, error_response(
            503,
            "SERVICE_UNAVAILABLE",
            "Billing service is unavailable while verifying insurance plan",
        )

    if resp.status_code == 200:
        return True, None
    if resp.status_code == 404:
        return False, error_response(
            400,
            "VALIDATION_ERROR",
            f"Insurance plan '{plan_code}' does not exist",
        )
    if resp.status_code >= 500:
        return False, error_response(
            503,
            "SERVICE_UNAVAILABLE",
            "Billing service returned an error while verifying insurance plan",
        )

    return False, error_response(
        400,
        "VALIDATION_ERROR",
        f"Invalid insurance plan '{plan_code}'",
    )


@app.get("/health")
def health():
    return jsonify({"service": config.SERVICE_NAME, "status": "UP"}), 200


@app.post("/api/patients/register")
def register_patient():
    data = request.get_json(silent=True)
    validation_err = validate_registration_payload(data)
    if validation_err:
        return error_response(400, "VALIDATION_ERROR", validation_err)

    name = data["name"].strip()
    email = data["email"].strip().lower()
    phone = data["phone"].strip()
    password = data["password"]

    raw_plan = data.get("insurance_plan_code")
    insurance_plan_code = None
    if isinstance(raw_plan, str) and raw_plan.strip():
        insurance_plan_code = raw_plan.strip().upper()
        ok, plan_err = verify_insurance_plan(insurance_plan_code)
        if not ok:
            return plan_err

    password_hash = generate_password_hash(password)

    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        cursor.execute("SELECT patient_id FROM patients WHERE email = %s", (email,))
        if cursor.fetchone() is not None:
            return error_response(409, "EMAIL_EXISTS", f"Email '{email}' is already registered")

        cursor.execute(
            """
            INSERT INTO patients (name, email, phone, password_hash, insurance_plan_code, completed_visits)
            VALUES (%s, %s, %s, %s, %s, 0)
            """,
            (name, email, phone, password_hash, insurance_plan_code),
        )
        conn.commit()

        new_id = cursor.lastrowid
        cursor.execute(
            """
            SELECT patient_id, name, email, phone, insurance_plan_code, completed_visits, created_at
            FROM patients
            WHERE patient_id = %s
            """,
            (new_id,),
        )
        created_row = cursor.fetchone()
        return jsonify(serialize_patient(created_row)), 201

    except Error as exc:
        if conn is not None and conn.is_connected():
            conn.rollback()
        if getattr(exc, "errno", None) == 1062:
            return error_response(409, "EMAIL_EXISTS", f"Email '{email}' is already registered")
        return error_response(503, "SERVICE_UNAVAILABLE", "Database error during patient registration")
    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None and conn.is_connected():
            conn.close()


@app.post("/api/patients/login")
def login_patient():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return error_response(400, "VALIDATION_ERROR", "Request body must be valid JSON")

    email = data.get("email")
    password = data.get("password")

    if not isinstance(email, str) or not email.strip() or not isinstance(password, str) or not password:
        return error_response(400, "VALIDATION_ERROR", "email and password are required")

    normalized_email = email.strip().lower()

    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            """
            SELECT patient_id, name, email, password_hash
            FROM patients
            WHERE email = %s
            """,
            (normalized_email,),
        )
        user = cursor.fetchone()

        if user is None or not check_password_hash(user["password_hash"], password):
            return error_response(401, "INVALID_CREDENTIALS", "Invalid email or password")

        return jsonify({"patient_id": int(user["patient_id"]), "name": user["name"]}), 200

    except Error:
        return error_response(503, "SERVICE_UNAVAILABLE", "Database error during login")
    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None and conn.is_connected():
            conn.close()


@app.get("/api/patients/<int:patient_id>")
def get_patient(patient_id: int):
    if patient_id <= 0:
        return error_response(400, "VALIDATION_ERROR", "patient_id must be a positive integer")

    try:
        row = fetch_patient_by_id(patient_id)
        if row is None:
            return error_response(404, "NOT_FOUND", f"Patient {patient_id} not found")
        return jsonify(serialize_patient(row)), 200
    except Error:
        return error_response(503, "SERVICE_UNAVAILABLE", "Database error fetching patient")


@app.put("/api/patients/<int:patient_id>/visits")
def increment_patient_visits(patient_id: int):
    if patient_id <= 0:
        return error_response(400, "VALIDATION_ERROR", "patient_id must be a positive integer")

    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        cursor.execute(
            """
            UPDATE patients
            SET completed_visits = completed_visits + 1
            WHERE patient_id = %s
            """,
            (patient_id,),
        )
        if cursor.rowcount == 0:
            conn.rollback()
            return error_response(404, "NOT_FOUND", f"Patient {patient_id} not found")

        conn.commit()

        cursor.execute(
            """
            SELECT patient_id, name, email, phone, insurance_plan_code, completed_visits, created_at
            FROM patients
            WHERE patient_id = %s
            """,
            (patient_id,),
        )
        updated_row = cursor.fetchone()
        return jsonify(serialize_patient(updated_row)), 200

    except Error:
        if conn is not None and conn.is_connected():
            conn.rollback()
        return error_response(503, "SERVICE_UNAVAILABLE", "Database error updating completed visits")
    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None and conn.is_connected():
            conn.close()


@app.errorhandler(404)
def handle_not_found(_err):
    return error_response(404, "NOT_FOUND", "Endpoint not found")


@app.errorhandler(405)
def handle_method_not_allowed(_err):
    return error_response(405, "METHOD_NOT_ALLOWED", "Method not allowed")


@app.errorhandler(500)
def handle_internal_error(_err):
    return error_response(500, "INTERNAL_SERVER_ERROR", "Unexpected server error")


if __name__ == "__main__":
    app.run(host=config.HOST, port=config.PORT, debug=True)
