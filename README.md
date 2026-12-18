# MediBook-21

## Project overview and team parameters

MediBook-21 is a service-oriented clinic appointment and billing system for IS434.

| Parameter | Value |
| --- | --- |
| Team number | 21 |
| Clinic name | MediBook-21 |
| Booking fee | 41.00 EGP |
| Loyalty threshold | 3 completed visits |
| Loyalty discount | 10% of the consultation fee |

## Database approach

The project uses the official `mysql-connector-python` driver and hand-written,
parameterized SQL. The database is created and populated with
[`database/schema.sql`](database/schema.sql) and
[`database/sample_data.sql`](database/sample_data.sql), in that order.

The sample data script creates the `clinic_user` account used by the services.
Run it only once for a fresh database; running it again adds duplicate sample
rows.

## Team members and ownership

Replace each name and ID placeholder before submission.

| Member | Owned services | Owned JSP pages |
| --- | --- | --- |
| [Mustafa Abdelarhim Hassan Alshaikh - 20230805 ] | Billing (5003), Patient (5004) | None |
| [Member 2 Matem Mariak Kom Matem - 20180406] | Appointment (5001) | None |
| [Member 3 Ahmed dafalla mohamed - 20210912] | Doctor (5002) | None |
| [Member 4 Emad Mohammed Leno - 20210883] | Notification (5005) | None |
| [Member 5 ElMoatasem Ahmed ElSayed Azzam - 20230065] | Web app (Tomcat): doctor browse + doctor dashboard; Postman collection & end-to-end QA | `index.jsp` + `DoctorServlet`, `slots.jsp` + `SlotServlet` (linked to `QuoteServlet` in Phase 2), `doctor.jsp` + `DoctorDashboardServlet` (Phase 3); `postman/medibook-21.postman_collection.json` |

## Services and ports

| Component | Port | Details |
| --- | ---: | --- |
| MySQL | 3306 | Database: `clinic_system` |
| Appointment Service | 5001 | Flask |
| Doctor Service | 5002 | Flask |
| Billing Service | 5003 | Flask |
| Patient Service | 5004 | Flask |
| Notification Service | 5005 | Flask |
| Tomcat | 8080 | Tomcat 10.x |

## Run on Windows with XAMPP

Use separate terminals for the database, each Flask service, and Tomcat. Start
MySQL first, then the Flask services, and finally the web application.

### 1. Start MySQL and initialize the database

1. Open the XAMPP Control Panel and click **Start** beside **MySQL**.
2. Open `http://localhost/phpmyadmin`.
3. Use **Import** to import `database/schema.sql`.
4. Import `database/sample_data.sql` after the schema. This creates the sample
   doctors, slots, insurance plans, and the database account used by the
   services. Import it only once.

### 2. Install Python dependencies

Open PowerShell at the repository root. Create and activate a virtual
environment, then install the requirements for all five services:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r services\appointment\requirements.txt
python -m pip install -r services\doctor\requirements.txt
python -m pip install -r services\billing\requirements.txt
python -m pip install -r services\patient\requirements.txt
python -m pip install -r services\notification\requirements.txt
```

### 3. Start the Flask services

In five separate PowerShell terminals, run one command per terminal from the
repository root:

```powershell
python services\appointment\app.py
```

```powershell
python services\doctor\app.py
```

```powershell
python services\billing\app.py
```

```powershell
python services\patient\app.py
```

```powershell
python services\notification\app.py
```

Confirm each service is running by opening its health endpoint:

- `http://localhost:5001/health`
- `http://localhost:5002/health`
- `http://localhost:5003/health`
- `http://localhost:5004/health`
- `http://localhost:5005/health`

### 4. Build and deploy the web application

Install Java 11 or later, Maven, and Tomcat 10.x. From the repository root:

```powershell
Set-Location webapp
mvn clean package
```

Copy `target\medibook.war` into Tomcat's `webapps` directory, then start
`<TOMCAT_HOME>\bin\startup.bat`. Open
`http://localhost:8080/medibook/` in a browser.

### 5. Import and run the Postman collection

In Postman, choose **Import**, select
`postman\medibook-21.postman_collection.json`, and send the requests in the
collection. Ensure all five Flask services and MySQL are running first.
