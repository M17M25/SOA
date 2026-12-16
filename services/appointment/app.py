from datetime import datetime

from flask import Flask, jsonify, request
import mysql.connector
import requests

import config

app = Flask(__name__)


def error_response(status, code, message):
    return jsonify({"error": {"code": code, "message": message}}), status


def get_db_connection():
    return mysql.connector.connect(**config.DB_CONFIG)


def format_timestamp(value):
    if value is None:
        return None
    if isinstance(value, datetime):
        return value.isoformat(sep=" ", timespec="seconds")
    return str(value)


def serialize_appointment(row, notification_status=None):
    body = {
        "appointment_id": int(row["appointment_id"]),
        "patient_id": int(row["patient_id"]),
        "doctor_id": int(row["doctor_id"]),
        "slot_id": int(row["slot_id"]),
        "reason": row["reason"],
        "status": row["status"],
        "created_at": format_timestamp(row.get("created_at")),
        "updated_at": format_timestamp(row.get("updated_at")),
    }
    if notification_status is not None:
        body["notification_status"] = notification_status
    return body


def positive_int(value):
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        return None
    return value


def call_service(method, url, payload=None):
    try:
        return requests.request(method, url, json=payload, timeout=config.REQUEST_TIMEOUT), None
    except requests.RequestException:
        return None, "unavailable"


def load_patient(patient_id):
    url = f"{config.PATIENT_SERVICE_URL}/api/patients/{patient_id}"
    response, failure = call_service("GET", url)
    if failure or response is None:
        return None, error_response(503, "SERVICE_UNAVAILABLE", "Patient service is unavailable")
    if response.status_code == 404:
        return None, error_response(404, "NOT_FOUND", f"Patient {patient_id} not found")
    if response.status_code != 200:
        return None, error_response(503, "SERVICE_UNAVAILABLE", "Patient service is unavailable")
    return response.json(), None


def load_slot(slot_id):
    url = f"{config.DOCTOR_SERVICE_URL}/api/slots/{slot_id}"
    response, failure = call_service("GET", url)
    if failure or response is None:
        return None, error_response(503, "SERVICE_UNAVAILABLE", "Doctor service is unavailable")
    if response.status_code == 404:
        return None, error_response(404, "NOT_FOUND", f"Slot {slot_id} not found")
    if response.status_code != 200:
        return None, error_response(503, "SERVICE_UNAVAILABLE", "Doctor service is unavailable")
    return response.json(), None


def load_doctor(doctor_id):
    url = f"{config.DOCTOR_SERVICE_URL}/api/doctors/{doctor_id}"
    response, failure = call_service("GET", url)
    if failure or response is None:
        return None, error_response(503, "SERVICE_UNAVAILABLE", "Doctor service is unavailable")
    if response.status_code == 404:
        return None, error_response(404, "NOT_FOUND", f"Doctor {doctor_id} not found")
    if response.status_code != 200:
        return None, error_response(503, "SERVICE_UNAVAILABLE", "Doctor service is unavailable")
    try:
        doctor = response.json()
    except ValueError:
        return None, error_response(503, "SERVICE_UNAVAILABLE", "Doctor service returned invalid data")
    if not isinstance(doctor, dict) or not {"doctor_id", "name", "room"}.issubset(doctor):
        return None, error_response(503, "SERVICE_UNAVAILABLE", "Doctor service returned invalid data")
    return doctor, None


def reserve_slot(slot_id):
    url = f"{config.DOCTOR_SERVICE_URL}/api/slots/{slot_id}/reserve"
    response, failure = call_service("PUT", url)
    if failure or response is None:
        return error_response(503, "SERVICE_UNAVAILABLE", "Doctor service is unavailable")
    if response.status_code == 409:
        return error_response(409, "SLOT_NOT_AVAILABLE", f"Slot {slot_id} is not available")
    if response.status_code == 404:
        return error_response(404, "NOT_FOUND", f"Slot {slot_id} not found")
    if response.status_code != 200:
        return error_response(503, "SERVICE_UNAVAILABLE", "Doctor service is unavailable")
    return None


def release_slot(slot_id):
    url = f"{config.DOCTOR_SERVICE_URL}/api/slots/{slot_id}/release"
    call_service("PUT", url)


def mark_cancelled(appointment_id):
    connection = None
    cursor = None
    try:
        connection = get_db_connection()
        cursor = connection.cursor()
        cursor.execute(
            "UPDATE appointments SET status = 'CANCELLED' WHERE appointment_id = %s",
            (appointment_id,),
        )
        connection.commit()
    except mysql.connector.Error:
        if connection is not None and connection.is_connected():
            connection.rollback()
    finally:
        if cursor is not None:
            cursor.close()
        if connection is not None and connection.is_connected():
            connection.close()


def create_invoice(appointment_id, patient_id, doctor_id, patient):
    url = f"{config.BILLING_SERVICE_URL}/api/billing/invoices"
    payload = {
        "appointment_id": appointment_id,
        "patient_id": patient_id,
        "doctor_id": doctor_id,
        "insurance_plan_code": patient.get("insurance_plan_code"),
        "completed_visits": patient.get("completed_visits"),
    }
    response, failure = call_service("POST", url, payload)
    if failure or response is None or response.status_code not in (200, 201):
        return None, error_response(503, "SERVICE_UNAVAILABLE", "Billing service is unavailable")
    try:
        invoice = response.json()
    except ValueError:
        return None, error_response(503, "SERVICE_UNAVAILABLE", "Billing service returned invalid invoice data")
    required_fields = {"total", "insurance_covered", "booking_fee"}
    if not isinstance(invoice, dict) or not required_fields.issubset(invoice):
        return None, error_response(503, "SERVICE_UNAVAILABLE", "Billing service returned invalid invoice data")
    return invoice, None



def send_notification(appointment, notification_type):
    url = f"{config.NOTIFICATION_SERVICE_URL}/api/notifications/send"

    payload = {
        "appointment_id": appointment["appointment_id"],
        "type": notification_type
    }

    response, failure = call_service("POST", url, payload)

    if failure or response is None or response.status_code not in (200, 201):
        return "FAILED"

    return "SENT"


def fetch_appointment(appointment_id):
    connection = None
    cursor = None
    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)
        cursor.execute(
            """
            SELECT appointment_id, patient_id, doctor_id, slot_id, reason, status, created_at, updated_at
            FROM appointments
            WHERE appointment_id = %s
            """,
            (appointment_id,),
        )
        return cursor.fetchone(), None
    except mysql.connector.Error:
        return None, error_response(503, "SERVICE_UNAVAILABLE", "Database service unavailable")
    finally:
        if cursor is not None:
            cursor.close()
        if connection is not None and connection.is_connected():
            connection.close()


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
    return jsonify({"service": "appointment", "status": "UP"})


@app.post("/api/appointments/book")
def book_appointment():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return error_response(400, "VALIDATION_ERROR", "Request body must be valid JSON")

    patient_id = positive_int(data.get("patient_id"))
    doctor_id = positive_int(data.get("doctor_id"))
    slot_id = positive_int(data.get("slot_id"))
    if patient_id is None or doctor_id is None or slot_id is None:
        return error_response(
            400,
            "VALIDATION_ERROR",
            "patient_id, doctor_id, and slot_id are required positive integers",
        )

    reason = data.get("reason")
    if reason is None:
        stored_reason = None
    elif isinstance(reason, str):
        stored_reason = reason.strip() or None
        if stored_reason is not None and len(stored_reason) > 255:
            return error_response(400, "VALIDATION_ERROR", "reason must be at most 255 characters")
    else:
        return error_response(400, "VALIDATION_ERROR", "reason must be a string")

    patient, patient_error = load_patient(patient_id)
    if patient_error is not None:
        return patient_error

    slot, slot_error = load_slot(slot_id)
    if slot_error is not None:
        return slot_error

    try:
        slot_doctor_id = int(slot.get("doctor_id"))
    except (TypeError, ValueError):
        return error_response(503, "SERVICE_UNAVAILABLE", "Doctor service returned an invalid slot")

    if slot_doctor_id != doctor_id:
        return error_response(400, "VALIDATION_ERROR", "Slot does not belong to the given doctor")

    if slot.get("status") != "AVAILABLE":
        return error_response(409, "SLOT_NOT_AVAILABLE", f"Slot {slot_id} is not available")

    doctor, doctor_error = load_doctor(doctor_id)
    if doctor_error is not None:
        return doctor_error

    reserve_error = reserve_slot(slot_id)
    if reserve_error is not None:
        return reserve_error

    connection = None
    cursor = None
    appointment_id = None
    try:
        connection = get_db_connection()
        cursor = connection.cursor()
        cursor.execute(
            """
            INSERT INTO appointments (patient_id, doctor_id, slot_id, reason, status)
            VALUES (%s, %s, %s, %s, 'CONFIRMED')
            """,
            (patient_id, doctor_id, slot_id, stored_reason),
        )
        appointment_id = cursor.lastrowid
        connection.commit()
    except mysql.connector.Error:
        if connection is not None and connection.is_connected():
            connection.rollback()
        release_slot(slot_id)
        return error_response(503, "SERVICE_UNAVAILABLE", "Database service unavailable")
    finally:
        if cursor is not None:
            cursor.close()
        if connection is not None and connection.is_connected():
            connection.close()

    appointment, db_error = fetch_appointment(appointment_id)
    if db_error is not None or appointment is None:
        release_slot(slot_id)
        mark_cancelled(appointment_id)
        if db_error is not None:
            return db_error
        return error_response(503, "SERVICE_UNAVAILABLE", "Database service unavailable")

    invoice, billing_error = create_invoice(appointment_id, patient_id, doctor_id, patient)
    if billing_error is not None:
        release_slot(slot_id)
        mark_cancelled(appointment_id)
        return billing_error

    notification_status = send_notification(appointment, "CONFIRMED")
    response = {
        "appointment_id": appointment_id,
        "status": "CONFIRMED",
        "doctor": {
            "doctor_id": doctor_id,
            "name": doctor["name"],
            "room": doctor["room"],
        },
        "slot": {
            "slot_id": slot_id,
            "slot_date": slot.get("slot_date"),
            "start_time": slot.get("start_time"),
        },
        "invoice": {
            "total": invoice["total"],
            "insurance_covered": invoice["insurance_covered"],
            "booking_fee": invoice["booking_fee"],
        },
        "notification": notification_status,
    }
    return jsonify(response), 201


@app.get("/api/appointments/<int:appointment_id>")
def get_appointment(appointment_id):
    if appointment_id <= 0:
        return error_response(400, "VALIDATION_ERROR", "appointment_id must be a positive integer")

    appointment, db_error = fetch_appointment(appointment_id)
    if db_error is not None:
        return db_error
    if appointment is None:
        return error_response(404, "NOT_FOUND", f"Appointment {appointment_id} not found")
    return jsonify(serialize_appointment(appointment))


@app.get("/api/appointments")
def list_appointments():
    raw_patient_id = request.args.get("patient_id")
    if raw_patient_id is None or raw_patient_id.strip() == "":
        return error_response(400, "VALIDATION_ERROR", "patient_id is required")

    try:
        patient_id = int(raw_patient_id)
    except ValueError:
        return error_response(400, "VALIDATION_ERROR", "patient_id must be a positive integer")

    if patient_id <= 0:
        return error_response(400, "VALIDATION_ERROR", "patient_id must be a positive integer")

    connection = None
    cursor = None
    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)
        cursor.execute(
            """
            SELECT appointment_id, patient_id, doctor_id, slot_id, reason, status, created_at, updated_at
            FROM appointments
            WHERE patient_id = %s
            ORDER BY created_at DESC, appointment_id DESC
            """,
            (patient_id,),
        )
        rows = cursor.fetchall()
        return jsonify([serialize_appointment(row) for row in rows])
    except mysql.connector.Error:
        return error_response(503, "SERVICE_UNAVAILABLE", "Database service unavailable")
    finally:
        if cursor is not None:
            cursor.close()
        if connection is not None and connection.is_connected():
            connection.close()

@app.put("/api/appointments/<int:appointment_id>/cancel")
def cancel_appointment(appointment_id):

    if appointment_id <= 0:
        return error_response(400, "VALIDATION_ERROR", "Invalid appointment ID")

    appointment, db_error = fetch_appointment(appointment_id)

    if db_error is not None:
        return db_error

    if appointment is None:
        return error_response(404, "NOT_FOUND", "Appointment not found")

    if appointment["status"] != "CONFIRMED":
        return error_response(
            409, "INVALID_STATUS", "Only confirmed appointments can be cancelled"
        )

    # Release the slot first
    slot_id = appointment["slot_id"]
    url = f"{config.DOCTOR_SERVICE_URL}/api/slots/{slot_id}/release"

    response, failure = call_service("PUT", url)

    if failure or response is None:
        return error_response(503, "SERVICE_UNAVAILABLE", "Doctor service is unavailable")

    if response.status_code != 200:
        return error_response(503, "SERVICE_UNAVAILABLE", "Could not release appointment slot")

    # Update appointment status
    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor()

        cursor.execute(
            """
            UPDATE appointments
            SET status = 'CANCELLED'
            WHERE appointment_id = %s AND status = 'CONFIRMED'
            """,
            (appointment_id,)
        )

        if cursor.rowcount == 0:
            connection.rollback()
            return error_response(409, "INVALID_STATUS", "Appointment could not be cancelled")

        connection.commit()

    except mysql.connector.Error:
        if connection is not None and connection.is_connected():
            connection.rollback()
        return error_response(503, "SERVICE_UNAVAILABLE", "Database service unavailable")

    finally:
        if cursor is not None:
            cursor.close()
        if connection is not None and connection.is_connected():
            connection.close()

    appointment["status"] = "CANCELLED"
    notification_status = send_notification(appointment, "CANCELLED")

    return jsonify({
        "message": "Appointment cancelled successfully",
        "appointment_id": appointment_id,
        "status": "CANCELLED",
        "slot_released": True,
        "notification": notification_status
    }), 200


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5001, debug=False)
