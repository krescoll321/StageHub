"""Check that the database refuses what it should. Everything is rolled back."""
import sys
import uuid
from datetime import date, time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import delete, func, select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db.models import (
    Attendance,
    Conflict,
    Production,
    ProductionMember,
    Rehearsal,
    RehearsalCall,
    ShowCode,
    User,
)
from app.db.session import db_urls, engine

failures = 0


def ok(label):
    print(f"OK: {label}")


def fail(label):
    global failures
    failures += 1
    print(f"FAIL: {label}")


def rejected(session, label, action):
    try:
        with session.begin_nested():
            action()
            session.flush()
    except IntegrityError:
        ok(label)
    else:
        fail(f"{label} (was accepted)")


def make_user(session):
    user = User(email=f"{uuid.uuid4().hex}@example.com", hashed_password="x")
    session.add(user)
    session.flush()
    return user


def make_member(session, production, role="cast"):
    member = ProductionMember(
        user_id=make_user(session).id, production_id=production.id, role=role
    )
    session.add(member)
    session.flush()
    return member


def run_checks(session):
    production = Production(name=f"verify-{uuid.uuid4().hex[:8]}", season="test")
    session.add(production)
    session.flush()
    session.refresh(production)
    if (production.status, production.timezone) == ("planning", "America/Boise"):
        ok("production defaults")
    else:
        fail("production defaults")

    member = make_member(session, production)
    found = session.get(ProductionMember, member.id)
    if found is not None and found.role == "cast":
        ok("membership round trip")
    else:
        fail("membership round trip")

    rejected(
        session,
        "same user cannot join a production twice",
        lambda: session.add(
            ProductionMember(
                user_id=member.user_id, production_id=production.id, role="crew"
            )
        ),
    )
    rejected(
        session,
        "role outside the allowed list",
        lambda: session.add(
            ProductionMember(
                user_id=make_user(session).id,
                production_id=production.id,
                role="director",
            )
        ),
    )

    session.add(ShowCode(production_id=production.id, code="ABC123", role_granted="cast"))
    session.flush()
    rejected(
        session,
        "show code must be unique",
        lambda: session.add(
            ShowCode(production_id=production.id, code="ABC123", role_granted="crew")
        ),
    )

    rejected(
        session,
        "conflict cannot end before it starts",
        lambda: session.add(
            Conflict(
                member_id=member.id,
                conflict_date=date(2026, 5, 4),
                start_time=time(19, 0),
                end_time=time(18, 0),
            )
        ),
    )

    rehearsal = Rehearsal(
        production_id=production.id,
        event_date=date(2026, 5, 4),
        start_time=time(18, 0),
        end_time=time(21, 0),
    )
    session.add(rehearsal)
    session.flush()
    rejected(
        session,
        "rehearsal cannot end before it starts",
        lambda: session.add(
            Rehearsal(
                production_id=production.id,
                event_date=date(2026, 5, 4),
                start_time=time(21, 0),
                end_time=time(18, 0),
            )
        ),
    )
    rejected(
        session,
        "rehearsal origin outside the allowed list",
        lambda: session.add(
            Rehearsal(
                production_id=production.id,
                event_date=date(2026, 5, 4),
                start_time=time(18, 0),
                end_time=time(21, 0),
                origin="robot",
            )
        ),
    )
    rejected(
        session,
        "release time cannot be before call time",
        lambda: session.add(
            RehearsalCall(
                rehearsal_id=rehearsal.id,
                member_id=member.id,
                call_time=time(19, 0),
                release_time=time(18, 0),
            )
        ),
    )

    session.add(
        Attendance(rehearsal_id=rehearsal.id, member_id=member.id, status="present")
    )
    session.flush()
    rejected(
        session,
        "one attendance row per person per rehearsal",
        lambda: session.add(
            Attendance(rehearsal_id=rehearsal.id, member_id=member.id)
        ),
    )
    rejected(
        session,
        "attendance status outside the allowed list",
        lambda: session.add(
            Attendance(
                rehearsal_id=rehearsal.id,
                member_id=make_member(session, production).id,
                status="presnt",
            )
        ),
    )
    rejected(
        session,
        "member with attendance cannot be deleted",
        lambda: session.execute(
            delete(ProductionMember).where(ProductionMember.id == member.id)
        ),
    )

    session.execute(delete(Rehearsal).where(Rehearsal.id == rehearsal.id))
    left = session.scalar(
        select(func.count())
        .select_from(Attendance)
        .where(Attendance.rehearsal_id == rehearsal.id)
    )
    if left == 0:
        ok("deleting a rehearsal deletes its attendance")
    else:
        fail("deleting a rehearsal deletes its attendance")


def leftover_rows():
    with engine.connect() as conn:
        return conn.execute(
            text("select count(*) from productions where name like 'verify-%'")
        ).scalar_one()


def check_url_formats():
    # hosts hand out postgres:// or postgresql:// with libpq options; both drivers must get usable URLs
    sync, async_ = db_urls("postgres://u:p@db.example.com:5432/app?sslmode=require&channel_binding=require")
    if (sync.drivername, async_.drivername) == ("postgresql+psycopg", "postgresql+asyncpg"):
        ok("host URL gets the psycopg and asyncpg drivers")
    else:
        fail(f"host URL drivers: {sync.drivername}, {async_.drivername}")
    if sync.query.get("sslmode") == "require" and dict(async_.query) == {"ssl": "require"}:
        ok("sslmode becomes ssl for asyncpg only")
    else:
        fail(f"ssl options: sync {dict(sync.query)}, async {dict(async_.query)}")


def main():
    check_url_formats()
    with engine.connect() as conn:
        outer = conn.begin()
        session = Session(bind=conn, join_transaction_mode="create_savepoint")
        try:
            run_checks(session)
        finally:
            session.close()
            outer.rollback()

    if leftover_rows() == 0:
        ok("nothing left behind after rollback")
    else:
        fail("rows left behind after rollback")

    if failures:
        print(f"{failures} check(s) failed")
        sys.exit(1)
    print("All checks passed")


if __name__ == "__main__":
    main()
