 Doctor & Schedule Service

 Overview

This service manages doctor information and appointment schedules in the MediBook Clinic Appointment System. It allows users to retrieve doctors, view available slots, reserve appointments, and release booked slots.

Technologies

1.Python
2.Flask
3.MySQL

Installation

Install the required dependencies:


pip install -r requirements.txt


Database Configuration

Database connection settings are available in `config.py`.

The service uses the `clinic_system` MySQL database.

Make sure MySQL is running and the database credentials are correctly configured.

Run the Service

Run the following command from the Doctor service directory:


python app.py


The service runs on:

http://localhost:5002

API Endpoints

1. http://127.0.0.1:5002/health
2. http://127.0.0.1:5002/api/doctors
3. http://127.0.0.1:5002/api/doctors?specialty=ENT     # search by specialty
4. http://127.0.0.1:5002/api/doctors/1     # get doctors by id
5. http://127.0.0.1:5002/api/doctors/1/slots      # Get a doctor's available appointment slots.
6. http://127.0.0.1:5002/api/doctors/1/slots?date=2026-12-27      ## Get a doctor's available appointment slots by date
7. http://127.0.0.1:5002/api/slots/1         # get available slot by Doctor ID
8. http://127.0.0.1:5002/api/slots/999       # testing looking for slot by id that does not exist
9. http://127.0.0.1:5002/api/slots/1/reserve   method has to change to put   # The purpose is to change a slot's status from AVAILABLE to BOOKED.
10. http://127.0.0.1:5002/api/slots/1/release    method has to change to put  # relase the slot meaning make it avaliable again 
