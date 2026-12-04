from datetime import date, timedelta


def _login(client, username: str, password: str) -> str:
    res = client.post("/api/v1/auth/login", json={"username": username, "password": password})
    assert res.status_code == 200, res.text
    return res.json()["access_token"]


def _headers(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def test_full_academy_workflows(client):
    # 1. Main Admin login
    admin_token = _login(client, "testadmin", "AdminPass@123")
    admin_hdrs = _headers(admin_token)

    me_res = client.get("/api/v1/auth/me", headers=admin_hdrs)
    assert me_res.status_code == 200
    assert me_res.json()["role"] == "MAIN_ADMIN"

    # Fetch instruments
    inst_res = client.get("/api/v1/instruments", headers=admin_hdrs)
    assert inst_res.status_code == 200
    instruments = {i["name"]: i["id"] for i in inst_res.json()}
    assert "Piano" in instruments and "Guitar" in instruments

    # 2. Main Admin creates 5 staff accounts (verifying initial 4 + unlimited additional staff)
    staff_ids = []
    for idx in range(1, 6):
        res = client.post(
            "/api/v1/staff",
            headers=admin_hdrs,
            json={
                "full_name": f"Instructor {idx}",
                "email": f"staff{idx}@academy.com",
                "phone": f"987650000{idx}",
                "address": "Chennai, India",
                "specializations": ["Piano", "Guitar"],
                "joining_date": date.today().isoformat(),
                "username": f"staff{idx}",
                "password": "StaffPass@123",
            },
        )
        assert res.status_code == 201, res.text
        staff_ids.append(res.json()["id"])
    assert len(staff_ids) == 5

    staff1_id, staff2_id = staff_ids[0], staff_ids[1]

    # 3. Main Admin adds a student
    st1_res = client.post(
        "/api/v1/students",
        headers=admin_hdrs,
        json={
            "full_name": "Aarav Sharma",
            "date_of_birth": "2012-05-14",
            "gender": "Male",
            "phone": "9988776655",
            "guardian_name": "Rajesh Sharma",
            "guardian_phone": "9988776650",
            "email": "aarav@student.com",
            "address": "Indiranagar",
            "instrument_id": instruments["Piano"],
            "skill_level": "Intermediate",
            "class_mode": "Online",
            "joining_date": date.today().isoformat(),
            "status": "ACTIVE",
        },
    )
    assert st1_res.status_code == 201, st1_res.text
    student1 = st1_res.json()
    assert student1["student_code"].startswith("STU-")
    assert student1["class_mode"] == "Online"

    # 4. Staff logs in
    staff1_token = _login(client, "staff1", "StaffPass@123")
    staff1_hdrs = _headers(staff1_token)

    # 5. Staff registers a student
    st2_res = client.post(
        "/api/v1/students",
        headers=staff1_hdrs,
        json={
            "full_name": "Meera Nair",
            "date_of_birth": "2014-08-20",
            "gender": "Female",
            "phone": "9123456789",
            "guardian_name": "Lakshmi Nair",
            "guardian_phone": "9123456780",
            "instrument_id": instruments["Guitar"],
            "skill_level": "Beginner",
            "joining_date": date.today().isoformat(),
            "status": "ACTIVE",
        },
    )
    assert st2_res.status_code == 201, st2_res.text
    student2 = st2_res.json()
    assert student2["assigned_staff_id"] == staff1_id

    # 6. Main Admin assigns student1 to staff1
    assign_res = client.post(
        f"/api/v1/students/{student1['id']}/assign-staff",
        headers=admin_hdrs,
        json={"staff_id": staff1_id, "notes": "Primary piano instructor"},
    )
    assert assign_res.status_code == 200, assign_res.text
    assert assign_res.json()["assigned_staff_id"] == staff1_id

    # 7. Main Admin allocates a class time slot for student1 with staff1
    today_iso = date.today().isoformat()
    sch1_res = client.post(
        "/api/v1/schedules",
        headers=admin_hdrs,
        json={
            "student_id": student1["id"],
            "instrument_id": instruments["Piano"],
            "staff_id": staff1_id,
            "class_date": today_iso,
            "start_time": "16:00",
            "end_time": "17:00",
            "recurrence_type": "NONE",
            "class_capacity": 1,
        },
    )
    assert sch1_res.status_code == 201, sch1_res.text
    schedule1_id = sch1_res.json()[0]["id"]

    # 8a. System prevents overlapping schedule for the SAME staff member
    overlap_staff_res = client.post(
        "/api/v1/schedules",
        headers=admin_hdrs,
        json={
            "student_id": student2["id"],
            "instrument_id": instruments["Guitar"],
            "staff_id": staff1_id,
            "class_date": today_iso,
            "start_time": "16:30",
            "end_time": "17:30",
            "recurrence_type": "NONE",
            "class_capacity": 1,
        },
    )
    assert overlap_staff_res.status_code == 409, overlap_staff_res.text

    # 8b. System prevents conflicting schedule for the SAME student even with different staff
    overlap_student_res = client.post(
        "/api/v1/schedules",
        headers=admin_hdrs,
        json={
            "student_id": student1["id"],
            "instrument_id": instruments["Guitar"],
            "staff_id": staff2_id,
            "class_date": today_iso,
            "start_time": "16:00",
            "end_time": "17:00",
            "recurrence_type": "NONE",
            "class_capacity": 1,
        },
    )
    assert overlap_student_res.status_code == 409, overlap_student_res.text

    # 8c. System ALLOWS same time slot for DIFFERENT staff and DIFFERENT student
    sch2_res = client.post(
        "/api/v1/schedules",
        headers=admin_hdrs,
        json={
            "student_id": student2["id"],
            "instrument_id": instruments["Guitar"],
            "staff_id": staff2_id,
            "class_date": today_iso,
            "start_time": "16:00",
            "end_time": "17:00",
            "recurrence_type": "NONE",
            "class_capacity": 1,
        },
    )
    assert sch2_res.status_code == 201, sch2_res.text

    # 9. Staff marks attendance (and duplicate is prevented + edit writes audit history)
    att_res = client.post(
        "/api/v1/attendance",
        headers=staff1_hdrs,
        json={
            "student_id": student1["id"],
            "class_schedule_id": schedule1_id,
            "attendance_date": today_iso,
            "status": "PRESENT",
            "remarks": "On time",
        },
    )
    assert att_res.status_code == 201, att_res.text
    attendance_id = att_res.json()["id"]

    dup_att_res = client.post(
        "/api/v1/attendance",
        headers=staff1_hdrs,
        json={
            "student_id": student1["id"],
            "class_schedule_id": schedule1_id,
            "attendance_date": today_iso,
            "status": "LATE",
            "remarks": "Duplicate test",
        },
    )
    assert dup_att_res.status_code == 409

    edit_att_res = client.put(
        f"/api/v1/attendance/{attendance_id}",
        headers=staff1_hdrs,
        json={"status": "LATE", "remarks": "Arrived 10 mins late", "reason": "Verified gate log"},
    )
    assert edit_att_res.status_code == 200
    assert edit_att_res.json()["status"] == "LATE"

    audit_res = client.get(f"/api/v1/attendance/{attendance_id}/audit", headers=staff1_hdrs)
    assert audit_res.status_code == 200
    assert len(audit_res.json()) >= 2

    # 10. Staff records student IN-TIME (and duplicate check-in prevented)
    checkin_res = client.post(
        "/api/v1/entry-exit/check-in",
        headers=staff1_hdrs,
        json={"student_id": student1["id"]},
    )
    assert checkin_res.status_code == 201, checkin_res.text
    assert checkin_res.json()["status"] == "CHECKED_IN"

    dup_checkin_res = client.post(
        "/api/v1/entry-exit/check-in",
        headers=staff1_hdrs,
        json={"student_id": student1["id"]},
    )
    assert dup_checkin_res.status_code == 409

    # Cannot check out a student who is not checked in
    bad_checkout = client.post(
        "/api/v1/entry-exit/check-out",
        headers=staff1_hdrs,
        json={"student_id": student2["id"]},
    )
    assert bad_checkout.status_code == 400

    # 11. Staff records student OUT-TIME
    checkout_res = client.post(
        "/api/v1/entry-exit/check-out",
        headers=staff1_hdrs,
        json={"student_id": student1["id"]},
    )
    assert checkout_res.status_code == 200, checkout_res.text
    assert checkout_res.json()["status"] == "CHECKED_OUT"
    assert checkout_res.json()["duration_minutes"] is not None

    # 12. Admin views attendance reports and exports CSV/Excel/PDF
    for rtype in ["daily_attendance", "student_attendance_percentage", "staff_wise_students", "instrument_wise_students"]:
        rep_res = client.get(f"/api/v1/reports/{rtype}", headers=admin_hdrs)
        assert rep_res.status_code == 200, rep_res.text

    for fmt in ["csv", "excel", "pdf"]:
        exp_res = client.get(f"/api/v1/reports/daily_attendance/export?format={fmt}", headers=admin_hdrs)
        assert exp_res.status_code == 200
        assert len(exp_res.content) > 50

    # 13. Admin views student entry/exit history & dashboard
    ee_res = client.get("/api/v1/entry-exit", headers=admin_hdrs)
    assert ee_res.status_code == 200
    assert len(ee_res.json()) >= 1

    dash_res = client.get("/api/v1/dashboard/admin", headers=admin_hdrs)
    assert dash_res.status_code == 200
    assert dash_res.json()["total_active_staff"] == 5
    assert dash_res.json()["todays_entry_count"] >= 1

    # 14. Staff CANNOT access unauthorized admin endpoints
    assert client.get("/api/v1/staff", headers=staff1_hdrs).status_code == 403
    assert client.post("/api/v1/staff", headers=staff1_hdrs, json={}).status_code in (403, 422)
    # Explicit valid payload check on admin-only endpoints to ensure 403 RBAC fires before/at auth
    assert (
        client.post(
            "/api/v1/schedules",
            headers=staff1_hdrs,
            json={
                "student_id": student1["id"],
                "instrument_id": instruments["Piano"],
                "staff_id": staff1_id,
                "class_date": (date.today() + timedelta(days=1)).isoformat(),
                "start_time": "10:00",
                "end_time": "11:00",
            },
        ).status_code
        == 403
    )
    assert (
        client.post(
            f"/api/v1/students/{student1['id']}/assign-staff",
            headers=staff1_hdrs,
            json={"staff_id": staff2_id},
        ).status_code
        == 403
    )
    assert client.get("/api/v1/reports/daily_attendance", headers=staff1_hdrs).status_code == 403
    assert client.get("/api/v1/dashboard/admin", headers=staff1_hdrs).status_code == 403

    # 15. Main Admin creates a Manager account and verifies Manager has ALL Main Admin access
    mgr_res = client.post(
        "/api/v1/staff",
        headers=admin_hdrs,
        json={
            "full_name": "Academy Manager",
            "email": "manager@academy.com",
            "phone": "9876599999",
            "address": "Chennai, India",
            "specializations": ["Piano"],
            "joining_date": date.today().isoformat(),
            "username": "manager1",
            "password": "ManagerPass@123",
            "role": "MANAGER",
        },
    )
    assert mgr_res.status_code == 201, mgr_res.text
    assert mgr_res.json()["role"] == "MANAGER"
    mgr_profile_id = mgr_res.json()["id"]

    mgr_token = _login(client, "manager1", "ManagerPass@123")
    mgr_hdrs = _headers(mgr_token)

    assert client.get("/api/v1/dashboard/admin", headers=mgr_hdrs).status_code == 200
    assert client.get("/api/v1/dashboard/manager", headers=mgr_hdrs).status_code == 200

    # Manager ONLY sees Staff accounts (not himself / other Managers); Main Admin sees both Managers and Staff
    mgr_staff_list = client.get("/api/v1/staff", headers=mgr_hdrs)
    assert mgr_staff_list.status_code == 200
    assert all(item["role"] == "STAFF" for item in mgr_staff_list.json())
    assert len(mgr_staff_list.json()) == 5
    assert client.get(f"/api/v1/staff/{mgr_profile_id}", headers=mgr_hdrs).status_code == 403

    admin_staff_list = client.get("/api/v1/staff", headers=admin_hdrs)
    assert admin_staff_list.status_code == 200
    assert any(item["role"] == "MANAGER" for item in admin_staff_list.json())
    assert len(admin_staff_list.json()) == 6
    assert client.get("/api/v1/reports/daily_attendance", headers=mgr_hdrs).status_code == 200
    assert (
        client.post(
            f"/api/v1/students/{student1['id']}/assign-staff",
            headers=mgr_hdrs,
            json={"staff_id": staff2_id, "notes": "Assigned by Manager"},
        ).status_code
        == 200
    )
    assert (
        client.post(
            "/api/v1/schedules",
            headers=mgr_hdrs,
            json={
                "student_id": student1["id"],
                "instrument_id": instruments["Piano"],
                "staff_id": staff2_id,
                "class_date": (date.today() + timedelta(days=2)).isoformat(),
                "start_time": "11:00",
                "end_time": "12:00",
                "class_mode": "Online",
            },
        ).status_code
        == 201
    )

    # 16. Delete student only after inactivating (Admin, Manager, and Staff)
    assert client.delete(f"/api/v1/students/{student2['id']}", headers=staff1_hdrs).status_code == 400
    assert (
        client.patch(
            f"/api/v1/students/{student2['id']}/status",
            headers=staff1_hdrs,
            json={"status": "INACTIVE"},
        ).status_code
        == 200
    )
    assert client.delete(f"/api/v1/students/{student2['id']}", headers=staff1_hdrs).status_code == 200

    # Manager can also inactivate and delete an assigned student
    assert (
        client.patch(
            f"/api/v1/students/{student1['id']}/status",
            headers=mgr_hdrs,
            json={"status": "INACTIVE"},
        ).status_code
        == 200
    )
    assert client.delete(f"/api/v1/students/{student1['id']}", headers=mgr_hdrs).status_code == 200

    # 17. Delete staff only after inactivating (Admin and Manager)
    assert client.delete(f"/api/v1/staff/{staff1_id}", headers=mgr_hdrs).status_code == 400
    assert (
        client.patch(
            f"/api/v1/staff/{staff1_id}/status",
            headers=mgr_hdrs,
            json={"status": "INACTIVE"},
        ).status_code
        == 200
    )
    assert client.delete(f"/api/v1/staff/{staff1_id}", headers=mgr_hdrs).status_code == 200

    # Admin can inactivate and delete Manager too
    assert (
        client.patch(
            f"/api/v1/staff/{mgr_profile_id}/status",
            headers=admin_hdrs,
            json={"status": "INACTIVE"},
        ).status_code
        == 200
    )
    assert client.delete(f"/api/v1/staff/{mgr_profile_id}", headers=admin_hdrs).status_code == 200

    # 18. Uploaded photos are persisted directly in PostgreSQL and served via API + legacy path
    from io import BytesIO
    from PIL import Image

    img_buf = BytesIO()
    Image.new("RGB", (64, 64), color=(15, 23, 42)).save(img_buf, format="JPEG")
    img_buf.seek(0)
    up_res = client.post(
        "/api/v1/uploads/photo",
        headers=admin_hdrs,
        files={"file": ("avatar.jpg", img_buf.getvalue(), "image/jpeg")},
    )
    assert up_res.status_code == 200, up_res.text
    up_data = up_res.json()
    assert up_data["url"].startswith("/api/v1/uploads/")
    fetched = client.get(up_data["url"])
    assert fetched.status_code == 200
    assert fetched.headers["content-type"] == "image/jpeg"
    assert len(fetched.content) > 0
    legacy_fetched = client.get(f"/uploads/{up_data['filename']}")
    assert legacy_fetched.status_code == 200
    assert legacy_fetched.content == fetched.content
