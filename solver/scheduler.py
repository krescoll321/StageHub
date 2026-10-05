from ortools.sat.python import cp_model


# ============================================================
# STAGE HUB REHEARSAL SCHEDULER PROTOTYPE
# Google OR-Tools CP-SAT
# ============================================================


# ------------------------------------------------------------
# CAST
#
# character -> actor
# ------------------------------------------------------------

cast = {
    "Romeo": "Alice",
    "Juliet": "Bob",
    "Mercutio": "Charlie",
    "Nurse": "Diana"
}


# ------------------------------------------------------------
# SCENES
#
# Each scene contains the characters required for rehearsal.
# ------------------------------------------------------------

scenes = {
    "Scene 1": ["Romeo", "Juliet"],
    "Scene 2": ["Romeo", "Mercutio"],
    "Scene 3": ["Juliet", "Nurse"],
    "Scene 4": ["Mercutio", "Nurse"]
}


# ------------------------------------------------------------
# SCENE PRIORITY
#
# Higher number = more important.
# The solver will try to place important scenes earlier.
# ------------------------------------------------------------

scene_priority = {
    "Scene 1": 5,
    "Scene 2": 4,
    "Scene 3": 3,
    "Scene 4": 2
}


# ------------------------------------------------------------
# REHEARSAL TIME SLOTS
# ------------------------------------------------------------

time_slots = [
    "Monday 6 PM",
    "Monday 7 PM",
    "Tuesday 6 PM",
    "Tuesday 7 PM",
    "Wednesday 6 PM",
    "Wednesday 7 PM"
]


# ------------------------------------------------------------
# DAY FOR EACH TIME SLOT
#
# Used for daily rehearsal limits.
# ------------------------------------------------------------

slot_day = {
    "Monday 6 PM": "Monday",
    "Monday 7 PM": "Monday",

    "Tuesday 6 PM": "Tuesday",
    "Tuesday 7 PM": "Tuesday",

    "Wednesday 6 PM": "Wednesday",
    "Wednesday 7 PM": "Wednesday"
}


days = [
    "Monday",
    "Tuesday",
    "Wednesday"
]


# ------------------------------------------------------------
# REHEARSAL ROOMS
# ------------------------------------------------------------

rooms = [
    "Main Stage",
    "Rehearsal Room"
]


# ------------------------------------------------------------
# ACTOR AVAILABILITY
#
# True  = actor is available
# False = actor has a conflict
# ------------------------------------------------------------

availability = {

    "Alice": {
        "Monday 6 PM": True,
        "Monday 7 PM": True,

        "Tuesday 6 PM": False,
        "Tuesday 7 PM": False,

        "Wednesday 6 PM": True,
        "Wednesday 7 PM": True
    },

    "Bob": {
        "Monday 6 PM": True,
        "Monday 7 PM": True,

        "Tuesday 6 PM": True,
        "Tuesday 7 PM": True,

        "Wednesday 6 PM": False,
        "Wednesday 7 PM": False
    },

    "Charlie": {
        "Monday 6 PM": False,
        "Monday 7 PM": False,

        "Tuesday 6 PM": True,
        "Tuesday 7 PM": True,

        "Wednesday 6 PM": True,
        "Wednesday 7 PM": True
    },

    "Diana": {
        "Monday 6 PM": True,
        "Monday 7 PM": False,

        "Tuesday 6 PM": True,
        "Tuesday 7 PM": True,

        "Wednesday 6 PM": True,
        "Wednesday 7 PM": True
    }
}


# ------------------------------------------------------------
# ROOM AVAILABILITY
#
# True  = room available
# False = room cannot be used
# ------------------------------------------------------------

room_availability = {

    "Main Stage": {
        "Monday 6 PM": True,
        "Monday 7 PM": True,

        "Tuesday 6 PM": True,
        "Tuesday 7 PM": False,

        "Wednesday 6 PM": True,
        "Wednesday 7 PM": True
    },

    "Rehearsal Room": {
        "Monday 6 PM": True,
        "Monday 7 PM": True,

        "Tuesday 6 PM": True,
        "Tuesday 7 PM": True,

        "Wednesday 6 PM": False,
        "Wednesday 7 PM": True
    }
}


# ------------------------------------------------------------
# MAXIMUM REHEARSALS PER ACTOR PER DAY
#
# For this prototype, each time slot is one rehearsal block.
# ------------------------------------------------------------

max_rehearsals_per_actor_per_day = 2


# ============================================================
# CREATE CP-SAT MODEL
# ============================================================

model = cp_model.CpModel()


# ------------------------------------------------------------
# DECISION VARIABLES
#
# schedule[(scene, slot, room)]
#
# 1 = scene happens in that slot and room
# 0 = it does not
# ------------------------------------------------------------

schedule = {}


for scene in scenes:

    for slot in time_slots:

        for room in rooms:

            schedule[(scene, slot, room)] = model.NewBoolVar(
                f"{scene}_{slot}_{room}"
            )


# ============================================================
# CONSTRAINT 1
#
# Every scene must be rehearsed exactly once.
# ============================================================

for scene in scenes:

    model.Add(

        sum(
            schedule[(scene, slot, room)]
            for slot in time_slots
            for room in rooms
        )

        == 1
    )


# ============================================================
# CONSTRAINT 2
#
# A room can only host one scene at a time.
# ============================================================

for slot in time_slots:

    for room in rooms:

        model.Add(

            sum(
                schedule[(scene, slot, room)]
                for scene in scenes
            )

            <= 1
        )


# ============================================================
# CONSTRAINT 3
#
# Respect room availability.
# ============================================================

for room in rooms:

    for slot in time_slots:

        if not room_availability[room][slot]:

            for scene in scenes:

                model.Add(
                    schedule[(scene, slot, room)] == 0
                )


# ============================================================
# HELPER FUNCTION
#
# Returns actors required for a scene.
# ============================================================

def get_scene_actors(scene):

    characters = scenes[scene]

    actors = []

    for character in characters:

        actor = cast[character]

        actors.append(actor)

    return actors


# ============================================================
# CONSTRAINT 4
#
# Respect actor availability.
# ============================================================

for scene in scenes:

    scene_actors = get_scene_actors(scene)

    for slot in time_slots:

        for room in rooms:

            for actor in scene_actors:

                if not availability[actor][slot]:

                    model.Add(
                        schedule[(scene, slot, room)] == 0
                    )


# ============================================================
# CONSTRAINT 5
#
# An actor cannot be in two scenes at the same time.
# ============================================================

all_actors = list(set(cast.values()))


for actor in all_actors:

    for slot in time_slots:

        actor_rehearsals = []

        for scene in scenes:

            scene_actors = get_scene_actors(scene)

            if actor in scene_actors:

                for room in rooms:

                    actor_rehearsals.append(
                        schedule[(scene, slot, room)]
                    )

        if actor_rehearsals:

            model.Add(
                sum(actor_rehearsals) <= 1
            )


# ============================================================
# CONSTRAINT 6
#
# Limit how many rehearsals an actor can attend in one day.
# ============================================================

for actor in all_actors:

    for day in days:

        actor_daily_rehearsals = []

        for scene in scenes:

            if actor in get_scene_actors(scene):

                for slot in time_slots:

                    if slot_day[slot] == day:

                        for room in rooms:

                            actor_daily_rehearsals.append(
                                schedule[(scene, slot, room)]
                            )

        if actor_daily_rehearsals:

            model.Add(

                sum(actor_daily_rehearsals)

                <= max_rehearsals_per_actor_per_day
            )


# ============================================================
# OBJECTIVE
#
# Try to place higher priority scenes earlier.
# ============================================================

objective_terms = []


for scene in scenes:

    priority = scene_priority[scene]

    for slot_index, slot in enumerate(time_slots):

        # Earlier slots receive a larger score.
        earlier_score = len(time_slots) - slot_index

        for room in rooms:

            objective_terms.append(

                priority
                * earlier_score
                * schedule[(scene, slot, room)]

            )


model.Maximize(
    sum(objective_terms)
)


# ============================================================
# SOLVE
# ============================================================

solver = cp_model.CpSolver()


status = solver.Solve(model)


# ============================================================
# BUILD RESULT
# ============================================================

results = []


if status in (
    cp_model.OPTIMAL,
    cp_model.FEASIBLE
):

    for slot in time_slots:

        for room in rooms:

            for scene in scenes:

                if solver.Value(
                    schedule[(scene, slot, room)]
                ) == 1:

                    characters = scenes[scene]

                    actors = get_scene_actors(scene)

                    results.append({

                        "scene": scene,

                        "priority": scene_priority[scene],

                        "time_slot": slot,

                        "room": room,

                        "characters": characters,

                        "actors": actors

                    })


# ============================================================
# DISPLAY SCHEDULE
# ============================================================

if results:

    print()
    print("STAGE HUB REHEARSAL SCHEDULE")
    print("=" * 60)

    for rehearsal in results:

        print()

        print(
            rehearsal["time_slot"],
            "|",
            rehearsal["room"]
        )

        print(
            "Scene:",
            rehearsal["scene"]
        )

        print(
            "Priority:",
            rehearsal["priority"]
        )

        print(
            "Characters:",
            ", ".join(
                rehearsal["characters"]
            )
        )

        print(
            "Actors:",
            ", ".join(
                rehearsal["actors"]
            )
        )

        print("-" * 60)


else:

    print()
    print(
        "No valid rehearsal schedule could be found."
    )


# ============================================================
# SOLVER STATISTICS
# ============================================================

print()
print("SOLVER STATISTICS")
print("=" * 60)

print(
    "Status:",
    solver.StatusName(status)
)

print(
    "Conflicts:",
    solver.NumConflicts()
)

print(
    "Branches:",
    solver.NumBranches()
)

print(
    "Solve time:",
    round(
        solver.WallTime(),
        4
    ),
    "seconds"
)
