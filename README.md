# Driver-drawnsiness-detecting-system-
 Driver Drowsiness Detection System

 Project Overview

The Driver Drowsiness Detection System is a Python-based web application designed to help monitor driver alertness and record drowsiness-related events.

The system provides user registration, login, driver event tracking and an admin dashboard.

  Features

- User Registration and Login
- Secure Password Hashing
- Driver Event Recording
- Yawning and Sleepiness Statistics
- Admin Login
- Admin Dashboard
- Driver Activity Logs
- PDF Report Generation
- SQLite Database Integration

Technologies Used

- Python
- Flask
- Flask-SQLAlchemy
- SQLite
- HTML
- CSS
- JavaScript
- ReportLab

Project Structure

Driver-Drowsiness-Detection/
│
├── app.py
├── requirements.txt
│
└── templates/
    ├── main.html
    ├── register.html
    ├── index.html
    ├── admin.html
    ├── admin_dashboard.html
    └── admin_driver_logs.html

Installation

1. Clone the repository:

git clone https://github.com/sarathi-codes/REPOSITORY-NAME.git

2. Open the project folder:

cd REPOSITORY-NAME

3. Install dependencies:

pip install Flask Flask-SQLAlchemy reportlab

4. Configure environment variables:

SECRET_KEY=your-secret-key
ADMIN_USERNAME=admin
ADMIN_PASSWORD=your-admin-password

5. Run the application:

python app.py

6. Open your browser:

http://127.0.0.1:5000

Admin Access

Configure the admin username and password using environment variables before accessing the admin dashboard.

Database

SQLite is used to store user information and driver event  records.

 Future Enhancements

- Real-time camera-based drowsiness detection
- Eye-blink monitoring
- Automatic driver alerts
- Advanced monitoring dashboard

 Developer

Sarathi A.

B.Tech – Computer Science and Engineering

GitHub: https://github.com/sarathi-codes

---

This project is developed as an academic project to explore driver safety monitoring and web application development.

