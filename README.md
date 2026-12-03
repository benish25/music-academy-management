# Maestro — Music Academy Management System

A full-stack, role-based Music Academy Management System built with **React + Vite + Tailwind CSS + Recharts** on the frontend and **Python + FastAPI + SQLAlchemy + PostgreSQL** on the backend.

## Features
- **Strict Role-Based Access Control (RBAC)**: Single active `MAIN_ADMIN` and unlimited `STAFF` accounts provisioned only by Main Admin.
- **Staff Management**: Profiles, instrument specializations, activation/deactivation, password resets, safe deletion, managed students, and staff attendance statistics.
- **Student Management**: Auto-generated `STU-YYYY-XXXX` IDs, photo upload, search & multi-filter directory, CSV export, complete student profiles, and staff assignments.
- **Class Time Slot Management**: Main Admin-only scheduling with daily/weekly/monthly views, recurring schedules, capacity enforcement, and automatic overlap prevention for staff and students.
- **Attendance Management**: Daily marking sheet, single & bulk marking, duplicate session protection, and edit audit history.
- **Student IN-TIME / OUT-TIME Tracking**: Separate campus presence tracking with active check-in enforcement, duration calculation, overstay highlighting, and authorized corrections with audit trail.
- **Reports & Notifications**: 9 analytical reports exportable to CSV, Excel, and PDF, plus targeted in-app notifications.

See [documentation/ARCHITECTURE.md](documentation/ARCHITECTURE.md) and [documentation/API_AND_SETUP.md](documentation/API_AND_SETUP.md).
