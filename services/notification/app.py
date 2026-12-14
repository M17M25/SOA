
import mysql.connector
import requests
from flask import Flask, jsonify, request

import config

app = Flask(__name__)

# Other service addresses
APPOINTMENT_URL = "http://127.0.0.1:5001"
PATIENT_URL = "http://127.0.0.1:5004"
DOCTOR_URL = "http://127.0.0.1:5002"
BILLING_URL = "http://127.0.0.1:5003"

REQUEST_TIMEOUT = 20


def error_response(status, code, message):
    return jsonify({
        "error": {
            "code": code,
            "message": message
        }
    }), status


def get_db_connection():
    return mysql.connector.connect(**config.DB_CONFIG)


def fetch_service(url, service_name):
    try:
        response = requests.get(url, timeout=REQUEST_TIMEOUT)

        if response.status_code == 404:
            raise ValueError(service_name + " not found")

        if response.status_code != 200:
            raise ConnectionError(service_name + " service unavailable")

        data = response.json()

        if not isinstance(data, dict):
            raise ConnectionError(service_name + " returned invalid data")

        return data

    except requests.RequestException:
        raise ConnectionError(service_name + " service unavailable")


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
    return jsonify({
        "service": "notification",
        "status": "UP"
    }), 200


# Send EMAIL and SMS notifications
@app.post("/api/notifications/send")
@app.post("/api/notifications")
def send_notification():

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return error_response(
            400, "INVALID_JSON", "Request body must be a JSON object"
        )

    appointment_id = data.get("appointment_id")
    notification_type = data.get("type")

    if type(appointment_id) is not int or appointment_id <= 0:
        return error_response(
            400, "VALIDATION_ERROR", "Valid appointment_id is required"
        )

    if not isinstance(notification_type, str) or not notification_type.strip():
        return error_response(
            400, "VALIDATION_ERROR", "Notification type is required"
        )

    notification_type = notification_type.strip().upper()

    if len(notification_type) > 30:
        return error_response(
            400, "VALIDATION_ERROR", "Notification type is too long"
        )

    try:
        # 1. Get appointment information
        appointment = fetch_service(
            f"{APPOINTMENT_URL}/api/appointments/{appointment_id}",
            "Appointment"
        )

        patient_id = appointment["patient_id"]
        doctor_id = appointment["doctor_id"]
        slot_id = appointment["slot_id"]

        # 2. Get patient information
        patient = fetch_service(
            f"{PATIENT_URL}/api/patients/{patient_id}",
            "Patient"
        )

        # 3. Get doctor information
        doctor = fetch_service(
            f"{DOCTOR_URL}/api/doctors/{doctor_id}",
            "Doctor"
        )

        # 4. Get appointment slot information
        slot = fetch_service(
            f"{DOCTOR_URL}/api/slots/{slot_id}",
            "Appointment slot"
        )

        # 5. Get billing information
        invoice = fetch_service(
            f"{BILLING_URL}/api/billing/invoices/{appointment_id}",
            "Invoice"
        )

        # Prepare notification message
        clinic_name = "MediBook-" + str(config.TEAM_NUMBER)

        patient_name = patient.get("name", "Patient")
        doctor_name = doctor.get("name", "Doctor")
        appointment_date = slot.get("slot_date", "Not available")
        appointment_time = slot.get("start_time", "Not available")
        total = invoice.get("total", "Not available")

        message = (
            f"Hello {patient_name}, your appointment at {clinic_name} "
            f"with Dr. {doctor_name} is scheduled for "
            f"{appointment_date} at {appointment_time}. "
            f"Invoice total: {total}. "
            f"Appointment type: {notification_type}."
        )

        # Print EMAIL notification
        print("\n========== EMAIL NOTIFICATION ==========")
        print("To:", patient.get("email"))
        print("Subject:", notification_type)
        print("Message:", message)
        print("========================================\n")

        # Print SMS notification
        print("\n=========== SMS NOTIFICATION ===========")
        print("To:", patient.get("phone"))
        print("Message:", message)
        print("========================================\n")

        # Save both notifications in the database
        connection = get_db_connection()
        cursor = connection.cursor()

        try:
            for channel in ("EMAIL", "SMS"):
                cursor.execute(
                    """
                    INSERT INTO notification_log
                        (appointment_id, patient_id, channel, type, message)
                    VALUES (%s, %s, %s, %s, %s)
                    """,
                    (
                        appointment_id,
                        patient_id,
                        channel,
                        notification_type,
                        message
                    )
                )

            connection.commit()

        except mysql.connector.Error:
            connection.rollback()
            raise

        finally:
            cursor.close()
            connection.close()

        return jsonify({
            "message": "Notifications sent successfully",
            "appointment_id": appointment_id,
            "patient_id": patient_id,
            "notifications_sent": ["EMAIL", "SMS"],
            "logged": 2
        }), 201

    except ValueError as error:
        return error_response(404, "NOT_FOUND", str(error))

    except (ConnectionError, KeyError):
        return error_response(
            503,
            "SERVICE_UNAVAILABLE",
            "A required service is unavailable or returned incomplete data"
        )

    except (mysql.connector.Error, requests.RequestException):
        return error_response(
            503,
            "SERVICE_UNAVAILABLE",
            "Could not complete notification processing"
        )


# Get notifications for a patient
@app.get("/api/notifications")
def get_notifications():

    patient_id = request.args.get("patient_id", type=int)

    if patient_id is None or patient_id <= 0:
        return error_response(
            400,
            "VALIDATION_ERROR",
            "patient_id is required"
        )

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute(
            """
            SELECT notification_id, appointment_id, patient_id,
                   channel, type, message, sent_at
            FROM notification_log
            WHERE patient_id = %s
            ORDER BY sent_at DESC, notification_id DESC
            """,
            (patient_id,)
        )

        notifications = cursor.fetchall()

        for notification in notifications:
            if notification["sent_at"] is not None:
                notification["sent_at"] = (
                    notification["sent_at"].isoformat(sep=" ")
                )

        return jsonify({
            "patient_id": patient_id,
            "notifications": notifications
        }), 200

    except mysql.connector.Error:
        return error_response(
            503,
            "DATABASE_UNAVAILABLE",
            "Database service unavailable"
        )

    finally:
        if cursor is not None:
            cursor.close()

        if connection is not None:
            connection.close()


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5005, debug=False)
