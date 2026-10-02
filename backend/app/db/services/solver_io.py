import uuid
from dataclasses import dataclass
from typing import TypedDict

from sqlalchemy.orm import Session


class SolverInput(TypedDict):
    actors: list[str]
    scenes: dict[str, list[str]]  # scene label -> actors in that scene
    time_slots: list[str]
    availability: dict[str, dict[str, bool]]  # actor -> slot -> free
    # lookups to map the solver's answer back to rows
    actor_ids: dict[str, uuid.UUID]
    scene_ids: dict[str, uuid.UUID]
    slot_ids: dict[str, uuid.UUID]


@dataclass
class Assignment:
    scene: str
    slot: str


def read_constraints(session: Session, production_id: uuid.UUID) -> SolverInput:
    """Everything the solver needs for one production, in the shapes the prototype uses."""
    raise NotImplementedError("queries land with the seed PR")


def write_schedule(
    session: Session, production_id: uuid.UUID, assignments: list[Assignment]
) -> None:
    """Store the answer as rehearsals, rehearsal_scenes and rehearsal_calls (origin='solver')."""
    raise NotImplementedError("queries land with the seed PR")
