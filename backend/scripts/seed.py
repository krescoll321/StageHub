"""Load the demo production the frontend used to hard-code. Safe to run twice."""
import sys
import uuid
from datetime import date, time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from fastapi_users.password import PasswordHelper
from sqlalchemy import select

from app.db.models import (
    Casting,
    Character,
    Conflict,
    Production,
    ProductionMember,
    RehearsalSlot,
    Scene,
    SceneCharacter,
    User,
)
from app.db.session import session_scope

NAME, SEASON = "Dear Evan Hansen", "Fall 2026"
PASSWORD = "demo123"

# email, full name, membership role (None = administrator, who is not a member)
USERS = [
    ("admin@stagehub.com", "Demo Administrator", None),
    ("manager@stagehub.com", "Test Stage Manager", "stage_manager"),
    ("performer@stagehub.com", "Test Performer 1", "cast"),
    ("performer2@stagehub.com", "Test Performer 2", "cast"),
    ("performer3@stagehub.com", "Test Performer 3", "cast"),
    ("performer4@stagehub.com", "Test Performer 4", "cast"),
]
# character -> who plays them
CASTING = {
    "Evan Hansen": "performer@stagehub.com",
    "Heidi Hansen": "performer2@stagehub.com",
    "Connor Murphy": "performer3@stagehub.com",
    "Zoe Murphy": "performer4@stagehub.com",
}
# label, title, characters in the scene
SCENES = [
    ("1.1", "Scene 1", ["Evan Hansen", "Heidi Hansen"]),
    ("1.2", "Scene 2", ["Evan Hansen", "Connor Murphy"]),
    ("2.1", "Scene 1", ["Evan Hansen", "Zoe Murphy"]),
]
CONFLICTS = [
    ("performer@stagehub.com", date(2026, 10, 5), time(18), time(20)),
    ("performer2@stagehub.com", date(2026, 10, 6), time(17), time(19)),
]
# three evenings, two one-hour slots each: enough for the solver to place all three scenes
SLOTS = [
    (date(2026, 10, day), time(hour), time(hour + 1)) for day in (5, 6, 7) for hour in (18, 19)
]


def main():
    with session_scope() as session:
        if session.scalar(
            select(Production.id).where(Production.name == NAME, Production.season == SEASON)
        ):
            print("Already seeded")
            return

        production = Production(id=uuid.uuid4(), name=NAME, season=SEASON, status="active")
        session.add(production)
        hashed = PasswordHelper().hash(PASSWORD)
        users, members = {}, {}
        for email, full_name, role in USERS:
            users[email] = User(
                id=uuid.uuid4(),
                email=email,
                hashed_password=hashed,
                is_active=True,
                is_verified=True,
                is_superuser=role is None,
                full_name=full_name,
            )
            session.add(users[email])
        session.flush()

        for email, _, role in USERS:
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
        for order, (label, title, _) in enumerate(SCENES, start=1):
            scenes[label] = Scene(
                id=uuid.uuid4(),
                production_id=production.id,
                scene_label=label,
                title=title,
                sort_order=order,
            )
        session.add_all(scenes.values())
        session.flush()

        for name, email in CASTING.items():
            session.add(
                Casting(id=uuid.uuid4(), member_id=members[email].id, character_id=characters[name].id)
            )
        for label, _, names in SCENES:
            for name in names:
                session.add(
                    SceneCharacter(scene_id=scenes[label].id, character_id=characters[name].id)
                )
        for email, day, start, end in CONFLICTS:
            session.add(
                Conflict(
                    id=uuid.uuid4(),
                    member_id=members[email].id,
                    conflict_date=day,
                    start_time=start,
                    end_time=end,
                )
            )
        for day, start, end in SLOTS:
            session.add(
                RehearsalSlot(
                    id=uuid.uuid4(),
                    production_id=production.id,
                    slot_date=day,
                    start_time=start,
                    end_time=end,
                )
            )
    print(f"Seeded {NAME}: {len(USERS)} users, password '{PASSWORD}'")


if __name__ == "__main__":
    main()
