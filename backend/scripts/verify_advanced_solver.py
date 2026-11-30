"""Standalone advanced solver regression checks. Run from backend/: python scripts/verify_advanced_solver.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.solver.scheduler import ScheduleInfeasibleError, solve_schedule


def make_data(scenes, slots, details, durations=None, unavailable=None, soft=None):
    actors = sorted(set(a for cast in scenes.values() for a in cast))
    return {
        'scenes': scenes,
        'actors': actors,
        'time_slots': slots,
        'slot_details': details,
        'scene_minutes': durations or {},
        'availability': {a: {s: (a, s) not in (unavailable or set()) for s in slots} for a in actors},
        'soft_availability': {a: {s: (a, s) not in (soft or set()) for s in slots} for a in actors},
        'actor_ids': {}, 'scene_ids': {}, 'slot_ids': {},
    }


def slot(start, end, room, date='2026-12-01'):
    return {'date': date, 'start_time': start, 'end_time': end, 'room': room}


def check(test_name, fn):
    fn()
    print('PASS:', test_name)


def run():
    def parallel_rooms():
        data = make_data({'A': ['alex'], 'B': ['blair']}, ['one', 'two'],
                         {'one': slot('18:00', '19:00', 'Room 1'),
                          'two': slot('18:00', '19:00', 'Room 2')})
        assert len(solve_schedule(data)) == 2
    check('different rooms and cast can rehearse simultaneously', parallel_rooms)

    def shared_actor():
        data = make_data({'A': ['alex'], 'B': ['alex']}, ['one', 'two'],
                         {'one': slot('18:00', '19:00', 'Room 1'),
                          'two': slot('18:30', '19:30', 'Room 2')})
        try:
            solve_schedule(data)
            raise AssertionError('shared actor overlapping should be infeasible')
        except ScheduleInfeasibleError:
            pass
        assert len(solve_schedule(data, best_effort=True)) == 1
    check('shared actor never double booked; fallback returns one scene', shared_actor)

    def room_collision():
        data = make_data({'A': ['alex'], 'B': ['blair']}, ['one', 'two'],
                         {'one': slot('18:00', '19:00', 'Main'),
                          'two': slot('18:30', '19:30', 'main')})
        assert len(solve_schedule(data, best_effort=True)) == 1
    check('same room overlap blocked case insensitively', room_collision)

    def duration():
        data = make_data({'A': ['alex']}, ['one', 'two'],
                         {'one': slot('18:00', '18:30', 'Room 1'),
                          'two': slot('18:00', '19:00', 'Room 2')},
                         {'A': 45})
        assert solve_schedule(data)[0].slot == 'two'
    check('estimated duration must fit slot', duration)

    def hard_unavailable():
        data = make_data({'A': ['alex']}, ['one', 'two'],
                         {'one': slot('18:00', '19:00', 'Room 1'),
                          'two': slot('19:00', '20:00', 'Room 1')},
                         unavailable={('alex', 'one')})
        assert solve_schedule(data)[0].slot == 'two'
    check('hard actor availability honored', hard_unavailable)

    def soft_preference():
        data = make_data({'A': ['alex']}, ['one', 'two'],
                         {'one': slot('18:00', '19:00', 'Room 1'),
                          'two': slot('19:00', '20:00', 'Room 1')},
                         soft={('alex', 'one')})
        assert solve_schedule(data)[0].slot == 'two'
    check('soft preferences optimized', soft_preference)

    def missing_room():
        data = make_data({'A': ['alex'], 'B': ['blair']}, ['one', 'two'],
                         {'one': slot('18:00', '19:00', None),
                          'two': slot('18:00', '19:00', 'Room 2')})
        assert len(solve_schedule(data, best_effort=True)) == 1
    check('unknown rooms conservatively avoid conflicts', missing_room)

    print('All 7 advanced solver checks passed.')


if __name__ == '__main__':
    run()
