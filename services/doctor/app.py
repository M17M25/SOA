
from flask import Flask, jsonify, request
import mysql.connector
import config
from datetime import datetime

app = Flask(__name__)

# Standard error response
def error_response(code, message, status):
    return jsonify({
        "error": {
            "code": code,
            "message": message
        }
    }), status


@app.errorhandler(404)
def not_found(_error):
    return error_response("NOT_FOUND", "Resource not found", 404)


@app.errorhandler(405)
def method_not_allowed(_error):
    return error_response("METHOD_NOT_ALLOWED", "Method not allowed", 405)


@app.errorhandler(500)
def internal_error(_error):
    return error_response("INTERNAL_ERROR", "Internal server error", 500)


# Database connection
def get_db_connection():

    try:
        connection = mysql.connector.connect(**config.DB_CONFIG)
        return connection
    except mysql.connector.Error as err:
        print("Database connection error:", err)
        return None


# Health check endpoint
@app.route('/health', methods=['GET'])
def health():
    return jsonify({
        "service": "doctor",
        "status": "UP"
    }), 200


 # doctors endpoint


# Get all doctors or filter by specialty
@app.route('/api/doctors', methods=['GET'])
def get_doctors():
    connection = get_db_connection()

    if connection is None:
        return  error_response(
            "SERVICE_UNAVAILABLE",
            "Database service unavailable",
            503
        )

    cursor = connection.cursor(dictionary=True)

    specialty = request.args.get('specialty')

    if specialty:
        cursor.execute(
            "SELECT * FROM doctors WHERE specialty = %s",
            (specialty,)
        )
    else:
        cursor.execute("SELECT * FROM doctors")

    doctors = cursor.fetchall()

    for doctor in doctors:
        doctor['consultation_fee'] = float(doctor['consultation_fee'])

    cursor.close()
    connection.close()

    return jsonify(doctors), 200



# Get one doctor by ID
@app.route('/api/doctors/<int:doctor_id>', methods=['GET'])
def get_doctor(doctor_id):
    connection = get_db_connection()

    if connection is None:
        return  error_response(
            "SERVICE_UNAVAILABLE",
            "Database service unavailable",
            503
        )

    cursor = connection.cursor(dictionary=True)

    cursor.execute(
        "SELECT * FROM doctors WHERE doctor_id = %s",
        (doctor_id,)
    )

    doctor = cursor.fetchone()

    cursor.close()
    connection.close()

    if doctor is None:
        return error_response(
            "NOT_FOUND",
            f"Doctor {doctor_id} not found",
            404
        )

    doctor['consultation_fee'] = float(doctor['consultation_fee'])

    return jsonify(doctor), 200



# Get available slots for a doctor
@app.route('/api/doctors/<int:doctor_id>/slots', methods=['GET'])
def get_doctor_slots(doctor_id):
    connection = get_db_connection()

    if connection is None:
        return  error_response(
            "SERVICE_UNAVAILABLE",
            "Database service unavailable",
            503
        )

    cursor = connection.cursor(dictionary=True)

    # First, check if the doctor exists
    cursor.execute(
        "SELECT * FROM doctors WHERE doctor_id = %s",
        (doctor_id,)
    )

    doctor = cursor.fetchone()

    if doctor is None:
        cursor.close()
        connection.close()
        return error_response(
            "NOT_FOUND",
            f"Doctor {doctor_id} not found",
            404
        )

    # Get the date from the URL, if provided
    slot_date = request.args.get('date')

    if slot_date:
        cursor.execute(
            """
            SELECT * FROM slots
            WHERE doctor_id = %s
              AND status = 'AVAILABLE'
              AND slot_date = %s
            ORDER BY slot_date, start_time
            """,
            (doctor_id, slot_date)
        )
    else:
        cursor.execute(
            """
            SELECT * FROM slots
            WHERE doctor_id = %s
              AND status = 'AVAILABLE'
            ORDER BY slot_date, start_time
            """,
            (doctor_id,)
        )

    slots = cursor.fetchall()

    for slot in slots:
        slot['slot_date'] = slot['slot_date'].isoformat()
        slot['start_time'] = (datetime.min + slot['start_time']).strftime('%H:%M')

    cursor.close()
    connection.close()

    return jsonify(slots), 200




# Get one slot by ID
@app.route('/api/slots/<int:slot_id>', methods=['GET'])
def get_slot(slot_id):
    connection = get_db_connection()

    if connection is None:
        return  error_response(
            "SERVICE_UNAVAILABLE",
            "Database service unavailable",
            503
        )

    cursor = connection.cursor(dictionary=True)

    cursor.execute(
        "SELECT * FROM slots WHERE slot_id = %s",
        (slot_id,)
    )

    slot = cursor.fetchone()

    cursor.close()
    connection.close()

    if slot is None:
        return error_response(
            "NOT_FOUND",
            f"Slot {slot_id} not found",
            404
        )

    slot['slot_date'] = slot['slot_date'].isoformat()
    slot['start_time'] = (datetime.min + slot['start_time']).strftime('%H:%M')

    return jsonify(slot), 200


# Reserve an appointment slot
# Reserve an appointment slot
@app.route('/api/slots/<int:slot_id>/reserve', methods=['PUT'])
def reserve_slot(slot_id):
    connection = get_db_connection()

    if connection is None:
        return  error_response(
            "SERVICE_UNAVAILABLE",
            "Database service unavailable",
            503
        )

    cursor = connection.cursor(dictionary=True)

    cursor.execute(
        """
        UPDATE slots
        SET status = 'BOOKED'
        WHERE slot_id = %s AND status = 'AVAILABLE'
        """,
        (slot_id,)
    )

    connection.commit()

    if cursor.rowcount == 0:
        cursor.execute(
            "SELECT * FROM slots WHERE slot_id = %s",
            (slot_id,)
        )

        slot = cursor.fetchone()

        cursor.close()
        connection.close()

        if slot is None:
            return error_response(
                "NOT_FOUND",
                f"Slot {slot_id} not found",
                404
            )

        return error_response(
            "SLOT_NOT_AVAILABLE",
            f"Slot {slot_id} is already booked",
            409
        )

    cursor.close()
    connection.close()

    return jsonify({"message": "Slot reserved successfully"}), 200



# Release an appointment slot
@app.route('/api/slots/<int:slot_id>/release', methods=['PUT'])
def release_slot(slot_id):
    connection = get_db_connection()

    if connection is None:
        return error_response(
            "SERVICE_UNAVAILABLE",
            "Database service unavailable",
            503
        )

    cursor = connection.cursor(dictionary=True)

    cursor.execute(
        "SELECT * FROM slots WHERE slot_id = %s",
        (slot_id,)
    )

    slot = cursor.fetchone()

    if slot is None:
        cursor.close()
        connection.close()
        return error_response(
            "NOT_FOUND",
            f"Slot {slot_id} not found",
            404
        )

    if slot['status'] != 'BOOKED':
        cursor.close()
        connection.close()
        return error_response(
            "INVALID_STATUS",
            f"Slot {slot_id} is not booked",
            409
        )

    cursor.execute(
        "UPDATE slots SET status = 'AVAILABLE' WHERE slot_id = %s",
        (slot_id,)
    )

    connection.commit()

    cursor.close()
    connection.close()

    return jsonify({"message": "Slot released successfully"}), 200


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5002, debug=False, threaded=False)


