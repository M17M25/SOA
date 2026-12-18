from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

from flask import Flask, jsonify, request
import mysql.connector
import requests

import config


app = Flask(__name__)
HTTP = requests.Session()
HTTP.trust_env = False
CENT = Decimal("0.01")
ROUNDING = ROUND_HALF_UP


class BillingError(Exception):
    def __init__(self, status, code, message):
        super().__init__(message)
        self.status = status
        self.code = code
        self.message = message


def error_response(status, code, message):
    return jsonify({"error": {"code": code, "message": message}}), status


def decimal_amount(value):
    try:
        amount = Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError):
        raise BillingError(503, "SERVICE_UNAVAILABLE", "Service returned invalid billing data")
    if not amount.is_finite():
        raise BillingError(503, "SERVICE_UNAVAILABLE", "Service returned invalid billing data")
    return amount.quantize(CENT, rounding=ROUNDING)


def get_db_connection():
    return mysql.connector.connect(**config.DB_CONFIG)


def load_insurance_plan(plan_code):
    connection = None
    cursor = None
    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)
        cursor.execute(
            """
            SELECT plan_code, plan_name, coverage_percent, max_coverage
            FROM insurance_plans
            WHERE plan_code = %s
            """,
            (plan_code.upper(),),
        )
        plan = cursor.fetchone()
        if plan is None:
            raise BillingError(404, "NOT_FOUND", "Insurance plan not found")
        return plan
    finally:
        if cursor is not None:
            cursor.close()
        if connection is not None:
            connection.close()


def fetch_service_resource(url, service_name):
    try:
        with HTTP.get(url, timeout=3) as response:
            if response.status_code == 404:
                raise BillingError(404, "NOT_FOUND", service_name + " not found")
            if response.status_code != 200:
                raise BillingError(
                    503, "SERVICE_UNAVAILABLE", service_name + " service unavailable"
                )

            try:
                result = response.json()
            except (ValueError, requests.RequestException):
                raise BillingError(
                    503, "SERVICE_UNAVAILABLE", service_name + " returned invalid data"
                )
    except requests.RequestException as error:
        app.logger.warning("Request to %s failed: %s", url, error)
        raise BillingError(
            503, "SERVICE_UNAVAILABLE", service_name + " service unavailable"
        )
    if not isinstance(result, dict):
        raise BillingError(
            503, "SERVICE_UNAVAILABLE", service_name + " returned invalid data"
        )
    return result


def calculate_price(consultation_fee, insurance_plan, completed_visits):
    fee = decimal_amount(consultation_fee)
    if type(completed_visits) is not int or completed_visits < 0:
        raise BillingError(503, "SERVICE_UNAVAILABLE", "Patient returned invalid visit data")

    if completed_visits >= config.LOYALTY_THRESHOLD:
        discount = (fee * Decimal(str(config.LOYALTY_DISCOUNT_RATE))).quantize(
            CENT, rounding=ROUNDING
        )
    else:
        discount = Decimal("0.00")
    after_discount = (fee - discount).quantize(CENT, rounding=ROUNDING)

    if insurance_plan is None:
        plan_code = None
        insurance_covered = Decimal("0.00")
    else:
        plan_code = insurance_plan["plan_code"]
        coverage_percent = decimal_amount(insurance_plan["coverage_percent"])
        max_coverage = decimal_amount(insurance_plan["max_coverage"])
        coverage = (
            after_discount * coverage_percent / Decimal("100")
        ).quantize(CENT, rounding=ROUNDING)
        insurance_covered = min(coverage, max_coverage)

    booking_fee = decimal_amount(config.BOOKING_FEE)
    total = (
        after_discount - insurance_covered + booking_fee
    ).quantize(CENT, rounding=ROUNDING)

    return {
        "consultation_fee": fee,
        "loyalty_discount": discount,
        "insurance_plan": plan_code,
        "insurance_covered": insurance_covered,
        "booking_fee": booking_fee,
        "total": total,
    }


def calculate_patient_quote(patient_id, doctor_id):
    doctor = fetch_service_resource(
        config.DOCTOR_SERVICE_URL + "/api/doctors/" + str(doctor_id),
        "Doctor",
    )
    patient = fetch_service_resource(
        config.PATIENT_SERVICE_URL + "/api/patients/" + str(patient_id),
        "Patient",
    )

    if "consultation_fee" not in doctor:
        raise BillingError(503, "SERVICE_UNAVAILABLE", "Doctor returned invalid fee data")
    if "insurance_plan_code" not in patient or "completed_visits" not in patient:
        raise BillingError(503, "SERVICE_UNAVAILABLE", "Patient returned invalid profile data")

    plan_code = patient["insurance_plan_code"]
    plan = load_insurance_plan(plan_code) if plan_code is not None else None
    return calculate_price(doctor["consultation_fee"], plan, patient["completed_visits"])


def positive_integer(value):
    return type(value) is int and value > 0


def validate_json_ids(*field_names):
    body = request.get_json(silent=True)
    if not isinstance(body, dict) or any(
        not positive_integer(body.get(field_name)) for field_name in field_names
    ):
        return None, error_response(
            400, "VALIDATION_ERROR", "Required IDs must be positive integers"
        )
    return body, None


def price_response(price):
    return {
        key: float(value) if isinstance(value, Decimal) else value
        for key, value in price.items()
    }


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
    return jsonify({"service": "billing", "status": "UP"})


@app.get("/api/billing/plans/<plan_code>")
def get_insurance_plan(plan_code):
    try:
        plan = load_insurance_plan(plan_code)
        plan["coverage_percent"] = float(plan["coverage_percent"])
        plan["max_coverage"] = float(plan["max_coverage"])
        return jsonify(plan)
    except BillingError as error:
        return error_response(error.status, error.code, error.message)
    except mysql.connector.Error:
        return error_response(503, "SERVICE_UNAVAILABLE", "Database service unavailable")


@app.post("/api/billing/quote")
def quote():
    body, validation_error = validate_json_ids("patient_id", "doctor_id")
    if validation_error is not None:
        return validation_error

    try:
        price = calculate_patient_quote(body["patient_id"], body["doctor_id"])
    except BillingError as error:
        return error_response(error.status, error.code, error.message)
    except mysql.connector.Error:
        return error_response(503, "SERVICE_UNAVAILABLE", "Database service unavailable")

    result = {
        "patient_id": body["patient_id"],
        "doctor_id": body["doctor_id"],
    }
    result.update(price_response(price))
    return jsonify(result)


@app.post("/api/billing/invoices")
def create_invoice():
    body, validation_error = validate_json_ids(
        "appointment_id", "patient_id", "doctor_id"
    )
    if validation_error is not None:
        return validation_error

    connection = None
    cursor = None
    try:
        price = calculate_patient_quote(body["patient_id"], body["doctor_id"])
        connection = get_db_connection()
        cursor = connection.cursor()
        cursor.execute(
            """
            INSERT INTO invoices (
                appointment_id, patient_id, consultation_fee, loyalty_discount,
                insurance_covered, booking_fee, total, status
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            """,
            (
                body["appointment_id"],
                body["patient_id"],
                price["consultation_fee"],
                price["loyalty_discount"],
                price["insurance_covered"],
                price["booking_fee"],
                price["total"],
                "ISSUED",
            ),
        )
        connection.commit()
        invoice_id = cursor.lastrowid
    except BillingError as error:
        return error_response(error.status, error.code, error.message)
    except mysql.connector.IntegrityError:
        return error_response(
            409,
            "INVOICE_EXISTS",
            "Invoice already exists for this appointment",
        )
    except mysql.connector.Error:
        return error_response(503, "SERVICE_UNAVAILABLE", "Database service unavailable")
    finally:
        if cursor is not None:
            cursor.close()
        if connection is not None:
            connection.close()

    result = {
        "invoice_id": invoice_id,
        "appointment_id": body["appointment_id"],
        "patient_id": body["patient_id"],
    }
    result.update(
        price_response(
            {key: value for key, value in price.items() if key != "insurance_plan"}
        )
    )
    result["status"] = "ISSUED"
    return jsonify(result), 201


@app.get("/api/billing/invoices/<int:appointment_id>")
def get_invoice(appointment_id):
    connection = None
    cursor = None
    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)
        cursor.execute(
            """
            SELECT invoice_id, appointment_id, patient_id, consultation_fee,
                   loyalty_discount, insurance_covered, booking_fee, total,
                   status, created_at
            FROM invoices
            WHERE appointment_id = %s
            """,
            (appointment_id,),
        )
        invoice = cursor.fetchone()
        if invoice is None:
            return error_response(404, "NOT_FOUND", "Invoice not found")

        return jsonify(serialize_invoice(invoice))
    except mysql.connector.Error:
        return error_response(503, "SERVICE_UNAVAILABLE", "Database service unavailable")
    finally:
        if cursor is not None:
            cursor.close()
        if connection is not None:
            connection.close()


def serialize_invoice(invoice):
    for field in (
        "consultation_fee",
        "loyalty_discount",
        "insurance_covered",
        "booking_fee",
        "total",
    ):
        invoice[field] = float(invoice[field])
    invoice["created_at"] = invoice["created_at"].isoformat()
    return invoice


@app.put("/api/billing/invoices/<int:appointment_id>/cancel")
def cancel_invoice(appointment_id):
    connection = None
    cursor = None
    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)
        cursor.execute(
            """
            SELECT invoice_id, appointment_id, patient_id, consultation_fee,
                   loyalty_discount, insurance_covered, booking_fee, total,
                   status, created_at
            FROM invoices
            WHERE appointment_id = %s
            FOR UPDATE
            """,
            (appointment_id,),
        )
        invoice = cursor.fetchone()
        if invoice is None:
            return error_response(404, "NOT_FOUND", "Invoice not found")
        if invoice["status"] == "CANCELLED":
            return error_response(409, "INVALID_STATUS", "Invoice is already cancelled")

        cursor.execute(
            "UPDATE invoices SET status = 'CANCELLED' WHERE appointment_id = %s",
            (appointment_id,),
        )
        connection.commit()
        invoice["status"] = "CANCELLED"
        return jsonify(serialize_invoice(invoice)), 200
    except mysql.connector.Error:
        return error_response(503, "SERVICE_UNAVAILABLE", "Database service unavailable")
    finally:
        if cursor is not None:
            cursor.close()
        if connection is not None:
            connection.close()


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5003, debug=False, threaded=False)
