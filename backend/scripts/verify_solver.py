
"""Verify the solver end to end using seeded data.

The test writes temporary rehearsals and rolls back all changes.
Existing rehearsals are preserved.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.models import (
    Production,
    ProductionMember,
    Rehearsal,
    RehearsalCall,
    RehearsalScene,
    User,
)
from app.db.services.solver_io import read_constraints, write_schedule
from app.db.session import engine
from app.solver.scheduler import solve_schedule
from seed import NAME, SEASON


failures = 0


def ok(label):
    print(f"OK: {label}")


def fail(label):
    global failures
    failures += 1
    print(f"FAIL: {label}")


def check(label, condition):
    if condition:
        ok(label)
    else:
        fail(label)


def count(session, model, *where):
    return session.scalar(
        select(func.count()).select_from(model).where(*where)
    )


def run_checks(session):
    production = session.scalar(
        select(Production).where(
            Production.name == NAME,
            Production.season == SEASON,
        )
    )

    if production is None:
        fail("seeded production not found, run scripts/seed.py first")
        return None

    pid = production.id
    data = read_constraints(session, pid)

    check(
        "constraints: 3 scenes, 4 actors, 6 slots",
        (
            len(data["scenes"]),
            len(data["actors"]),
            len(data["time_slots"]),
        ) == (3, 4, 6),
    )

    check(
        "every actor has a flag for every slot",
        all(
            len(slots) == 6
            for slots in data["availability"].values()
        ),
    )

    names = dict(
        session.execute(
            select(ProductionMember.id, User.full_name)
            .join(User, User.id == ProductionMember.user_id)
        ).all()
    )

    free = {
        names[data["actor_ids"][actor]]: slots
        for actor, slots in data["availability"].items()
    }

    p1 = free["Test Performer 1"]
    p2 = free["Test Performer 2"]

    check(
        "hard conflict blocks the overlapping slots",
        not p1["2026-12-21 18:00-19:00 Main Stage"]
        and not p1["2026-12-21 19:00-20:00 Main Stage"]
        and p1["2026-12-22 18:00-19:00 Main Stage"],
    )

    check(
        "a conflict ending at 19:00 does not block the 19:00 slot",
        not p2["2026-12-22 18:00-19:00 Main Stage"]
        and p2["2026-12-22 19:00-20:00 Main Stage"],
    )

    assignments = solve_schedule(data)

    check(
        "every scene is placed once",
        sorted(a.scene for a in assignments)
        == ["1.1", "1.2", "2.1"],
    )

    check(
        "no two scenes share a slot",
        len({a.slot for a in assignments}) == 3,
    )

    check(
        "nobody is placed on a conflict",
        all(
            data["availability"][actor][a.slot]
            for a in assignments
            for actor in data["scenes"][a.scene]
        ),
    )

    scene_1_2 = next(a for a in assignments if a.scene == "1.2")
    check(
        "soft conflict is avoided when an alternative slot fits",
        scene_1_2.slot != "2026-12-22 18:00-19:00 Main Stage",
    )

    # Save the IDs of rehearsals that already exist.
    existing_ids = set(
        session.scalars(
            select(Rehearsal.id).where(
                Rehearsal.production_id == pid
            )
        )
    )

    before = len(existing_ids)

    # Write new rehearsals temporarily.
    write_schedule(session, pid, assignments)
    session.flush()

    # Identify only rehearsals created by this test.
    current_ids = set(
        session.scalars(
            select(Rehearsal.id).where(
                Rehearsal.production_id == pid
            )
        )
    )

    new_ids = current_ids - existing_ids

    check(
        "three solver rehearsals written",
        len(new_ids) == 3,
    )

    check(
        "each rehearsal has one scene",
        len(new_ids) == 3
        and count(
            session,
            RehearsalScene,
            RehearsalScene.rehearsal_id.in_(new_ids),
        ) == 3
        and all(
            count(
                session,
                RehearsalScene,
                RehearsalScene.rehearsal_id == rehearsal_id,
            ) == 1
            for rehearsal_id in new_ids
        ),
    )

    check(
        "each cast member is called at the slot start",
        len(new_ids) == 3
        and count(
            session,
            RehearsalCall,
            RehearsalCall.rehearsal_id.in_(new_ids),
        ) == 6
        and count(
            session,
            RehearsalCall,
            RehearsalCall.rehearsal_id.in_(new_ids),
            RehearsalCall.call_time
            != select(Rehearsal.start_time)
            .where(
                Rehearsal.id == RehearsalCall.rehearsal_id
            )
            .scalar_subquery(),
        ) == 0,
    )

    return pid, before


def main():
    result = None

    with engine.connect() as conn:
        outer = conn.begin()

        session = Session(
            bind=conn,
            join_transaction_mode="create_savepoint",
        )

        try:
            result = run_checks(session)
        finally:
            session.close()
            outer.rollback()

    if result:
        pid, before = result

        with Session(engine) as session:
            check(
                "nothing left behind after rollback",
                count(
                    session,
                    Rehearsal,
                    Rehearsal.production_id == pid,
                ) == before,
            )

    if failures:
        print(f"{failures} check(s) failed")
        sys.exit(1)

    print("All checks passed")


if __name__ == "__main__":
    main()
