#!/usr/bin/env python3
"""Check the scene and advancing physics clock through Gazebo Transport."""

from gazebo_probe import GazeboProbe, wait_until


probe = GazeboProbe()
scene = probe.scene()
models = {model.name for model in scene.model}
expected = {'floor', 'start_mark',
            *(f'wall_{side}' for side in ('west', 'east', 'south', 'north',
                                         'a_south', 'a_north', 'b_south', 'b_north')),
            *(f'{kind}_{color}' for kind in ('cube', 'target') for color in ('red', 'green', 'blue'))}
assert models == expected, models
print('Gazebo models:', ', '.join(sorted(models)))
for color, y in (('red', 1.2), ('green', 0), ('blue', -1.2)):
    p = probe.pose(f'cube_{color}').position
    assert abs(p.x + 1.6) < .003 and abs(p.y - y) < .003 and abs(p.z - .09) < .003
    print(f'Model cube_{color}: ({p.x:.4f}, {p.y:.4f}, {p.z:.4f}) m')
wait_until(lambda: len(probe.stats) >= 5, 'five world statistics messages')
first, last = probe.stats[0], probe.stats[-1]
assert last.iterations > first.iterations and not last.paused
assert last.step_size.nsec == 2_000_000
print(f'Physics iterations {first.iterations} -> {last.iterations}, step {last.step_size.nsec} ns, '
      f'real-time factor {last.real_time_factor:.3f}')
