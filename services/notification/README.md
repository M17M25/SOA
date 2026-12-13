# Notification Service – MediBook-21

## 1. Overview

The Notification Service is part of the MediBook appointment management system. It handles appointment notifications for patients through two simulated channels:

- EMAIL
- SMS

For this assignment, notifications are printed to the console and saved in the MySQL database.

## 2. Technologies Used

- Python
- Flask
- MySQL
- MySQL Connector
- Requests
- REST APIs

## 3. Service Configuration

- Service name: Notification Service
- Port: 5005
- Database: `clinic_system`
- Clinic name: `MediBook-21`

## 4. API Endpoints

### GET /health

Checks whether the Notification Service is running.

Example response:

```json
{
    "service": "notification",
    "status": "UP"
}
```

### POST /api/notifications/send

Processes an appointment notification.

Request body:

```json
{
    "appointment_id": 1,
    "type": "BOOKING_CONFIRMATION"
}
```

The service retrieves information from:

- Appointment Service
- Patient Service
- Doctor Service
- Billing Service

It then generates EMAIL and SMS notifications, prints them to the console, and stores both records in the database.

### GET /api/notifications?patient_id=1

Retrieves notifications belonging to a particular patient, ordered from newest to oldest.

## 5. Database Integration

The service uses the `notification_log` table in the `clinic_system` database.

The table stores:

- notification_id
- appointment_id
- patient_id
- channel
- type
- message
- sent_at

Each processed appointment generates two records: one EMAIL and one SMS.

## 6. Running the Service

From the main project directory, run:

```bash
py services/notification/app.py
```

The service runs on:

```text
http://localhost:5005
```

## 7. Testing

The following test was completed:

- GET `/health` – successful (200 OK).

The full integration between appointment booking and notification processing still requires verification.