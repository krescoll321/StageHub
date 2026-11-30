"""Hard-safe CP-SAT rehearsal scheduling with optional best-effort optimization."""

from datetime import time
from itertools import combinations

from ortools.sat.python import cp_model

from app.db.services.solver_io import Assignment, SolverInput


class ScheduleInfeasibleError(Exception):
    """No schedule could satisfy the essential constraints."""


def _minutes(value: str) -> int:
    parsed = time.fromisoformat(value)
    return 60 * parsed.hour + parsed.minute


def _overlap(first: dict, second: dict) -> bool:
    return (
        first["date"] == second["date"]
        and _minutes(first["start_time"]) < _minutes(second["end_time"])
        and _minutes(second["start_time"]) < _minutes(first["end_time"])
    )


def _room_conflict(first: dict, second: dict) -> bool:
    # An unspecified room is treated as a shared, unknown resource.
    # This prevents potentially unsafe simultaneous bookings.
    a, b = first.get("room"), second.get("room")
    return not a or not b or str(a).strip().casefold() == str(b).strip().casefold()


def solve_schedule(data: SolverInput, *, best_effort: bool = False) -> list[Assignment]:
    """Assign scenes while enforcing all essential scheduling constraints.

    best_effort=True maximizes the number of scheduled scenes, then minimizes
    soft actor conflicts. It never violates hard availability, room collisions,
    duration limits, or actor double-booking.
    """
    scenes = data["scenes"]
    slots = data["time_slots"]
    availability = data["availability"]
    if not scenes:
        raise ValueError("This production has no scenes to schedule.")
    if not slots:
        raise ScheduleInfeasibleError("This production has no rehearsal slots.")

    # Older callers without temporal metadata retain the original behavior.
    details = data.get("slot_details", {})
    durations = data.get("scene_minutes", {})
    soft = data.get("soft_availability", {})
    model = cp_model.CpModel()
    schedule = {
        (scene, slot): model.NewBoolVar(f"scene_{i}_slot_{j}")
        for i, scene in enumerate(scenes)
        for j, slot in enumerate(slots)
    }

    for scene in scenes:
        model.Add(
            sum(schedule[scene, slot] for slot in slots) <= 1
            if best_effort else
            sum(schedule[scene, slot] for slot in slots) == 1
        )

    for scene, actors in scenes.items():
        needed = durations.get(scene)
        if needed is not None and needed <= 0:
            raise ValueError(f"Scene {scene} has a nonpositive estimated duration.")
        for slot in slots:
            if any(not availability[a][slot] for a in actors):
                model.Add(schedule[scene, slot] == 0)
            if needed is not None and slot in details:
                d = details[slot]
                if _minutes(d["end_time"]) - _minutes(d["start_time"]) < needed:
                    model.Add(schedule[scene, slot] == 0)

    # One scene per physical slot even if its cast is empty.
    for slot in slots:
        model.Add(sum(schedule[scene, slot] for scene in scenes) <= 1)

    for left, right in combinations(slots, 2):
        if left not in details or right not in details or not _overlap(details[left], details[right]):
            continue
        # Distinct rooms can run concurrently, but not with a shared actor.
        if _room_conflict(details[left], details[right]):
            model.Add(
                sum(schedule[scene, slot] for scene in scenes for slot in (left, right)) <= 1
            )
        for actor in data["actors"]:
            using_left = [schedule[scene, left] for scene, cast in scenes.items() if actor in cast]
            using_right = [schedule[scene, right] for scene, cast in scenes.items() if actor in cast]
            if using_left and using_right:
                model.Add(sum(using_left) + sum(using_right) <= 1)

    # Preferences are soft; never override essential constraints.
    penalty = sum(
        schedule[scene, slot]
        for scene, cast in scenes.items()
        for slot in slots
        for actor in cast
        if not soft.get(actor, {}).get(slot, True)
    )
    if best_effort:
        # Every additional scheduled scene is more valuable than any possible
        # preference improvement across the entire schedule.
        penalty_limit = sum(len(cast) for cast in scenes.values()) + 1
        model.Maximize(
            penalty_limit * sum(schedule.values()) - penalty
        )
    elif soft:
        model.Minimize(penalty)

    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = 15.0
    status = solver.Solve(model)
    if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        raise ScheduleInfeasibleError(
            f"No valid rehearsal schedule could be found ({solver.StatusName(status)})."
        )
    return [
        Assignment(scene=scene, slot=slot)
        for scene in scenes
        for slot in slots
        if solver.Value(schedule[scene, slot]) == 1
    ]
