from datetime import datetime

from flask import Flask, jsonify, request
import mysql.connector
import requests

import config

app = Flask(__name__)
HTTP = requests.Session()
HTTP.trust_env = False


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
        return HTTP.request(
            method,
            url,
            json=payload,
            timeout=config.REQUEST_TIMEOUT,
        ), None
    except requests.RequestException as error:
        app.logger.warning("Service request to %s failed: %s", url, error)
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


def update_status(appointment_id, new_status, from_status="CONFIRMED"):
    """Change status only if the row still has from_status. Returns (changed, error_response)."""
    connection = None
    cursor = None
    try:
        connection = get_db_connection()
        cursor = connection.cursor()
        cursor.execute(
            "UPDATE appointments SET status = %s WHERE appointment_id = %s AND status = %s",
            (new_status, appointment_id, from_status),
        )
        changed = cursor.rowcount == 1
        connection.commit()
        return changed, None
    except mysql.connector.Error:
        if connection is not None and connection.is_connected():
            connection.rollback()
        return False, error_response(503, "SERVICE_UNAVAILABLE", "Database service unavailable")
    finally:
        if cursor is not None:
            cursor.close()
        if connection is not None and connection.is_connected():
            connection.close()


def load_confirmed_appointment(appointment_id, action):
    """Shared start of cancel / complete / reschedule: 404 if missing, 409 if not CONFIRMED."""
    appointment, db_error = fetch_appointment(appointment_id)
    if db_error is not None:
        return None, db_error
    if appointment is None:
        return None, error_response(404, "NOT_FOUND", f"Appointment {appointment_id} not found")
    if appointment["status"] != "CONFIRMED":
        return None, error_response(
            409, "INVALID_STATUS",
            f"Only CONFIRMED appointments can be {action} (current status: {appointment['status']})",
        )
    return appointment, None


def valid_date(text):
    try:
        datetime.strptime(text, "%Y-%m-%d")
        return True
    except (TypeError, ValueError):
        return False


def fetch_rows(where_sql, params):
    connection = None
    cursor = None
    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)
        cursor.execute(
            "SELECT appointment_id, patient_id, doctor_id, slot_id, reason, status, created_at, updated_at "
            "FROM appointments WHERE " + where_sql + " ORDER BY created_at DESC, appointment_id DESC",
            params,
        )
        return cursor.fetchall(), None
    except mysql.connector.Error:
        return None, error_response(503, "SERVICE_UNAVAILABLE", "Database service unavailable")
    finally:
        if cursor is not None:
            cursor.close()
        if connection is not None and connection.is_connected():
            connection.close()


@app.get("/api/appointments")
def list_appointments():
    raw_patient_id = request.args.get("patient_id", "").strip()
    raw_doctor_id = request.args.get("doctor_id", "").strip()

    # F1: doctor dashboard -> /api/appointments?doctor_id=1&date=YYYY-MM-DD
    if raw_doctor_id and not raw_patient_id:
        return list_doctor_day(raw_doctor_id, request.args.get("date", "").strip())

    if not raw_patient_id:
        return error_response(400, "VALIDATION_ERROR", "patient_id (or doctor_id and date) is required")
    try:
        patient_id = int(raw_patient_id)
    except ValueError:
        return error_response(400, "VALIDATION_ERROR", "patient_id must be a positive integer")
    if patient_id <= 0:
        return error_response(400, "VALIDATION_ERROR", "patient_id must be a positive integer")

    rows, db_error = fetch_rows("patient_id = %s", (patient_id,))
    if db_error is not None:
        return db_error
    return jsonify([serialize_appointment(row) for row in rows])


def list_doctor_day(raw_doctor_id, date_text):
    try:
        doctor_id = int(raw_doctor_id)
    except ValueError:
        return error_response(400, "VALIDATION_ERROR", "doctor_id must be a positive integer")
    if doctor_id <= 0:
        return error_response(400, "VALIDATION_ERROR", "doctor_id must be a positive integer")
    if not date_text:
        return error_response(400, "VALIDATION_ERROR", "date is required with doctor_id (YYYY-MM-DD)")
    if not valid_date(date_text):
        return error_response(400, "VALIDATION_ERROR", "date must be in YYYY-MM-DD format")

    doctor, doctor_error = load_doctor(doctor_id)
    if doctor_error is not None:
        return doctor_error

    rows, db_error = fetch_rows("doctor_id = %s", (doctor_id,))
    if db_error is not None:
        return db_error

    # Appointments have no date column: the date lives on the Doctor service's slot.
    result = []
    for row in rows:
        slot, slot_error = load_slot(row["slot_id"])
        if slot_error is not None:
            if slot_error[1] == 404:
                continue
            return slot_error
        if slot.get("slot_date") != date_text:
            continue
        item = serialize_appointment(row)
        item["slot_date"] = slot.get("slot_date")
        item["start_time"] = slot.get("start_time")
        result.append(item)

    result.sort(key=lambda a: (a["start_time"] or "", a["appointment_id"]))
    return jsonify(result)


@app.put("/api/appointments/<int:appointment_id>/cancel")
def cancel_appointment(appointment_id):
    """Section 6.2: release slot + cancel invoice + notify."""
    appointment, error = load_confirmed_appointment(appointment_id, "cancelled")
    if error is not None:
        return error

    slot_id = appointment["slot_id"]

    # 1. release the slot
    response, failure = call_service("PUT", f"{config.DOCTOR_SERVICE_URL}/api/slots/{slot_id}/release")
    if failure or response is None:
        return error_response(503, "SERVICE_UNAVAILABLE", "Doctor service is unavailable")
    if response.status_code not in (200, 409):  # 409 = slot already AVAILABLE, nothing to undo
        return error_response(503, "SERVICE_UNAVAILABLE", "Could not release appointment slot")

    # 2. cancel the invoice (404 = no invoice, 409 = already cancelled: both fine)
    response, failure = call_service(
        "PUT", f"{config.BILLING_SERVICE_URL}/api/billing/invoices/{appointment_id}/cancel"
    )
    if failure or response is None or response.status_code not in (200, 404, 409):
        reserve_slot(slot_id)  # put the slot back so nothing is half-cancelled
        return error_response(503, "SERVICE_UNAVAILABLE", "Billing service is unavailable")
    invoice_status = "CANCELLED" if response.status_code in (200, 409) else "NONE"

    # 3. mark the appointment CANCELLED
    changed, db_error = update_status(appointment_id, "CANCELLED")
    if db_error is not None:
        return db_error
    if not changed:
        return error_response(409, "INVALID_STATUS", "Appointment was changed by another request")

    # 4. notify (a failed notification does not undo the cancel)
    notification_status = send_notification(appointment, "CANCELLED")
    return jsonify({
        "message": "Appointment cancelled successfully",
        "appointment_id": appointment_id,
        "status": "CANCELLED",
        "slot_released": True,
        "invoice_status": invoice_status,
        "notification": notification_status,
    }), 200


@app.put("/api/appointments/<int:appointment_id>/complete")
def complete_appointment(appointment_id):
    """Section 6.3: add a completed visit to the patient + notify."""
    appointment, error = load_confirmed_appointment(appointment_id, "completed")
    if error is not None:
        return error

    patient_id = appointment["patient_id"]

    # 1. mark COMPLETED first, so a retry can never add the visit twice
    changed, db_error = update_status(appointment_id, "COMPLETED")
    if db_error is not None:
        return db_error
    if not changed:
        return error_response(409, "INVALID_STATUS", "Appointment was changed by another request")

    # 2. add the visit (counts towards the loyalty discount)
    response, failure = call_service("PUT", f"{config.PATIENT_SERVICE_URL}/api/patients/{patient_id}/visits")
    if failure or response is None or response.status_code != 200:
        update_status(appointment_id, "CONFIRMED", from_status="COMPLETED")  # undo
        if response is not None and response.status_code == 404:
            return error_response(404, "NOT_FOUND", f"Patient {patient_id} not found")
        return error_response(503, "SERVICE_UNAVAILABLE", "Patient service is unavailable")
    try:
        completed_visits = response.json().get("completed_visits")
    except (ValueError, AttributeError):
        completed_visits = None

    # 3. notify
    notification_status = send_notification(appointment, "COMPLETED")
    return jsonify({
        "message": "Appointment completed successfully",
        "appointment_id": appointment_id,
        "patient_id": patient_id,
        "status": "COMPLETED",
        "completed_visits": completed_visits,
        "notification": notification_status,
    }), 200


@app.put("/api/appointments/<int:appointment_id>/reschedule")
def reschedule_appointment(appointment_id):
    """F2 bonus: reserve the new slot first, then release the old one."""
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return error_response(400, "VALIDATION_ERROR", "Request body must be valid JSON")
    new_slot_id = positive_int(data.get("new_slot_id", data.get("slot_id")))
    if new_slot_id is None:
        return error_response(400, "VALIDATION_ERROR", "new_slot_id is required and must be a positive integer")

    appointment, error = load_confirmed_appointment(appointment_id, "rescheduled")
    if error is not None:
        return error

    old_slot_id = appointment["slot_id"]
    if new_slot_id == old_slot_id:
        return error_response(400, "VALIDATION_ERROR", "new_slot_id is the current slot")

    new_slot, slot_error = load_slot(new_slot_id)
    if slot_error is not None:
        return slot_error
    try:
        new_slot_doctor = int(new_slot.get("doctor_id"))
    except (TypeError, ValueError):
        return error_response(503, "SERVICE_UNAVAILABLE", "Doctor service returned an invalid slot")
    if new_slot_doctor != appointment["doctor_id"]:
        return error_response(400, "VALIDATION_ERROR", "New slot must belong to the same doctor")
    if new_slot.get("status") != "AVAILABLE":
        return error_response(409, "SLOT_NOT_AVAILABLE", f"Slot {new_slot_id} is not available")

    # 1. reserve the NEW slot first, so the patient never ends up with no slot
    reserve_error = reserve_slot(new_slot_id)
    if reserve_error is not None:
        return reserve_error

    # 2. point the appointment at the new slot
    connection = None
    cursor = None
    try:
        connection = get_db_connection()
        cursor = connection.cursor()
        cursor.execute(
            "UPDATE appointments SET slot_id = %s WHERE appointment_id = %s AND status = 'CONFIRMED'",
            (new_slot_id, appointment_id),
        )
        changed = cursor.rowcount == 1
        connection.commit()
    except mysql.connector.Error:
        if connection is not None and connection.is_connected():
            connection.rollback()
        release_slot(new_slot_id)
        return error_response(503, "SERVICE_UNAVAILABLE", "Database service unavailable")
    finally:
        if cursor is not None:
            cursor.close()
        if connection is not None and connection.is_connected():
            connection.close()
    if not changed:
        release_slot(new_slot_id)
        return error_response(409, "INVALID_STATUS", "Appointment was changed by another request")

    # 3. only now release the OLD slot
    release_slot(old_slot_id)

    # 4. notify (Notification reads the new slot from this service)
    notification_status = send_notification(appointment, "RESCHEDULED")
    return jsonify({
        "message": "Appointment rescheduled successfully",
        "appointment_id": appointment_id,
        "status": "CONFIRMED",
        "old_slot_id": old_slot_id,
        "new_slot": {
            "slot_id": new_slot_id,
            "slot_date": new_slot.get("slot_date"),
            "start_time": new_slot.get("start_time"),
        },
        "notification": notification_status,
    }), 200


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5001, debug=False)
