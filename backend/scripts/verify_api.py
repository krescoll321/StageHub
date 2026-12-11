"""Exercise the HTTP API against the seeded demo production (run seed.py first).

The API commits through its own sessions, so this script puts back whatever it changes.
"""
import asyncio
import os
import sys
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import httpx
from sqlalchemy import delete, select, update

from app.api import ALL_PERMISSIONS, app
from app.db.models import Attendance, Casting, Character, ProductionMember, User
from app.db.session import session_scope

PASSWORD = "demo123"
PERFORMER_DEFAULTS = ["dashboard.view", "schedule.view", "roster.view"]
MANAGER_DEFAULTS = {
    "dashboard.view",
    "schedule.view",
    "schedule.edit",
    "roster.view",
    "attendance.view",
    "attendance.edit",
    "reports.view",
    "reports.create",
}

failures = 0


def ok(label):
    print(f"OK: {label}")


def fail(label):
    global failures
    failures += 1
    print(f"FAIL: {label}")


def check(label, condition):
    ok(label) if condition else fail(label)


def new_client():
    # https base so the Secure login cookie is sent back
    return httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="https://test")


async def login(email):
    client = new_client()
    r = await client.post("/api/auth/login", data={"username": email, "password": PASSWORD})
    check(f"login as {email}", r.status_code == 204)
    return client


def stored(email):
    """(role, permissions) as stored on the membership row."""
    with session_scope() as session:
        member = session.execute(
            select(ProductionMember)
            .join(User, User.id == ProductionMember.user_id)
            .where(User.email == email)
        ).scalar_one()
        return member.role, member.permissions


def player_of(character):
    """Email of the account currently cast as `character`."""
    with session_scope() as session:
        return session.scalar(
            select(User.email)
            .join(ProductionMember, ProductionMember.user_id == User.id)
            .join(Casting, Casting.member_id == ProductionMember.id)
            .join(Character, Character.id == Casting.character_id)
            .where(Character.name == character)
        )


def add_same_name_member(name):
    """A second account with an existing member's name. Returns (user id, member id)."""
    with session_scope() as session:
        production_id = session.scalar(select(ProductionMember.production_id).limit(1))
        user = User(
            id=uuid.uuid4(),
            email=f"{uuid.uuid4().hex[:8]}@example.com",
            hashed_password="x",
            is_active=True,
            is_verified=True,
            full_name=name,
        )
        session.add(user)
        session.flush()
        member = ProductionMember(
            id=uuid.uuid4(), user_id=user.id, production_id=production_id, role="cast"
        )
        session.add(member)
        return user.id, member.id


def remove_same_name_member(user_id, member_id, name):
    """Hand anything the extra account was given back to the real one, then delete it."""
    with session_scope() as session:
        original = session.scalar(
            select(ProductionMember.id)
            .join(User, User.id == ProductionMember.user_id)
            .where(User.full_name == name, ProductionMember.id != member_id)
        )
        session.execute(update(Casting).where(Casting.member_id == member_id).values(member_id=original))
        session.execute(delete(ProductionMember).where(ProductionMember.id == member_id))
        session.execute(delete(User).where(User.id == user_id))


async def run_checks(anon, admin, manager, performer):
    r_health = await anon.get("/api/health")
    check("health endpoint is public", r_health.status_code == 200 and r_health.json() == {"status": "ok"})
    check("anonymous request is refused", (await anon.get("/api/me")).status_code == 401)
    bad = new_client()
    r = await bad.post("/api/auth/login", data={"username": "admin@stagehub.com", "password": "nope"})
    check("wrong password is refused", r.status_code == 400)
    await bad.aclose()

    me = (await admin.get("/api/me")).json()
    check("administrator gets every permission", me["role"] == "Administrator" and me["permissions"] == ALL_PERMISSIONS)
    me = (await manager.get("/api/me")).json()
    check("stage manager role and permissions", me["role"] == "Stage Manager" and set(me["permissions"]) == MANAGER_DEFAULTS)
    me = (await performer.get("/api/me")).json()
    check("performer role and permissions", me["role"] == "Performer" and me["permissions"] == PERFORMER_DEFAULTS)

    scenes = (await manager.get("/api/scenes")).json()
    check("three scenes in order", [s["id"] for s in scenes] == ["1.1", "1.2", "2.1"])
    check(
        "scene 1.1 cast",
        scenes[0]["cast"]
        == [
            {"character": "Evan Hansen", "performer": "Test Performer 1"},
            {"character": "Heidi Hansen", "performer": "Test Performer 2"},
        ],
    )
    check("act comes from the label", [s["act"] for s in scenes] == [1, 1, 2])
    conflicts = (await manager.get("/api/conflicts")).json()
    check(
        "conflicts in the frontend's shape",
        conflicts[0] == {"performer": "Test Performer 1", "date": "2026-12-21", "startTime": "18:00", "endTime": "20:00"}
        and len(conflicts) == 2,
    )

    # rehearsals, calls/reminders, attendance check-in, and admin reports
    before = (await manager.get("/api/rehearsals")).json()
    rid = str(uuid.uuid4())
    body = {"id": rid, "sceneId": "1.1", "date": "2026-12-01", "startTime": "17:00", "endTime": "18:00", "room": "Studio B"}
    with session_scope() as session:
        admin_had_member = (
            session.scalar(
                select(ProductionMember.id)
                .join(User, User.id == ProductionMember.user_id)
                .where(User.email == "admin@stagehub.com")
            )
            is not None
        )
    try:
        check("performer cannot schedule", (await performer.post("/api/rehearsals", json=body)).status_code == 403)
        check("end before start is rejected", (await manager.post("/api/rehearsals", json={**body, "endTime": "16:00"})).status_code == 422)
        check("unknown scene is rejected", (await manager.post("/api/rehearsals", json={**body, "sceneId": "9.9"})).status_code == 422)

        r = await manager.post("/api/rehearsals", json=body)
        made = r.json()
        check(
            "rehearsal create",
            r.status_code == 201
            and made["id"] == rid
            and made["act"] == 1
            and made["scene"] == "Scene 1"
            and made["startTime"] == "17:00"
            and made["room"] == "Studio B"
            and made["origin"] == "manual"
            and len(made["cast"]) == 2,
        )
        check("duplicate id is refused", (await manager.post("/api/rehearsals", json=body)).status_code == 409)

        previews = (await manager.get(f"/api/rehearsals/{rid}/reminders/preview")).json()
        check(
            "manual rehearsal populates calls for reminder previews",
            len(previews) == 2
            and all(p["phoneStatus"] == "ready" and "17:00" in p["message"] for p in previews),
        )

        r = await manager.put(f"/api/rehearsals/{rid}", json={**body, "sceneId": "2.1", "endTime": "19:00"})
        check("rehearsal update", r.status_code == 200 and r.json()["sceneId"] == "2.1" and r.json()["endTime"] == "19:00" and r.json()["act"] == 2)
        updated_previews = (await manager.get(f"/api/rehearsals/{rid}/reminders/preview")).json()
        check(
            "rehearsal update refreshes calls for new scene cast",
            [p["performer"] for p in updated_previews] == ["Test Performer 1", "Test Performer 4"],
        )

        att_rows = (await manager.get(f"/api/rehearsals/{rid}/attendance")).json()
        target_member_id = uuid.UUID(att_rows[0]["memberId"])
        r = await manager.put(
            f"/api/rehearsals/{rid}/attendance/{target_member_id}",
            json={"status": "present"},
        )
        with session_scope() as session:
            check_in = session.scalar(
                select(Attendance.check_in_time).where(
                    Attendance.rehearsal_id == uuid.UUID(rid),
                    Attendance.member_id == target_member_id,
                )
            )
        check("attendance present sets check_in_time", r.status_code == 200 and check_in is not None)
        r = await manager.put(
            f"/api/rehearsals/{rid}/attendance/{target_member_id}",
            json={"status": "absent"},
        )
        with session_scope() as session:
            check_in_after = session.scalar(
                select(Attendance.check_in_time).where(
                    Attendance.rehearsal_id == uuid.UUID(rid),
                    Attendance.member_id == target_member_id,
                )
            )
        check("attendance absent clears check_in_time", r.status_code == 200 and check_in_after is None)

        r = await admin.post(
            f"/api/rehearsals/{rid}/reports",
            json={"rehearsalNotes": "Admin test report"},
        )
        reports = (await manager.get("/api/reports")).json()
        check(
            "administrator can author a report",
            r.status_code == 201 and any(rep["id"] == r.json()["id"] for rep in reports),
        )

        listed = (await performer.get("/api/rehearsals")).json()
        check("performer sees the rehearsal", [x["id"] for x in listed if x["id"] == rid] == [rid])
        ghost = str(uuid.uuid4())
        check("unknown rehearsal is 404", (await manager.put(f"/api/rehearsals/{ghost}", json={**body, "id": ghost})).status_code == 404)
        check("body id must match the url", (await manager.put(f"/api/rehearsals/{rid}", json={**body, "id": ghost})).status_code == 422)
    finally:
        r = await manager.delete(f"/api/rehearsals/{rid}")
        if not admin_had_member:
            with session_scope() as session:
                admin_uid = session.scalar(select(User.id).where(User.email == "admin@stagehub.com"))
                session.execute(delete(ProductionMember).where(ProductionMember.user_id == admin_uid))
    check("rehearsal delete", r.status_code == 204)
    check("schedule is back to how it started", (await manager.get("/api/rehearsals")).json() == before)

    # solver generate and clear round trip (when schedule starts empty)
    if not before:
        try:
            gen = await manager.post("/api/schedule/generate")
            generated_rehearsals = (await manager.get("/api/rehearsals")).json()
            check(
                "solver generates 3 rehearsals in Main Stage",
                gen.status_code == 200
                and len(generated_rehearsals) == 3
                and all(item["origin"] == "solver" and item["room"] == "Main Stage" for item in generated_rehearsals),
            )
        finally:
            cleared = await manager.delete("/api/schedule/solver")
        check(
            "solver clear removes generated rehearsals",
            cleared.status_code == 200
            and cleared.json() == {"deleted": 3, "protected": 0}
            and (await manager.get("/api/rehearsals")).json() == [],
        )

    # conflicts CRUD
    perf_conflicts = (await performer.get("/api/conflicts/detail")).json()
    mgr_conflicts = (await manager.get("/api/conflicts/detail")).json()
    check("performer sees only own conflicts in detail", len(perf_conflicts) == 1 and perf_conflicts[0]["performer"] == "Test Performer 1")
    check("manager sees all 3 seeded conflicts including soft", len(mgr_conflicts) == 3 and any(not c["isHard"] for c in mgr_conflicts))
    other_member_id = next(c["memberId"] for c in mgr_conflicts if c["performer"] != "Test Performer 1")
    created_conflict_id = None
    try:
        check(
            "conflict end before start is rejected",
            (await performer.post("/api/conflicts", json={"date": "2026-12-28", "startTime": "19:00", "endTime": "18:00", "isHard": True})).status_code == 422,
        )
        check(
            "performer cannot add conflict for someone else",
            (await performer.post("/api/conflicts", json={"memberId": other_member_id, "date": "2026-12-28", "startTime": "18:00", "endTime": "19:00", "isHard": True})).status_code == 403,
        )
        r = await performer.post(
            "/api/conflicts",
            json={"date": "2026-12-28", "startTime": "18:00", "endTime": "19:00", "isHard": False, "note": "Doctor"},
        )
        created_conflict_id = r.json().get("id")
        check("performer creates soft conflict", r.status_code == 201 and r.json()["isHard"] is False and r.json()["note"] == "Doctor")
        r = await performer.put(
            f"/api/conflicts/{created_conflict_id}",
            json={"date": "2026-12-28", "startTime": "18:00", "endTime": "19:30", "isHard": True, "note": "Updated"},
        )
        check(
            "conflict update to hard appears in /api/conflicts",
            r.status_code == 200 and r.json()["isHard"] is True and len((await manager.get("/api/conflicts")).json()) == 3,
        )
    finally:
        if created_conflict_id:
            r = await performer.delete(f"/api/conflicts/{created_conflict_id}")
            check("conflict delete restores count", r.status_code == 204 and len((await manager.get("/api/conflicts")).json()) == 2)

    # rehearsal slots CRUD
    seeded_slots = (await performer.get("/api/slots")).json()
    check("performer sees the 6 seeded slots", len(seeded_slots) == 6)
    slot_body = {"date": "2026-12-29", "startTime": "18:00", "endTime": "19:30", "room": "Studio A"}
    check("performer cannot create slots", (await performer.post("/api/slots", json=slot_body)).status_code == 403)
    created_slot_id = None
    try:
        r = await manager.post("/api/slots", json=slot_body)
        created_slot_id = r.json().get("id")
        check("manager creates slot", r.status_code == 201 and r.json()["room"] == "Studio A")
        check("duplicate slot is rejected", (await manager.post("/api/slots", json=slot_body)).status_code == 409)
        r = await manager.put(f"/api/slots/{created_slot_id}", json={**slot_body, "room": "Black Box"})
        check("manager updates slot", r.status_code == 200 and r.json()["room"] == "Black Box")
    finally:
        if created_slot_id:
            r = await manager.delete(f"/api/slots/{created_slot_id}")
            check("slot delete restores count", r.status_code == 204 and len((await manager.get("/api/slots")).json()) == 6)

    # scenes CRUD
    scene_body = {"sceneLabel": "2.2", "title": "Scene 2", "pageStart": 61, "pageEnd": 75, "estMinutes": 50}
    check("performer cannot create scenes", (await performer.post("/api/scenes", json=scene_body)).status_code == 403)
    check("invalid page range is rejected", (await manager.post("/api/scenes", json={**scene_body, "pageStart": 80, "pageEnd": 70})).status_code == 422)
    check("duplicate scene label is rejected", (await manager.post("/api/scenes", json={**scene_body, "sceneLabel": "1.1"})).status_code == 409)
    created_scene_uuid = None
    temp_scene_rehearsal = str(uuid.uuid4())
    try:
        r = await manager.post("/api/scenes", json=scene_body)
        created_scene_uuid = r.json().get("sceneUuid")
        check("manager creates scene", r.status_code == 201 and r.json()["id"] == "2.2" and r.json()["estMinutes"] == 50)
        r = await manager.put(f"/api/scenes/{created_scene_uuid}", json={**scene_body, "estMinutes": 40})
        check("manager updates scene", r.status_code == 200 and r.json()["estMinutes"] == 40)
        await manager.post(
            "/api/rehearsals",
            json={"id": temp_scene_rehearsal, "sceneId": "2.2", "date": "2026-12-29", "startTime": "18:00", "endTime": "19:00"},
        )
        check("scene with rehearsal cannot be deleted", (await manager.delete(f"/api/scenes/{created_scene_uuid}")).status_code == 409)
    finally:
        await manager.delete(f"/api/rehearsals/{temp_scene_rehearsal}")
        if created_scene_uuid:
            r = await manager.delete(f"/api/scenes/{created_scene_uuid}")
            check("scene delete restores count", r.status_code == 204 and len((await manager.get("/api/scenes")).json()) == 3)

    # roster
    eligible = (await admin.get("/api/roster/members")).json()
    check("roster members endpoint returns the 5 production members", len(eligible) == 5)

    original = (await admin.get("/api/roster")).json()
    check("roster has four members", len(original) == 4 and original[0]["performer"] == "Test Performer 1")
    check("manager cannot edit the roster", (await manager.put("/api/roster", json=original)).status_code == 403)
    check("roster scene ids", {m["character"]: m["sceneIds"] for m in original}["Evan Hansen"] == ["1.1", "1.2", "2.1"])

    changed = [
        {**m, "sceneIds": ["1.1", "2.1"]}
        if m["character"] == "Zoe Murphy"
        else m
        for m in original
    ]

    member2 = next(
        m["memberId"]
        for m in original
        if m["performer"] == "Test Performer 2"
    )

    added = changed + [
        {
            "id": str(uuid.uuid4()),
            "memberId": member2,
            "performer": "Test Performer 2",
            "character": "Jared Kleinman",
            "sceneIds": ["1.2"],
        }
    ]
    try:
        check("unknown performer is rejected", (await admin.put("/api/roster", json=original + [{"id": str(uuid.uuid4()), "memberId": str(uuid.uuid4()), "performer": "Nobody", "character": "Evan Hansen", "sceneIds": ["1.1"]}])).status_code == 422)
        check("unknown scene is rejected", (await admin.put("/api/roster", json=[{**original[0], "sceneIds": ["9.9"]}])).status_code == 422)
        check("same person twice as one character is rejected", (await admin.put("/api/roster", json=original + [{**original[0], "id": str(uuid.uuid4())}])).status_code == 422)
        check("rejected edits changed nothing", (await admin.get("/api/roster")).json() == original)

        r = await admin.put("/api/roster", json=added)
        if r.status_code != 200:
            raise RuntimeError(f"Roster edit failed: {r.status_code} {r.text}")
        out = r.json()
        zoe = next(m for m in out if m["character"] == "Zoe Murphy")
        check("roster edit and add", r.status_code == 200 and len(out) == 5 and zoe["sceneIds"] == ["1.1", "2.1"])
        scene_cast = {s["id"]: [c["character"] for c in s["cast"]] for s in (await admin.get("/api/scenes")).json()}
        check("scene cast follows the roster", "Zoe Murphy" in scene_cast["1.1"])
    finally:
        r = await admin.put("/api/roster", json=original)
    with session_scope() as session:
        char_count = len(session.scalars(select(Character.id)).all())
    check("roster restored and orphan characters cleaned", r.status_code == 200 and r.json() == original and char_count == 4)

    # two members with the same name: saving must never move a casting to the wrong one
    evan_before = player_of("Evan Hansen")
    twin_user, twin_member = add_same_name_member("Test Performer 1")
    try:
        r = await admin.put("/api/roster", json=original)
        check("unchanged save with a same-name member succeeds", r.status_code == 200)
        check("unchanged save keeps the original player", player_of("Evan Hansen") == evan_before)

        to_twin = [{**m, "memberId": str(twin_member), "performer": "Test Performer 1"} if m["character"] == "Heidi Hansen" else m for m in original]
        r = await admin.put("/api/roster", json=to_twin)
        check("same-name member selected by ID", r.status_code == 200 and any(m["character"] == "Heidi Hansen" and m["memberId"] == str(twin_member) for m in r.json()))
        check("original Evan casting unchanged", player_of("Evan Hansen") == evan_before)
    finally:
        r = await admin.put("/api/roster", json=original)
        remove_same_name_member(twin_user, twin_member, "Test Performer 1")
    check("same-name test undone", r.status_code == 200 and r.json() == original and player_of("Evan Hansen") == evan_before)

    # users and permissions
    check("performer cannot list users", (await performer.get("/api/users")).status_code == 403)
    users = (await admin.get("/api/users")).json()
    by_email = {u["email"]: u for u in users}
    check("users list", len(users) == 6 and by_email["admin@stagehub.com"]["role"] == "Administrator")
    perf, boss = by_email["performer@stagehub.com"], by_email["admin@stagehub.com"]

    try:
        r = await admin.patch(f"/api/users/{perf['id']}", json={"permissions": PERFORMER_DEFAULTS + ["reports.view"]})
        check("permission override persists", r.status_code == 200 and "reports.view" in (await performer.get("/api/me")).json()["permissions"])
        r = await admin.patch(f"/api/users/{perf['id']}", json={"role": "Designer", "permissions": ["dashboard.view", "schedule.view", "roster.view", "reports.view"]})
        check("role change", r.json()["role"] == "Designer" and stored("performer@stagehub.com") == ("production_team", None))
    finally:
        r = await admin.patch(f"/api/users/{perf['id']}", json={"role": "Performer", "permissions": PERFORMER_DEFAULTS})
    check("performer restored", r.json()["role"] == "Performer" and stored("performer@stagehub.com") == ("cast", None))

    r = await admin.patch(f"/api/users/{boss['id']}", json={"role": "Stage Manager", "permissions": sorted(MANAGER_DEFAULTS)})
    check("last administrator cannot be demoted", r.status_code == 409)
    r = await admin.patch(f"/api/users/{boss['id']}", json={"permissions": [p for p in ALL_PERMISSIONS if p != "users.manage"]})
    check("last user manager cannot lose that permission", r.status_code == 409)
    # a user manager who is not an administrator must not be able to create or edit one
    mgr = by_email["manager@stagehub.com"]
    try:
        r = await admin.patch(f"/api/users/{mgr['id']}", json={"permissions": sorted(MANAGER_DEFAULTS) + ["users.manage"]})
        check("manager granted users.manage", r.status_code == 200 and "users.manage" in (await manager.get("/api/me")).json()["permissions"])
        r = await manager.patch(f"/api/users/{perf['id']}", json={"role": "Administrator"})
        check("non-administrator cannot promote to Administrator", r.status_code == 403)
        r = await manager.patch(f"/api/users/{boss['id']}", json={"permissions": ["dashboard.view", "users.manage"]})
        check("non-administrator cannot edit an administrator", r.status_code == 403)
        check("performer was not promoted", (await performer.get("/api/me")).json()["role"] == "Performer")
    finally:
        r = await admin.patch(f"/api/users/{mgr['id']}", json={"permissions": sorted(MANAGER_DEFAULTS)})
    check("manager restored", r.status_code == 200 and stored("manager@stagehub.com") == ("stage_manager", None))

    r = await admin.patch(f"/api/users/{uuid.uuid4()}", json={"role": "Performer"})
    check("unknown user is 404", r.status_code == 404)
    check("bad permission name is rejected", (await admin.patch(f"/api/users/{perf['id']}", json={"permissions": ["root"]})).status_code == 422)
    check("admin still intact", (await admin.get("/api/me")).json()["permissions"] == ALL_PERMISSIONS)
    await check_sign_up(anon, admin)


async def check_sign_up(anon, admin):
    """Sign-up is off by default; when turned on, an admin can approve the new account (no email check exists)."""
    email = f"signup-{uuid.uuid4().hex[:8]}@gmail.com"
    body = {"name": "Sign Up Test", "email": email, "password": "long-enough-password"}
    saved = os.environ.pop("ALLOW_PUBLIC_REGISTRATION", None)
    newcomer = new_client()
    try:
        check("sign-up is off by default", (await anon.post("/api/auth/register", json=body)).status_code == 403)
        os.environ["ALLOW_PUBLIC_REGISTRATION"] = "true"
        check("sign-up works when turned on", (await anon.post("/api/auth/register", json=body)).status_code == 201)
        login_form = {"username": email, "password": body["password"]}
        check("pending account cannot log in", (await newcomer.post("/api/auth/login", data=login_form)).status_code == 400)
        pending = (await admin.get("/api/users/pending")).json()
        uid = next((p["id"] for p in pending if p["email"] == email), None)
        check("new account is listed as pending", uid is not None)
        r = await admin.post(f"/api/users/{uid}/approve", json={"role": "Performer"})
        check("admin can approve the new account", r.status_code == 200)
        check("approved account can log in", (await newcomer.post("/api/auth/login", data=login_form)).status_code == 204)
        check("approved account is a Performer", (await newcomer.get("/api/me")).json().get("role") == "Performer")
    finally:
        await newcomer.aclose()
        os.environ.pop("ALLOW_PUBLIC_REGISTRATION", None)
        if saved is not None:
            os.environ["ALLOW_PUBLIC_REGISTRATION"] = saved
        with session_scope() as session:
            session.execute(delete(ProductionMember).where(ProductionMember.user_id.in_(select(User.id).where(User.email == email))))
            session.execute(delete(User).where(User.email == email))


def set_membership(email, role, permissions):
    with session_scope() as session:
        member = session.execute(
            select(ProductionMember).join(User, User.id == ProductionMember.user_id)
            .where(User.email == email)
        ).scalar_one()
        member.role = role
        member.permissions = permissions


async def main():
    clients = [new_client()]
    for email in ("admin@stagehub.com", "manager@stagehub.com", "performer@stagehub.com"):
        clients.append(await login(email))
    originals = {email: stored(email) for email in ("manager@stagehub.com", "performer@stagehub.com")}
    try:
        set_membership("manager@stagehub.com", "stage_manager", None)
        set_membership("performer@stagehub.com", "cast", None)
        await run_checks(*clients)
    finally:
        try:
            for email, (role, permissions) in originals.items():
                set_membership(email, role, permissions)
        finally:
            for client in clients:
                await client.aclose()

    if failures:
        print(f"{failures} check(s) failed")
        sys.exit(1)
    print("All checks passed")


if __name__ == "__main__":
    asyncio.run(main())
