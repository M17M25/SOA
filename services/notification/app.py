
from flask import Flask, jsonify, request
import mysql.connector
import requests

import config

app = Flask(__name__)
HTTP = requests.Session()
HTTP.trust_env = False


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
        with HTTP.get(url, timeout=config.REQUEST_TIMEOUT) as response:
            if response.status_code == 404:
                raise ValueError(f"{service_name} record not found")

            if response.status_code >= 400:
                raise ConnectionError(
                    f"{service_name} service returned HTTP {response.status_code}"
                )

            try:
                result = response.json()
            except ValueError as error:
                raise ConnectionError(
                    f"{service_name} returned invalid JSON"
                ) from error
    except requests.RequestException as error:
        app.logger.warning("Request to %s failed: %s", url, error)
        raise ConnectionError(
            f"{service_name} service is unavailable"
        ) from error

    if not isinstance(result, dict):
        raise ConnectionError(
            f"{service_name} returned an invalid response"
        )

    return result


@app.get("/health")
def health():
    return jsonify({"status": "Notification Service is running"}), 200

@app.post("/api/notifications/send")
@app.post("/api/notifications")
def send_notification():

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return error_response(400, "INVALID_JSON", "Request body must be a JSON object")

    appointment_id = data.get("appointment_id")
    notification_type = data.get("type")

    if type(appointment_id) is not int or appointment_id <= 0:
        return error_response(400, "VALIDATION_ERROR", "Valid appointment_id is required")

    if not isinstance(notification_type, str) or not notification_type.strip():
        return error_response(400, "VALIDATION_ERROR", "Notification type is required")

    notification_type = notification_type.strip().upper()

    allowed_types = {"CONFIRMED", "BOOKED", "CANCELLED", "COMPLETED", "RESCHEDULED"}

    if notification_type not in allowed_types:
        return error_response(400, "VALIDATION_ERROR", "Unsupported notification type")

    try:
        # 1. Get appointment information
        appointment = fetch_service(
            f"{config.APPOINTMENT_URL}/api/appointments/{appointment_id}",
            "Appointment"
        )

        patient_id = appointment["patient_id"]
        doctor_id = appointment["doctor_id"]
        slot_id = appointment["slot_id"]

        # 2. Get patient information
        patient = fetch_service(
            f"{config.PATIENT_URL}/api/patients/{patient_id}",
            "Patient"
        )

        # 3. Get doctor information
        doctor = fetch_service(
            f"{config.DOCTOR_URL}/api/doctors/{doctor_id}",
            "Doctor"
        )

        # 4. Get appointment slot information
        slot = fetch_service(
            f"{config.DOCTOR_URL}/api/slots/{slot_id}",
            "Appointment slot"
        )

        invoice_total = None
        if notification_type == "CONFIRMED":
            invoice = fetch_service(
                f"{config.BILLING_URL}/api/billing/invoices/{appointment_id}",
                "Billing"
            )
            invoice_total = invoice.get("total")
            if not isinstance(invoice_total, (int, float)):
                raise ConnectionError("Billing returned invalid invoice data")

        clinic_name = f"MediBook-{config.TEAM_NUMBER}"
        patient_name = patient.get("name", "Patient")
        doctor_name = doctor.get("name", "Doctor")
        appointment_date = slot.get("slot_date", "Not available")
        appointment_time = slot.get("start_time", "Not available")

        if doctor_name.startswith("Dr. "):
            doctor_name = doctor_name[4:]

        # Prepare messages according to appointment status
        if notification_type in {"CONFIRMED", "BOOKED"}:
            subject = f"[{clinic_name}] Appointment #{appointment_id} confirmed"
            email_body = (
                f"Dear {patient_name}, your appointment with Dr. {doctor_name} "
                f"is confirmed for {appointment_date} at {appointment_time}."
            )
            sms_body = (
                f"{clinic_name}: Appointment #{appointment_id} confirmed "
                f"for {appointment_date} at {appointment_time}."
            )
            if invoice_total is not None:
                total_text = f"{invoice_total:.2f} EGP"
                email_body += f" Invoice total: {total_text}."
                sms_body += f" Invoice total: {total_text}."

        elif notification_type == "CANCELLED":
            subject = f"[{clinic_name}] Appointment #{appointment_id} cancelled"
            email_body = (
                f"Dear {patient_name}, your appointment with Dr. {doctor_name} "
                f"scheduled for {appointment_date} at {appointment_time} has been cancelled."
            )
            sms_body = (
                f"{clinic_name}: Appointment #{appointment_id} has been cancelled."
            )

        elif notification_type == "COMPLETED":
            subject = f"[{clinic_name}] Appointment #{appointment_id} completed"
            email_body = (
                f"Dear {patient_name}, your appointment with Dr. {doctor_name} "
                f"on {appointment_date} has been completed. Thank you for visiting us."
            )
            sms_body = (
                f"{clinic_name}: Appointment #{appointment_id} is completed. Thank you."
            )

        else:  # RESCHEDULED
            subject = f"[{clinic_name}] Appointment #{appointment_id} rescheduled"
            email_body = (
                f"Dear {patient_name}, your appointment with Dr. {doctor_name} "
                f"has been rescheduled to {appointment_date} at {appointment_time}."
            )
            sms_body = (
                f"{clinic_name}: Appointment #{appointment_id} rescheduled to "
                f"{appointment_date} at {appointment_time}."
            )

        # Print EMAIL and SMS
        print(f"EMAIL TO: {patient.get('email')}")
        print(f"Subject: {subject}")
        print(f"Body: {email_body}")
        print(f"SMS TO: {patient.get('phone')} | {sms_body}")

        # Save exactly two notification records
        connection = get_db_connection()
        cursor = connection.cursor()

        try:
            messages = {
                "EMAIL": f"Subject: {subject}\nBody: {email_body}",
                "SMS": sms_body
            }

            for channel, message in messages.items():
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
            "message": "Notifications processed successfully",
            "appointment_id": appointment_id,
            "patient_id": patient_id,
            "type": notification_type,
            "notifications_sent": ["EMAIL", "SMS"],
            "logged": 2
        }), 201

    except ValueError as error:
        return error_response(404, "NOT_FOUND", str(error))

    except (ConnectionError, KeyError) as error:
        return error_response(
            503,
            "SERVICE_UNAVAILABLE",
            str(error)
        )

    except (mysql.connector.Error, requests.RequestException):
        return error_response(
            503,
            "SERVICE_UNAVAILABLE",
            "Could not complete notification processing"
        )

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5005, debug=False, threaded=False)