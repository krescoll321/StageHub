import uuid
from collections import defaultdict
from dataclasses import dataclass
from typing import TypedDict

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import (
    Casting,
    Conflict,
    Rehearsal,
    RehearsalCall,
    RehearsalScene,
    RehearsalSlot,
    Scene,
    SceneCharacter,
)


class SolverInput(TypedDict):
    actors: list[str]
    scenes: dict[str, list[str]]  # scene label -> actors in that scene
    time_slots: list[str]
    availability: dict[str, dict[str, bool]]  # actor -> slot -> free
    scene_minutes: dict[str, int | None]  # unknown duration is unrestricted
    slot_details: dict[str, dict[str, str | None]]  # date, times and room
    soft_availability: dict[str, dict[str, bool]]  # preferences, not hard blocks
    # lookups to map the solver's answer back to rows
    actor_ids: dict[str, uuid.UUID]
    scene_ids: dict[str, uuid.UUID]
    slot_ids: dict[str, uuid.UUID]


@dataclass
class Assignment:
    scene: str
    slot: str


def slot_label(slot: RehearsalSlot) -> str:
    label = f"{slot.slot_date} {slot.start_time:%H:%M}-{slot.end_time:%H:%M}"
    return f"{label} {slot.room}" if slot.room else label


def _slots(session: Session, production_id: uuid.UUID) -> dict[str, RehearsalSlot]:
    rows = session.scalars(
        select(RehearsalSlot)
        .where(RehearsalSlot.production_id == production_id)
        .order_by(RehearsalSlot.slot_date, RehearsalSlot.start_time, RehearsalSlot.room)
    )
    return {slot_label(s): s for s in rows}


def _scene_cast(
    session: Session, production_id: uuid.UUID
) -> tuple[dict[str, Scene], dict[str, list[uuid.UUID]]]:
    """Scenes by label, and the members cast in each."""
    scenes = {
        s.scene_label: s
        for s in session.scalars(
            select(Scene).where(Scene.production_id == production_id).order_by(Scene.sort_order)
        )
    }
    cast = defaultdict(list)
    rows = session.execute(
        select(Scene.scene_label, Casting.member_id)
        .select_from(Scene)
        .join(SceneCharacter, SceneCharacter.scene_id == Scene.id)
        .join(Casting, Casting.character_id == SceneCharacter.character_id)
        .where(Scene.production_id == production_id)
        .distinct()
    )
    for label, member_id in rows:
        cast[label].append(member_id)
    return scenes, cast


def read_constraints(session: Session, production_id: uuid.UUID) -> SolverInput:
    """Everything the solver needs for one production, in the shapes the prototype uses."""
    slots = _slots(session, production_id)
    scenes, cast = _scene_cast(session, production_id)
    actors = sorted({m for members in cast.values() for m in members}, key=str)

    hard = defaultdict(list)
    soft = defaultdict(list)
    if actors:
        for conflict in session.scalars(
            select(Conflict).where(Conflict.member_id.in_(actors))
        ):
            (hard if conflict.is_hard else soft)[conflict.member_id].append(conflict)

    def is_free(conflicts, slot):
        return not any(
            c.conflict_date == slot.slot_date
            and c.start_time < slot.end_time
            and slot.start_time < c.end_time
            for c in conflicts
        )

    return {
        "actors": [str(a) for a in actors],
        "scenes": {label: [str(m) for m in cast[label]] for label in scenes},
        "time_slots": list(slots),
        "availability": {
            str(a): {label: is_free(hard[a], slot) for label, slot in slots.items()}
            for a in actors
        },
        "soft_availability": {
            str(a): {label: is_free(soft[a], slot) for label, slot in slots.items()}
            for a in actors
        },
        "scene_minutes": {label: scene.est_minutes for label, scene in scenes.items()},
        "slot_details": {
            label: {
                "date": slot.slot_date.isoformat(),
                "start_time": slot.start_time.isoformat(),
                "end_time": slot.end_time.isoformat(),
                "room": slot.room,
            }
            for label, slot in slots.items()
        },
        "actor_ids": {str(a): a for a in actors},
        "scene_ids": {label: s.id for label, s in scenes.items()},
        "slot_ids": {label: s.id for label, s in slots.items()},
    }


def write_schedule(
    session: Session, production_id: uuid.UUID, assignments: list[Assignment]
) -> None:
    """Store the answer as rehearsals, rehearsal_scenes and rehearsal_calls (origin='solver').

    Appends and never deletes: removing a rehearsal would cascade to its attendance rows,
    so running the solver twice leaves two sets. The caller owns the commit.
    """
    slots = _slots(session, production_id)
    scenes, cast = _scene_cast(session, production_id)
    for a in assignments:
        slot, scene = slots[a.slot], scenes[a.scene]
        rehearsal = Rehearsal(
            id=uuid.uuid4(),
            production_id=production_id,
            event_date=slot.slot_date,
            start_time=slot.start_time,
            end_time=slot.end_time,
            room=slot.room,
            origin="solver",
        )
        session.add(rehearsal)
        session.add(RehearsalScene(rehearsal_id=rehearsal.id, scene_id=scene.id))
        for member_id in cast[a.scene]:
            session.add(
                RehearsalCall(
                    id=uuid.uuid4(),
                    rehearsal_id=rehearsal.id,
                    member_id=member_id,
                    call_time=slot.start_time,
                )
            )
