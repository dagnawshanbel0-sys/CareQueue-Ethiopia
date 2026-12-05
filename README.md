# CareQueue Ethiopia

A clinic appointment and patient queue management web application built with Python, Flask, SQLite, SQLAlchemy, Bootstrap, HTML and CSS.

## Features
- Admin and receptionist login
- Dashboard statistics
- Patient registration and search
- Doctor directory
- Appointment scheduling with same-doctor/time conflict checking
- Queue view and appointment status workflow
- Admin-only daily reports

## Run on Windows PowerShell

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
python app.py
```

Open http://127.0.0.1:5000

## Demo login
- Username: `admin`
- Password: `ChangeMe123!`

For a fresh database, set a strong password and secret before first run:
```powershell
$env:ADMIN_PASSWORD="Use-A-Strong-Unique-Password"
$env:SECRET_KEY="Use-A-Long-Random-Secret"
python app.py
```

The starter app creates the demo admin only on first database initialization. Changing ADMIN_PASSWORD later does not change an existing account password.

## Educational-use and privacy notice
This is an educational starter application, not a production-ready medical records system. Do not enter real patient information. Before real deployment, add CSRF protection, account administration, audit logs, backups, HTTPS, secure secret management, rate limiting, privacy controls and a reviewed data-protection policy. Do not store diagnoses or clinical notes in this starter project.

## Project Objectives

- Reduce manual patient registration.
- Improve appointment scheduling.
- Organize patient waiting queues.
- Help clinic administrators monitor daily activities.

## Future Improvements

- SMS appointment notifications.
- Doctor availability calendar.
- Advanced analytics.
- Online patient appointment requests.