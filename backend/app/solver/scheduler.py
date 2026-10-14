from ortools.sat.python import cp_model
from app.db.services.solver_io import Assignment, SolverInput

def solve_schedule(data: SolverInput) -> list[Assignment]:

    actors = data["actors"]
    scenes = data["scenes"]
    time_slots = data["time_slots"]
    availability = data["availability"]

    model = cp_model.CpModel()

    schedule = {}

    # Create decision variables
    for scene in scenes:
        for slot in time_slots:
            schedule[(scene, slot)] = model.NewBoolVar(
                f"{scene}_{slot}"
            )

    # Every scene must be scheduled exactly once
    for scene in scenes:
        model.Add(
            sum(
                schedule[(scene, slot)]
                for slot in time_slots
            ) == 1
        )

    # Only one scene per time slot
    for slot in time_slots:
        model.Add(
            sum(
                schedule[(scene, slot)]
                for scene in scenes
            ) <= 1
        )

    # Respect actor availability
    for scene, scene_actors in scenes.items():

        for slot in time_slots:

            for actor in scene_actors:

                if not availability[actor][slot]:

                    model.Add(
                        schedule[(scene, slot)] == 0
                    )

    solver = cp_model.CpSolver()

    status = solver.Solve(model)

    assignments = []

    if status in (
        cp_model.OPTIMAL,
        cp_model.FEASIBLE
    ):

        for scene in scenes:

            for slot in time_slots:

                if solver.Value(
                    schedule[(scene, slot)]
                ) == 1:

                    assignments.append(
                        Assignment(
                            scene=scene,
                            slot=slot
                        )
                    )

    return assignments
if __name__ == "__main__":
    test_data: SolverInput = {
        "actors": ["Alice", "Bob", "Charlie"],

        "scenes": {
            "Scene 1": ["Alice", "Bob"],
            "Scene 2": ["Bob", "Charlie"],
            "Scene 3": ["Alice", "Charlie"]
        },

        "time_slots": [
            "Monday 6 PM",
            "Tuesday 6 PM",
            "Wednesday 6 PM"
        ],

        "availability": {
            "Alice": {
                "Monday 6 PM": True,
                "Tuesday 6 PM": False,
                "Wednesday 6 PM": True
            },

            "Bob": {
                "Monday 6 PM": True,
                "Tuesday 6 PM": True,
                "Wednesday 6 PM": False
            },

            "Charlie": {
                "Monday 6 PM": False,
                "Tuesday 6 PM": True,
                "Wednesday 6 PM": True
            }
        },

        "actor_ids": {},
        "scene_ids": {},
        "slot_ids": {}
    }

    result = solve_schedule(test_data)

    for assignment in result:
        print(assignment.scene, "->", assignment.slot)