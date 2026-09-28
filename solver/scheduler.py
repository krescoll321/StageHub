from ortools.sat.python import cp_model


actors = [
    "Alice",
    "Bob",
    "Charlie"
]


scenes = {
    "Scene 1": ["Alice", "Bob"],
    "Scene 2": ["Bob", "Charlie"],
    "Scene 3": ["Alice", "Charlie"]
}


time_slots = [
    "Monday 6 PM",
    "Tuesday 6 PM",
    "Wednesday 6 PM"
]


availability = {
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
}


model = cp_model.CpModel()

schedule = {}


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

            if availability[actor][slot] is False:

                model.Add(
                    schedule[(scene, slot)] == 0
                )


solver = cp_model.CpSolver()

status = solver.Solve(model)


if status == cp_model.OPTIMAL or status == cp_model.FEASIBLE:

    print("\nREHEARSAL SCHEDULE")
    print("------------------")

    for slot in time_slots:

        for scene in scenes:

            if solver.Value(schedule[(scene, slot)]) == 1:

                print(
                    slot,
                    "->",
                    scene,
                    "->",
                    scenes[scene]
                )

else:

    print("No valid rehearsal schedule found.")