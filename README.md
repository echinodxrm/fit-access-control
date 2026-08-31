cat << 'EOF' > README.md
# 🏋️‍♂️ GYM SKUD & Management System

A professional management system for sports clubs and gyms featuring hardware integration for RFID access control, real-time financial analytics, and a modern desktop interface.

---

## Features

* **Hardware Access Control:** Real-time RFID card reading over serial interface (COM port), automatic door lock and turnstile control, and a resilient background listening loop with auto-reconnect logic.
* **Client Management:** Fast client search by full name, phone number, or ID, dedicated user profiles with workout counters, dynamic visual avatars, attendance history, balance top-ups, and group assignments.
* **Real-time Analytics Dashboard:** Live tracking of currently active gym visitors, monthly and 7-day revenue dynamic charts, and hourly room load heatmaps.
* **Security & Database Architecture:** Admin authorization protected with Bcrypt password hashing, transactional safety using SQLite in WAL mode, and automated cleanup of stale user sessions.

---

## Tech Stack

* **Language:** Python 3.10+
* **GUI Framework:** CustomTkinter
* **Database:** SQLite3
* **Hardware Interface:** PySerial
* **Security:** Bcrypt

---

---

## Installation & Setup

1. **Clone the repository:**
   ```bash
   git clone [https://github.com/echinodxrm/fit-access-control.git](https://github.com/echinodxrm/fit-access-control.git)
   cd fit-access-control
