"""Load the demo production the frontend used to hard-code. Safe to run twice; pass --reset to re-seed."""
import os
import sys
import uuid
from datetime import date, time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from fastapi_users.password import PasswordHelper
from sqlalchemy import delete, select

from app.db.models import (
    Attendance,
    Casting,
    Character,
    Conflict,
    Production,
    ProductionMember,
    Rehearsal,
    RehearsalCall,
    RehearsalSlot,
    Report,
    Scene,
    SceneCharacter,
    ShowCode,
    User,
)
from app.db.session import session_scope

NAME, SEASON = "Dear Evan Hansen", "Fall 2026"
# demo123 is published in the README, so a hosted copy sets its own SEED_PASSWORD
PASSWORD = os.environ.get("SEED_PASSWORD", "demo123")

# email, full name, membership role (None = administrator, who is not a member), phone, pronouns
USERS = [
    ("admin@stagehub.com", "Demo Administrator", None, "+1-208-555-0100", "they/them"),
    ("manager@stagehub.com", "Test Stage Manager", "stage_manager", "+1-208-555-0101", "she/her"),
    ("performer@stagehub.com", "Test Performer 1", "cast", "+1-208-555-0102", "he/him"),
    ("performer2@stagehub.com", "Test Performer 2", "cast", "+1-208-555-0103", "she/her"),
    ("performer3@stagehub.com", "Test Performer 3", "cast", "+1-208-555-0104", "he/him"),
    ("performer4@stagehub.com", "Test Performer 4", "cast", "+1-208-555-0105", "she/her"),
]
# character -> who plays them
CASTING = {
    "Evan Hansen": "performer@stagehub.com",
    "Heidi Hansen": "performer2@stagehub.com",
    "Connor Murphy": "performer3@stagehub.com",
    "Zoe Murphy": "performer4@stagehub.com",
}
# label, title, characters in the scene, page_start, page_end, est_minutes
SCENES = [
    ("1.1", "Scene 1", ["Evan Hansen", "Heidi Hansen"], 1, 14, 45),
    ("1.2", "Scene 2", ["Evan Hansen", "Connor Murphy"], 15, 28, 45),
    ("2.1", "Scene 1", ["Evan Hansen", "Zoe Murphy"], 45, 60, 60),
]
# email, date, start, end, is_hard, note
CONFLICTS = [
    ("performer@stagehub.com", date(2026, 12, 21), time(18), time(20), True, "Evening class"),
    ("performer2@stagehub.com", date(2026, 12, 22), time(17), time(19), True, "Work shift"),
    ("performer3@stagehub.com", date(2026, 12, 22), time(18), time(19), False, "Study group (flexible)"),
]
# three evenings, two one-hour slots each: enough for the solver to place all three scenes
SLOTS = [
    (date(2026, 12, day), time(hour), time(hour + 1), "Main Stage")
    for day in (21, 22, 23)
    for hour in (18, 19)
]
SHOW_CODES = [
    ("DEHCAST", "cast"),
    ("DEHCREW", "crew"),
]


def main():
    reset = "--reset" in sys.argv
    with session_scope() as session:
        existing_production = session.scalar(
            select(Production).where(Production.name == NAME, Production.season == SEASON)
        )
        if existing_production is not None:
            if not reset:
                print("Already seeded")
                return
            session.execute(
                delete(Rehearsal).where(Rehearsal.production_id == existing_production.id)
            )
            member_ids = list(
                session.scalars(
                    select(ProductionMember.id).where(
                        ProductionMember.production_id == existing_production.id
                    )
                )
            )
            if member_ids:
                session.execute(delete(Report).where(Report.author_id.in_(member_ids)))
                session.execute(delete(Attendance).where(Attendance.member_id.in_(member_ids)))
                session.execute(delete(RehearsalCall).where(RehearsalCall.member_id.in_(member_ids)))
                session.execute(delete(Casting).where(Casting.member_id.in_(member_ids)))
                session.execute(delete(Conflict).where(Conflict.member_id.in_(member_ids)))
            session.execute(
                delete(ShowCode).where(
                    (ShowCode.production_id == existing_production.id)
                    | (ShowCode.code.in_([code for code, _ in SHOW_CODES]))
                )
            )
            session.delete(existing_production)
            session.flush()

        production = Production(id=uuid.uuid4(), name=NAME, season=SEASON, status="active")
        session.add(production)
        hashed = PasswordHelper().hash(PASSWORD)
        users, members = {}, {}
        for email, full_name, role, phone, pronouns in USERS:
            user = session.scalar(select(User).where(User.email == email))
            if user is None:
                user = User(
                    id=uuid.uuid4(),
                    email=email,
                    hashed_password=hashed,
                    is_active=True,
                    is_verified=True,
                    is_superuser=role is None,
                    full_name=full_name,
                    phone=phone,
                    pronouns=pronouns,
                )
                session.add(user)
            else:
                user.hashed_password = hashed
                user.is_active = True
                user.is_verified = True
                user.is_superuser = role is None
                user.full_name = full_name
                user.phone = phone
                user.pronouns = pronouns
            users[email] = user
        session.flush()

        for email, _, role, _, _ in USERS:
            if role:
                members[email] = ProductionMember(
                    id=uuid.uuid4(),
                    user_id=users[email].id,
                    production_id=production.id,
                    role=role,
                )
                session.add(members[email])
        characters = {
            name: Character(id=uuid.uuid4(), production_id=production.id, name=name)
            for name in CASTING
        }
        session.add_all(characters.values())
        scenes = {}
        for order, (label, title, _, page_start, page_end, est_minutes) in enumerate(
            SCENES, start=1
        ):
            scenes[label] = Scene(
                id=uuid.uuid4(),
                production_id=production.id,
                scene_label=label,
                title=title,
                page_start=page_start,
                page_end=page_end,
                sort_order=order,
                est_minutes=est_minutes,
            )
        session.add_all(scenes.values())
        session.flush()

        for name, email in CASTING.items():
            session.add(
                Casting(id=uuid.uuid4(), member_id=members[email].id, character_id=characters[name].id)
            )
        for label, _, names, _, _, _ in SCENES:
            for name in names:
                session.add(
                    SceneCharacter(scene_id=scenes[label].id, character_id=characters[name].id)
                )
        for email, day, start, end, is_hard, note in CONFLICTS:
            session.add(
                Conflict(
                    id=uuid.uuid4(),
                    member_id=members[email].id,
                    conflict_date=day,
                    start_time=start,
                    end_time=end,
                    is_hard=is_hard,
                    note=note,
                )
            )
        for day, start, end, room in SLOTS:
            session.add(
                RehearsalSlot(
                    id=uuid.uuid4(),
                    production_id=production.id,
                    slot_date=day,
                    start_time=start,
                    end_time=end,
                    room=room,
                )
            )
        for code, role_granted in SHOW_CODES:
            if session.scalar(select(ShowCode.id).where(ShowCode.code == code)) is None:
                session.add(
                    ShowCode(
                        id=uuid.uuid4(),
                        production_id=production.id,
                        code=code,
                        role_granted=role_granted,
                    )
                )
    print(f"Seeded {NAME}: {len(USERS)} users")


if __name__ == "__main__":
    main()
