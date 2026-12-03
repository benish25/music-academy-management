-- Music Academy Management System - PostgreSQL 18 Normalized Schema
-- Timezone: Asia/Kolkata

SET TIME ZONE 'Asia/Kolkata';

CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- 1. users
CREATE TABLE IF NOT EXISTS users (
    id SERIAL PRIMARY KEY,
    username VARCHAR(64) NOT NULL UNIQUE,
    email VARCHAR(255) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    role VARCHAR(20) NOT NULL CHECK (role IN ('MAIN_ADMIN', 'MANAGER', 'STAFF')),
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    last_login_at TIMESTAMPTZ NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Enforce that only ONE active MAIN_ADMIN account can exist
CREATE UNIQUE INDEX IF NOT EXISTS uq_single_active_main_admin
    ON users (role)
    WHERE role = 'MAIN_ADMIN' AND is_active = TRUE;

CREATE INDEX IF NOT EXISTS ix_users_role_active ON users (role, is_active);

-- 2. staff_profiles
CREATE TABLE IF NOT EXISTS staff_profiles (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL UNIQUE REFERENCES users(id) ON DELETE RESTRICT,
    staff_code VARCHAR(32) NOT NULL UNIQUE,
    full_name VARCHAR(150) NOT NULL,
    phone VARCHAR(30) NOT NULL,
    address TEXT NOT NULL DEFAULT '',
    profile_picture_url VARCHAR(500) NULL,
    specializations JSONB NOT NULL DEFAULT '[]'::jsonb,
    joining_date DATE NOT NULL DEFAULT CURRENT_DATE,
    status VARCHAR(20) NOT NULL DEFAULT 'ACTIVE' CHECK (status IN ('ACTIVE', 'INACTIVE')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS ix_staff_profiles_status ON staff_profiles (status);
CREATE INDEX IF NOT EXISTS ix_staff_profiles_full_name ON staff_profiles (full_name);

-- 3. instruments
CREATE TABLE IF NOT EXISTS instruments (
    id SERIAL PRIMARY KEY,
    name VARCHAR(80) NOT NULL UNIQUE,
    description TEXT NOT NULL DEFAULT '',
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 4. students
CREATE TABLE IF NOT EXISTS students (
    id SERIAL PRIMARY KEY,
    student_code VARCHAR(32) NOT NULL UNIQUE,
    full_name VARCHAR(150) NOT NULL,
    date_of_birth DATE NOT NULL,
    age INTEGER NOT NULL CHECK (age >= 2 AND age <= 120),
    gender VARCHAR(20) NOT NULL CHECK (gender IN ('Male', 'Female', 'Other', 'Prefer not to say')),
    phone VARCHAR(30) NOT NULL,
    guardian_name VARCHAR(150) NOT NULL DEFAULT '',
    guardian_phone VARCHAR(30) NOT NULL DEFAULT '',
    email VARCHAR(255) NULL,
    address TEXT NOT NULL DEFAULT '',
    profile_photo_url VARCHAR(500) NULL,
    instrument_id INTEGER NOT NULL REFERENCES instruments(id) ON DELETE RESTRICT,
    skill_level VARCHAR(20) NOT NULL CHECK (skill_level IN ('Beginner', 'Intermediate', 'Advanced')),
    class_mode VARCHAR(20) NOT NULL DEFAULT 'Offline' CHECK (class_mode IN ('Online', 'Offline')),
    joining_date DATE NOT NULL DEFAULT CURRENT_DATE,
    status VARCHAR(20) NOT NULL DEFAULT 'ACTIVE' CHECK (status IN ('ACTIVE', 'INACTIVE')),
    registered_by_user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS ix_students_instrument ON students (instrument_id);
CREATE INDEX IF NOT EXISTS ix_students_status ON students (status);
CREATE INDEX IF NOT EXISTS ix_students_full_name ON students (full_name);
CREATE INDEX IF NOT EXISTS ix_students_registered_by ON students (registered_by_user_id);

-- 5. student_staff_assignments
CREATE TABLE IF NOT EXISTS student_staff_assignments (
    id SERIAL PRIMARY KEY,
    student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
    staff_id INTEGER NOT NULL REFERENCES staff_profiles(id) ON DELETE RESTRICT,
    assigned_by_user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
    assigned_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    notes TEXT NOT NULL DEFAULT '',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Only one active staff assignment per student at a time
CREATE UNIQUE INDEX IF NOT EXISTS uq_active_student_assignment
    ON student_staff_assignments (student_id)
    WHERE is_active = TRUE;

CREATE INDEX IF NOT EXISTS ix_assignments_staff_active
    ON student_staff_assignments (staff_id, is_active);

-- 6. class_schedules
CREATE TABLE IF NOT EXISTS class_schedules (
    id SERIAL PRIMARY KEY,
    student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
    instrument_id INTEGER NOT NULL REFERENCES instruments(id) ON DELETE RESTRICT,
    staff_id INTEGER NOT NULL REFERENCES staff_profiles(id) ON DELETE RESTRICT,
    class_date DATE NOT NULL,
    start_time TIME NOT NULL,
    end_time TIME NOT NULL,
    duration_minutes INTEGER NOT NULL CHECK (duration_minutes > 0),
    class_mode VARCHAR(20) NOT NULL DEFAULT 'Offline' CHECK (class_mode IN ('Online', 'Offline')),
    recurrence_type VARCHAR(20) NOT NULL DEFAULT 'NONE' CHECK (recurrence_type IN ('NONE', 'DAILY', 'WEEKDAYS')),
    recurrence_days JSONB NOT NULL DEFAULT '[]'::jsonb,
    recurrence_group_id VARCHAR(64) NULL,
    class_capacity INTEGER NOT NULL DEFAULT 1 CHECK (class_capacity >= 1),
    status VARCHAR(20) NOT NULL DEFAULT 'SCHEDULED' CHECK (status IN ('SCHEDULED', 'COMPLETED', 'CANCELLED', 'RESCHEDULED')),
    notes TEXT NOT NULL DEFAULT '',
    created_by_user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT ck_schedule_time_order CHECK (end_time > start_time)
);

CREATE INDEX IF NOT EXISTS ix_schedules_staff_date ON class_schedules (staff_id, class_date, status);
CREATE INDEX IF NOT EXISTS ix_schedules_student_date ON class_schedules (student_id, class_date, status);
CREATE INDEX IF NOT EXISTS ix_schedules_date ON class_schedules (class_date);
CREATE INDEX IF NOT EXISTS ix_schedules_instrument ON class_schedules (instrument_id);

-- 7. attendance
CREATE TABLE IF NOT EXISTS attendance (
    id SERIAL PRIMARY KEY,
    student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
    staff_id INTEGER NOT NULL REFERENCES staff_profiles(id) ON DELETE RESTRICT,
    class_schedule_id INTEGER NULL REFERENCES class_schedules(id) ON DELETE SET NULL,
    attendance_date DATE NOT NULL,
    status VARCHAR(20) NOT NULL CHECK (status IN ('PRESENT', 'ABSENT', 'LATE', 'LEAVE')),
    remarks TEXT NOT NULL DEFAULT '',
    marked_by_user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
    updated_by_user_id INTEGER NULL REFERENCES users(id) ON DELETE SET NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE UNIQUE INDEX IF NOT EXISTS uq_attendance_student_schedule
    ON attendance (student_id, class_schedule_id)
    WHERE class_schedule_id IS NOT NULL;

CREATE UNIQUE INDEX IF NOT EXISTS uq_attendance_student_date_nosched
    ON attendance (student_id, attendance_date)
    WHERE class_schedule_id IS NULL;

CREATE INDEX IF NOT EXISTS ix_attendance_date_status ON attendance (attendance_date, status);
CREATE INDEX IF NOT EXISTS ix_attendance_staff_date ON attendance (staff_id, attendance_date);
CREATE INDEX IF NOT EXISTS ix_attendance_student ON attendance (student_id);

-- 8. student_entry_exit
CREATE TABLE IF NOT EXISTS student_entry_exit (
    id SERIAL PRIMARY KEY,
    student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
    class_schedule_id INTEGER NULL REFERENCES class_schedules(id) ON DELETE SET NULL,
    entry_date DATE NOT NULL,
    in_time TIMESTAMPTZ NOT NULL,
    out_time TIMESTAMPTZ NULL,
    duration_minutes INTEGER NULL,
    expected_duration_minutes INTEGER NULL,
    is_overstay BOOLEAN NOT NULL DEFAULT FALSE,
    status VARCHAR(20) NOT NULL DEFAULT 'CHECKED_IN' CHECK (status IN ('CHECKED_IN', 'CHECKED_OUT')),
    recorded_in_by_user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
    recorded_out_by_user_id INTEGER NULL REFERENCES users(id) ON DELETE SET NULL,
    correction_reason TEXT NULL,
    corrected_by_user_id INTEGER NULL REFERENCES users(id) ON DELETE SET NULL,
    corrected_at TIMESTAMPTZ NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- A student cannot check in twice without checking out
CREATE UNIQUE INDEX IF NOT EXISTS uq_active_student_checkin
    ON student_entry_exit (student_id)
    WHERE status = 'CHECKED_IN';

CREATE INDEX IF NOT EXISTS ix_entry_exit_date_status ON student_entry_exit (entry_date, status);
CREATE INDEX IF NOT EXISTS ix_entry_exit_student ON student_entry_exit (student_id, entry_date);

-- 9. notifications
CREATE TABLE IF NOT EXISTS notifications (
    id SERIAL PRIMARY KEY,
    recipient_user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    title VARCHAR(200) NOT NULL,
    message TEXT NOT NULL,
    category VARCHAR(60) NOT NULL,
    entity_type VARCHAR(60) NULL,
    entity_id INTEGER NULL,
    is_read BOOLEAN NOT NULL DEFAULT FALSE,
    read_at TIMESTAMPTZ NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS ix_notifications_recipient_unread
    ON notifications (recipient_user_id, is_read, created_at DESC);

-- 10. audit_logs
CREATE TABLE IF NOT EXISTS audit_logs (
    id SERIAL PRIMARY KEY,
    actor_user_id INTEGER NULL REFERENCES users(id) ON DELETE SET NULL,
    action VARCHAR(80) NOT NULL,
    entity_type VARCHAR(80) NOT NULL,
    entity_id INTEGER NULL,
    old_values JSONB NULL,
    new_values JSONB NULL,
    reason TEXT NULL,
    ip_address VARCHAR(64) NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS ix_audit_logs_entity ON audit_logs (entity_type, entity_id);
CREATE INDEX IF NOT EXISTS ix_audit_logs_created_at ON audit_logs (created_at DESC);
