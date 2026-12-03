# Music Academy Management System — Architecture & Blueprint

## 1. Proposed System Architecture

The **Music Academy Management System** is designed as a modular, three-tier web application:

1. **Presentation Layer (Frontend — React + Vite + Tailwind CSS)**
   - Single-Page Application (SPA) built with React 18+, React Router, Tailwind CSS, Lucide React icons, and Recharts.
   - Communicates exclusively over REST/JSON with the FastAPI backend using an Axios client configured with JWT Bearer token injection and global 401/error interceptors.
   - Dedicated role-aware shells and dashboards for **Main Admin** and **Staff**, while enforcing real security boundaries on the backend.
   - Visual identity: Dark Navy (`#0B1120` / `#111827`), Crisp White surfaces, and Subtle Purple (`#7C3AED` / `#8B5CF6`) accents inspired by classical & modern conservatory aesthetics.

2. **Application & API Layer (Backend — Python + FastAPI + SQLAlchemy + Pydantic)**
   - Organized into clean layers:
     - `core/`: Configuration (`pydantic-settings`), database session management, `Asia/Kolkata` timezone helpers, JWT creation/verification, Argon2/bcrypt password hashing, and RBAC dependencies.
     - `models/`: Normalized SQLAlchemy 2.0 ORM models with PostgreSQL indexes, partial unique indexes, foreign keys, and `created_at`/`updated_at` timestamps.
     - `schemas/`: Strict Pydantic v2 request/response DTOs with input validation.
     - `services/`: Business logic encapsulated cleanly—scheduling conflict engine, capacity checker, attendance deduplication & audit history, entry/exit state machine, notification dispatcher, and CSV/Excel/PDF report exporter.
     - `routers/`: Resource-oriented FastAPI routers documented automatically in Swagger UI (`/docs`) and ReDoc (`/redoc`).
     - `cli.py`: Secure initial Main Admin setup and optional seed commands via environment variables or interactive CLI prompts.

3. **Persistence Layer (Database — PostgreSQL 18)**
   - Normalized 10-table relational schema with timezone-aware `TIMESTAMPTZ` columns configured for `Asia/Kolkata`.
   - Enforces critical invariants at the database level via partial unique indexes:
     - At most **one active `MAIN_ADMIN`** user (`WHERE role = 'MAIN_ADMIN' AND is_active = true`).
     - At most **one active staff assignment** per student (`WHERE is_active = true`).
     - At most **one active check-in** per student (`WHERE status = 'CHECKED_IN'`), preventing double check-ins.
     - Unique attendance per `(student_id, class_schedule_id)` to prevent duplicate session records.
   - Schema versioned with Alembic migrations and mirrored in `database/schema.sql`.

---

## 2. Database Schema (10 Normalized Tables)

| # | Table | Key Columns & Constraints | Purpose |
|---|-------|---------------------------|---------|
| 1 | `users` | `id` (PK), `username` (UQ), `email` (UQ), `password_hash`, `role` (`MAIN_ADMIN`/`STAFF`), `is_active`, partial UQ on active `MAIN_ADMIN` | Authentication & RBAC identity |
| 2 | `staff_profiles` | `id` (PK), `user_id` (FK->`users`, UQ), `staff_code` (UQ), `full_name`, `phone`, `address`, `profile_picture_url`, `specializations` (JSONB), `joining_date`, `status` | Staff profile & instrument specializations |
| 3 | `instruments` | `id` (PK), `name` (UQ), `description`, `is_active` | Canonical instrument catalog (Keyboard, Piano, Guitar, Violin, Drums, Flute, Vocal, Other) |
| 4 | `students` | `id` (PK), `student_code` (UQ, auto-generated `STU-YYYY-XXXX`), `full_name`, `date_of_birth`, `age`, `gender`, `phone`, `guardian_name`, `guardian_phone`, `email`, `address`, `profile_photo_url`, `instrument_id` (FK->`instruments`), `skill_level`, `joining_date`, `status`, `registered_by_user_id` (FK->`users`) | Student master records |
| 5 | `student_staff_assignments` | `id` (PK), `student_id` (FK->`students`), `staff_id` (FK->`staff_profiles`), `assigned_by_user_id` (FK->`users`), `assigned_at`, `is_active`, partial UQ on `student_id WHERE is_active = true` | Current & historical student-to-staff assignments |
| 6 | `class_schedules` | `id` (PK), `student_id` (FK->`students`), `instrument_id` (FK->`instruments`), `staff_id` (FK->`staff_profiles`), `class_date`, `start_time`, `end_time`, `duration_minutes`, `recurrence_type`, `recurrence_days` (JSONB), `recurrence_group_id` (UUID), `class_capacity`, `status`, `notes`, `created_by_user_id` | Class time slot allocations & conflict prevention |
| 7 | `attendance` | `id` (PK), `student_id` (FK->`students`), `staff_id` (FK->`staff_profiles`), `class_schedule_id` (FK->`class_schedules`, nullable), `attendance_date`, `status` (`PRESENT`/`ABSENT`/`LATE`/`LEAVE`), `remarks`, `marked_by_user_id`, `updated_by_user_id`, UQ `(student_id, class_schedule_id)` | Class session attendance records |
| 8 | `student_entry_exit` | `id` (PK), `student_id` (FK->`students`), `class_schedule_id` (FK->`class_schedules`, nullable), `entry_date`, `in_time`, `out_time`, `duration_minutes`, `expected_duration_minutes`, `is_overstay`, `status` (`CHECKED_IN`/`CHECKED_OUT`), `recorded_in_by_user_id`, `recorded_out_by_user_id`, `correction_reason`, `corrected_by_user_id`, `corrected_at`, partial UQ on `student_id WHERE status = 'CHECKED_IN'` | Physical IN-TIME / OUT-TIME academy presence |
| 9 | `notifications` | `id` (PK), `recipient_user_id` (FK->`users`), `title`, `message`, `category`, `entity_type`, `entity_id`, `is_read`, `read_at` | Targeted in-app alerts for Main Admin and Staff |
| 10 | `audit_logs` | `id` (PK), `actor_user_id` (FK->`users`), `action`, `entity_type`, `entity_id`, `old_values` (JSONB), `new_values` (JSONB), `reason`, `ip_address` | Tamper-evident history for edits, corrections, resets & RBAC events |

---

## 3. Project Folder Structure

```text
music-academy-management/
├── .env.example
├── README.md
├── backend/
│   ├── .env.example
│   ├── alembic.ini
│   ├── alembic/
│   ├── app/
│   │   ├── main.py
│   │   ├── cli.py
│   │   ├── core/
│   │   ├── models/
│   │   ├── schemas/
│   │   ├── services/
│   │   └── routers/
│   ├── tests/
│   ├── uploads/
│   └── requirements.txt
├── database/
│   ├── schema.sql
│   └── seed_instruments.sql
├── documentation/
│   ├── ARCHITECTURE.md
│   └── API_AND_SETUP.md
└── frontend/
    ├── .env.example
    ├── index.html
    ├── package.json
    ├── tailwind.config.js
    ├── vite.config.js
    └── src/
        ├── api/
        ├── context/
        ├── components/
        └── pages/
```

---

## 4. Development Phases

- **Phase 1 — Foundation, Database Schema & Initial Admin Setup**
  - Configure FastAPI project structure, `Asia/Kolkata` timezone module, PostgreSQL connection, all 10 SQLAlchemy models, Alembic migrations, `database/schema.sql`, instrument seeding, and secure CLI for initial Main Admin creation.
- **Phase 2 — Authentication, RBAC, Staff, Student & Scheduling APIs**
  - Implement JWT auth, Argon2/bcrypt password hashing, strict role-based dependencies, Staff Management (unlimited staff, password resets, activation, safe deletion), Student Management (auto `STU-YYYY-XXXX` IDs, photo upload, search/filter/export, assignment scoping), and Class Scheduling with overlap & capacity validation.
- **Phase 3 — Attendance, Entry/Exit Tracking, Notifications & Reports**
  - Implement Attendance (daily/bulk marking, duplicate protection, edit audit logs), IN-TIME/OUT-TIME state machine (single active check-in constraint, overstay detection, authorized corrections), Notification triggers, Dashboard analytics aggregations, and CSV/Excel/PDF report exports.
- **Phase 4 — Frontend UI/UX & Full API Integration**
  - Build the Dark Navy / White / Purple SaaS UI with music-themed Login, Main Admin Dashboard, Staff Dashboard, Staff Management, Student Directory & Profiles, Interactive Calendar/Schedule Manager, Attendance Board, Live Entry/Exit Console, Reports & Export Center, and Notifications.
- **Phase 5 — End-to-End Verification & Testing**
  - Execute automated backend workflow tests covering all 14 required security and functional workflows, verify PostgreSQL persistence, build and run the frontend against the live backend, and validate responsive UI behavior.
