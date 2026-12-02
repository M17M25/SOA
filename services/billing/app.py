from flask import Flask, jsonify
import mysql.connector

import config


app = Flask(__name__)


def error_response(status, code, message):
    return jsonify({"error": {"code": code, "message": message}}), status


def get_db_connection():
    return mysql.connector.connect(**config.DB_CONFIG)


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
            return error_response(404, "NOT_FOUND", "Insurance plan not found")

        plan["coverage_percent"] = float(plan["coverage_percent"])
        plan["max_coverage"] = float(plan["max_coverage"])
        return jsonify(plan)
    except mysql.connector.Error:
        return error_response(503, "SERVICE_UNAVAILABLE", "Database service unavailable")
    finally:
        if cursor is not None:
            cursor.close()
        if connection is not None:
            connection.close()


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5003, debug=True)
