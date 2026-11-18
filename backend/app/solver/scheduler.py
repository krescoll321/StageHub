
from ortools.sat.python import cp_model

from app.db.services.solver_io import Assignment, SolverInput


class ScheduleInfeasibleError(Exception):
    """The solver could not assign every scene to an available slot."""


def solve_schedule(data: SolverInput) -> list[Assignment]:
    scenes = data["scenes"]
    time_slots = data["time_slots"]
    availability = data["availability"]

    if not scenes:
        raise ValueError("This production has no scenes to schedule.")
    if not time_slots:
        raise ScheduleInfeasibleError("This production has no rehearsal slots.")

    model = cp_model.CpModel()
    schedule = {
        (scene, slot): model.NewBoolVar(f"scene_{i}_slot_{j}")
        for i, scene in enumerate(scenes)
        for j, slot in enumerate(time_slots)
    }

    # Every scene is assigned to exactly one rehearsal slot.
    for scene in scenes:
        model.Add(sum(schedule[scene, slot] for slot in time_slots) == 1)

    # Basic prototype: at most one scene in each slot.
    for slot in time_slots:
        model.Add(sum(schedule[scene, slot] for scene in scenes) <= 1)

    # A scene can only run when all cast members are available.
    for scene, scene_actors in scenes.items():
        for slot in time_slots:
            if any(not availability[actor][slot] for actor in scene_actors):
                model.Add(schedule[scene, slot] == 0)

    solver = cp_model.CpSolver()
    status = solver.Solve(model)
    if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        raise ScheduleInfeasibleError(
            f"No valid rehearsal schedule could be found ({solver.StatusName(status)})."
        )

    return [
        Assignment(scene=scene, slot=slot)
        for scene in scenes
        for slot in time_slots
        if solver.Value(schedule[scene, slot]) == 1
    ]
