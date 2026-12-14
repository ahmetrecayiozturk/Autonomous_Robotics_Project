"""Tile the presentation windows on one X11 monitor."""

import argparse
from pathlib import Path
import re
import subprocess
import time

import gi

gi.require_version('Gdk', '3.0')
gi.require_version('GdkX11', '3.0')
from gi.repository import Gdk, GdkX11


WINDOWS = {
    'Gazebo Sim': 'gazebo',
    'ISTUN Demo - RViz': 'rviz',
    'ISTUN Demo - RGB detections': 'camera',
    'ISTUN Demo - Mission status': 'status',
}


def window_ids():
    tree = subprocess.check_output(['xwininfo', '-root', '-tree'], text=True)
    titles = re.findall(r'^\s*(0x[0-9a-f]+) "([^"]+)"([^\n]*)', tree, re.MULTILINE)
    return [(int(xid, 16), WINDOWS[title.rstrip('*')]) for xid, title, metadata in titles
            if title.rstrip('*') in WINDOWS and '"mutter-x11-frames"' not in metadata]


def live_windows(display, previous):
    matches = {}
    for xid, role in window_ids():
        if xid in previous:
            continue
        window = GdkX11.X11Window.foreign_new_for_display(display, xid)
        if window is not None:
            if role in matches:
                raise SystemExit(f'Multiple {role} windows appeared. Tile the demo windows manually.')
            matches[role] = window
    return matches


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot', type=Path)
    parser.add_argument('--snapshot', dest='record', action='store_true')
    parser.add_argument('--monitor', help='X11 output name from xrandr --listactivemonitors')
    parser.add_argument('--camera', action='store_true', help='Wait for the RGB view as well')
    args = parser.parse_args()
    if args.record:
        args.snapshot.write_text(''.join(f'{xid}\n' for xid, _ in window_ids()))
        return

    display = Gdk.Display.get_default()
    if not isinstance(display, GdkX11.X11Display):
        raise SystemExit('Automatic tiling requires X11. Use the desktop window controls to arrange the views.')
    monitor = display.get_primary_monitor() or display.get_monitor(0)
    if args.monitor:
        monitors = [display.get_monitor(index) for index in range(display.get_n_monitors())]
        monitor = next((item for item in monitors if item.get_model() == args.monitor), None)
        if monitor is None:
            available = ', '.join(item.get_model() for item in monitors)
            raise SystemExit(f'Unknown monitor {args.monitor!r}. Available: {available}')
    previous = {int(line) for line in args.snapshot.read_text().splitlines()}
    required = {'gazebo', 'rviz', 'camera'} if args.camera else {'gazebo', 'rviz'}
    deadline = time.monotonic() + 20.
    while time.monotonic() < deadline:
        matches = live_windows(display, previous)
        if required <= matches.keys():
            break
        time.sleep(.2)
    else:
        raise SystemExit('A required window did not appear. Check the demo logs or tile the windows manually.')

    bounds = monitor.get_workarea()
    gap = 14
    left = int(bounds.width * .54)
    right = bounds.width - left
    terminal_height = 165 if 'status' in matches else 0
    rviz_height = int(bounds.height * .59) if 'camera' in matches else bounds.height
    rectangles = {
        'gazebo': (0, 0, left, bounds.height - terminal_height),
        'status': (0, bounds.height - terminal_height, left, terminal_height),
        'rviz': (left, 0, right, rviz_height),
        'camera': (left, rviz_height, right, bounds.height - rviz_height),
    }
    for role, window in matches.items():
        x, y, width, height = rectangles[role]
        window.move_resize(bounds.x + x + gap // 2, bounds.y + y + gap // 2,
                           width - gap, height - gap - 28)
    display.sync()
    print('Arranged ' + ', '.join(matches))
    if 'status' not in matches:
        print('For a mission recording, open scripts/demo status and re-run layout, or place its terminal manually.')


if __name__ == '__main__':
    main()
