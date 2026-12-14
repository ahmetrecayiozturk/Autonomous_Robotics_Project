"""Build the editable presentation and matching speaker notes."""

import json
from pathlib import Path

from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR
from pptx.util import Inches, Pt

from team_metadata import load_team

ROOT = Path(__file__).resolve().parents[2]
SUB = ROOT / 'submission'
team = load_team()['students']
stats = json.loads((ROOT / 'artifacts/results/m08-final-acceptance.json').read_text())
runs = stats['runs']
prs = Presentation()
prs.slide_width = Inches(13.3333)
prs.slide_height = Inches(7.5)
NAVY = '132638'
MUTED = '4A6370'
TEAL = '08766E'
PALE = 'E6F3F2'
WHITE = 'FFFFFF'
GRAY = 'F6F9FA'
notes = []


def color(value):
    return RGBColor.from_string(value)


def block(slide, x, y, w, h, fill):
    shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    shape.fill.solid()
    shape.fill.fore_color.rgb = color(fill)
    shape.line.fill.background()
    return shape


def text(slide, value, x, y, w, h, size=22, ink=NAVY, bold=False):
    shape = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = shape.text_frame
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.word_wrap = True
    for i, line in enumerate(value.split('\n')):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.text = line
        p.font.name = 'DejaVu Sans'
        p.font.size = Pt(size)
        p.font.bold = bold
        p.font.color.rgb = color(ink)
        p.space_after = Pt(8)
    return shape


def pic(slide, filename, x, y, w, h):
    path = ROOT / 'artifacts' / filename
    with Image.open(path) as image:
        ratio = image.width / image.height
    rw, rh = min(w, h * ratio), min(h, w / ratio)
    slide.shapes.add_picture(str(path), Inches(x + (w-rw)/2), Inches(y + (h-rh)/2), Inches(rw), Inches(rh))


def slide(title, time, content):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    s.background.fill.solid()
    s.background.fill.fore_color.rgb = color(GRAY)
    block(s, .60, .48, .48, .052, TEAL)
    text(s, title, .61, .69, 12.05, .77, 33, NAVY, True)
    block(s, .61, 7.01, 12.09, .015, 'CBDFE1')
    text(s, 'ISTUN  /  CSE412 · BYM412  /  ROBOTICS', .64, 7.14, 10.0, .21, 9, MUTED)
    text(s, f'{len(prs.slides):02d}', 12.10, 7.12, .45, .24, 10, TEAL, True)
    s.notes_slide.notes_text_frame.text = time + '\n\n' + content
    notes.append((title, time, content))
    return s


def panel(slide, heading, body, x, y, w, h=1.10):
    block(slide, x, y, w, h, WHITE)
    block(slide, x, y, .045, h, TEAL)
    text(slide, heading, x+.17, y+.12, w-.34, .29, 15, TEAL, True)
    text(slide, body, x+.17, y+.49, w-.34, h-.55, 16, NAVY)


def split(s, labels, filename, caption):
    for i, (heading, data) in enumerate(labels):
        panel(s, heading, data, .66, 1.66 + i*1.44, 4.38, 1.33)
    block(s, 5.28, 1.66, 7.36, 4.69, NAVY)
    pic(s, filename, 5.36, 1.75, 7.20, 4.51)
    text(s, caption, 5.30, 6.46, 7.35, .33, 11, MUTED)


s = slide('Autonomous Object-Pushing Challenge', '00:00–00:55',
          'Open with the course, confirmed team names and objective. Point to the final run frame. All three colored cubes had to be fully within their correct target before 480 seconds. Explain that the robot acts autonomously after an explicit start while a separate program verifies placement.')
text(s, 'Gazebo simulation • SLAM Toolbox • Navigation2', .65, 1.57, 12, .46, 23, TEAL, True)
pic(s, 'screenshots/m08-official-gui-05-recording-end.png', .66, 2.13, 8.02, 4.55)
text(s, '3/3\ndelivered', 9.04, 2.50, 3.30, 1.18, 34, NAVY, True)
text(s, '5 successful final-version runs\n480 seconds per run\nFall 2026–2027', 9.08, 4.04, 3.53, 1.51, 19, MUTED)
text(s, 'Dr. Abdurrahman Bayrak', 9.08, 6.19, 3.55, .38, 14, TEAL, True)

s = slide('Project brief and presentation roles', '00:55–02:00',
          'Introduce Emirhan Keven for robot design, simulation environment and SLAM. Introduce Volkan Yılmaz for navigation, localization and vision. Introduce Ahmet Recai Öztürk for mission control, pushing and testing. Each team member should describe only development contributions they can verify.')
panel(s, 'Official objective', 'Push three 0.18 m cubes into matching 0.60 m targets.', .68, 1.71, 5.40, 1.36)
panel(s, 'Preparation', 'Map the arena, save the grid, and localize before timing.', .68, 3.16, 5.40, 1.36)
panel(s, 'Timed mission', 'Use autonomous Nav2 approaches and physical contact.', .68, 4.61, 5.40, 1.36)
for i, student in enumerate(team, 1):
    name = student['name']
    if student['student_id']:
        name += f"  ·  {student['student_id']}"
    panel(s, name, student['presentation_responsibility'], 6.29, 1.71 + (i-1)*1.45, 6.28, 1.36)

s = slide('Arena and passive robot', '02:00–03:10',
          'Point to the 6 by 4 metre layout. Indicate both offset passages and explain why the robot cannot push all cubes straight from start to target. Show the two driven wheels, passive caster and fixed pusher. The LiDAR at 0.25 metres clears the 0.18 metre cubes. The RGB camera fills that sensing gap.')
split(s, [('Official geometry', '6 × 4 m arena with two offset openings.'),
          ('Original Xacro', 'Differential drive, passive caster and fixed pusher.'),
          ('Sensor division', 'LiDAR maps walls. RGB identifies low cubes.')],
      'screenshots/m01-arena.png', 'Gazebo overview from the accepted arena test.')

s = slide('ROS 2 architecture and TF', '03:10–04:35',
          'Trace the three flows from left to right. Gazebo uses the bridge to supply sensor, odometry and clock data. SLAM or AMCL owns map to odom, and DiffDrive owns odom to base footprint. Robot State Publisher supplies the sensor frames. Describe the single arbiter and independent velocity guard. The evaluator subscribes to telemetry and Gazebo truth separately.')
for i, (title, value) in enumerate([
    ('Sensors', 'Gazebo and ros_gz_bridge\n/clock, /scan, /odom\nRGB Image and CameraInfo'),
    ('Localization', 'SLAM Toolbox or AMCL\nmap → odom → base_footprint\nbase_link and sensor frames'),
    ('Control', 'Nav2 or camera-guided push\nDrive owner → velocity guard\nTwist to Gazebo DiffDrive'),
]):
    panel(s, title, value, .68 + i*4.05, 2.16, 3.77, 2.45)
text(s, 'Independent evaluator observes the run, projects cube vertices and records the score.', .75, 5.50, 11.94, .72, 23, TEAL, True)

s = slide('Map from LiDAR scans', '04:35–05:45',
          'Show the two wall openings on the live RViz image. The robot visited 18 waypoints in online asynchronous SLAM. The PGM matched all 27,472 cells of the live map at 0.03 metres per cell. Explain that a pinned upstream Jazzy fix restores positive map edges. The timer starts only after mapping and localization are complete.')
split(s, [('18 waypoints', 'SLAM used real simulated LiDAR, odometry and TF.'),
          ('202 × 136 cells', 'Saved PGM and YAML at 0.03 m per cell.'),
          ('Map regression', 'All sampled walls and both openings passed.')],
      'screenshots/m03-rviz-final.png', 'Actual RViz map after the accepted SLAM survey.')

s = slide('AMCL and Nav2 approach', '05:45–07:05',
          'Explain that Map Server publishes the saved grid and AMCL aligns scans with that map. NavFn plans at map scale and Regulated Pure Pursuit tracks at 20 Hz. The footprint includes the pusher. In the competition, camera-derived keepouts protect cubes absent from the laser scan. Six regression goals passed and the robot crossed both openings in each direction.')
split(s, [('Localization', 'AMCL initializes on the saved map.'),
          ('Planning and control', 'NavFn, Regulated Pure Pursuit and footprint-aware costmaps.'),
          ('Regression', '6/6 goals. Maximum TF error 0.038 m.')],
      'screenshots/m04-rviz-traverse.png', 'Recorded Nav2 trajectory across the arena in RViz.')

s = slide('From RGB pixels to cube position', '07:05–08:20',
          'Use the blue overlay to explain HSV thresholding, red hue wrap, contour cleanup and projected cuboid fitting. CameraInfo and optical-frame TF determine metric coordinates. The final sweep reported 55 timestamped samples against the independent pose probe. Explain why the output is limited to two metres after a long-range blue error. The largest tested blue distance in this sweep was 1.58 metres.')
split(s, [('Color and shape', 'HSV masks, clean contours and projected 0.18 m cube fit.'),
          ('Pose and freshness', 'Calibrated map-frame center, timestamp and confidence.'),
          ('Measured P95', 'Red 3.13 cm, green 4.17 cm, blue 4.73 cm.')],
      'screenshots/m08-regression-verified-blue_mid_range.png', 'Genuine blue-cube debug frame from the accepted regression.')

s = slide('Controlled pushing through both openings', '08:20–10:00',
          'Walk through approach, alignment, contact, retreat and reacquisition. Green clears the central lane. Red is measured again face-on, then red and blue follow separate axis-aligned turns on the east. Short odometry increments bound movement if the silhouette disappears near contact. The arbiter only passes commands from one source. Mention the changed staging side after a failed approach.')
split(s, [('Order', 'Green opens the lane. Red and blue follow.'),
          ('Motion', 'Nav2 approach, camera alignment and physical contact.'),
          ('Feedback', 'Bounded odometry, retreat, fresh camera measurement.')],
      'screenshots/m08-official-gui-05-opening-2.png', 'Actual physical traversal of the second opening.')

s = slide('Independent scoring and safety', '10:00–11:10',
          'Explain why the scoring probe reads the full orientation and checks every vertex on a rotated cube. Show the camera marker and distinguish the operator visualization from the evaluator pose source. The dwell verifies the cube stayed inside after the robot retreats. Cover measured command bounds and the expected safe-state tests for timeout, stale vision and unavailable Nav2.')
split(s, [('Containment', 'All eight rotated vertices must lie inside the target footprint.'),
          ('Score after retreat', 'Separate evaluator checks containment and verifies dwell.'),
          ('Fault checks', 'Timeout, stale vision and Nav2 failure stopped safely.')],
      'screenshots/m08-official-gui-05-blue-estimate.png', 'Live camera-derived blue pose shown in RViz.')

s = slide('Five final-revision successes', '11:10–12:55',
          'Read the results from the final cohort and distinguish mission duration from the time of the last verified placement. Mention that the development record includes previous failures. We preserved these to show why diagonal pushes and repeated near-wall approaches were revised. All five final starts were verified independently and all scored 3/3.')
headers = ('Independent run', 'Score', 'Sim duration', 'Wall duration', 'Recoveries')
xcols = (.83, 4.53, 6.09, 8.40, 10.74)
block(s, .64, 1.78, 11.98, .51, TEAL)
for x, h in zip(xcols, headers):
    text(s, h, x, 1.89, 2.62, .30, 14, WHITE, True)
for j, (name, run) in enumerate(runs.items()):
    y = 2.31 + j*.58
    block(s, .64, y, 11.98, .56, WHITE if j%2 == 0 else PALE)
    values = (name.replace('m08-official-', ''), '3/3', f"{run['mission_duration_sim_s']:.2f} s",
              f"{run['mission_duration_wall_s']:.2f} s", str(run['recoveries']))
    for x, value in zip(xcols, values):
        text(s, value, x, y+.12, 2.87, .31, 16, NAVY)
text(s, f"Mean wall time {stats['mean_wall_s']:.2f} s   •   Peak 0.420 m/s and 1.050 rad/s", .75, 5.55, 11.86, .75, 22, TEAL, True)
text(s, 'Source: independent score JSON and raw Gazebo trajectories.', .75, 6.39, 11, .24, 11, MUTED)

s = slide('Reproduce and demonstrate', '12:55–14:20',
          'Show the exact terminal entry points. The academic archive contains all six ROS 2 packages, the PGM and YAML, and the dependency recipe. On the test host we used Jazzy, Gazebo Harmonic Sim 8.15.0, Nav2 1.3.13 and OpenCV 4.6.0. Explain that the ready evaluator verifies the official start before sending Trigger. The recording is continuous through COMPLETE.')
panel(s, 'Tested stack', 'Ubuntu 24.04 • ROS 2 Jazzy • Harmonic 8.15.0\nNav2 1.3.13 • OpenCV 4.6.0', .66, 1.68, 12.00, 1.54)
block(s, .66, 3.48, 12.00, 2.47, NAVY)
text(s, 'scripts/project build\nscripts/project start competition gui:=true rviz:=true\nscripts/project trial official-demo\nscripts/project stop',
     .92, 3.73, 11.68, 2.05, 20, WHITE)
text(s, 'The README also documents mapping, map saving and headless execution.', .73, 6.33, 11.90, .32, 15, MUTED)

s = slide('Conclusion and questions', '14:20–15:00',
          'Close with the result: five verified 3/3 runs. Name the two most important engineering choices: camera-based obstacles for the low cubes and feedback with physical retreat. Mention the fixed-arena validation boundary and near-contact occlusion. Transition to five minutes of questions.')
text(s, '3/3 delivered\nin five independent final-version trials', .73, 1.82, 11.72, 1.80, 38, TEAL, True)
text(s, 'RGB fills the LiDAR blind spot.\nNav2 reaches the approach.\nA fixed pusher performs the delivery.', .81, 4.12, 11.50, 1.74, 24, NAVY)
text(s, 'Questions and answers • 5 minutes', .81, 6.31, 11.40, .37, 16, MUTED)

prs.core_properties.title = 'Autonomous Object-Pushing Challenge'
prs.core_properties.subject = 'CSE412 / BYM412 Robotics, ISTUN'
prs.save(SUB / 'ISTUN_Presentation.pptx')
with (SUB / 'ISTUN_Speaker_Notes.md').open('w') as output:
    output.write('# Autonomous Object-Pushing Challenge\n\n15 minutes presentation followed by 5 minutes of questions. '
                 'Emirhan Keven speaks on slides 1–5, Volkan Yılmaz on slides 6–7, '
                 'and Ahmet Recai Öztürk on slides 8–12. These are presentation assignments. '
                 'Describe individual development work only after verification.\n\n')
    for i, (title, time, content) in enumerate(notes, 1):
        output.write(f'## {i:02d} {title} ({time})\n\n{content}\n\n')
    output.write('## Question practice\n\n'
                 '- **Why are cubes free in the SLAM map?** The plane is at 0.25 m, above the 0.18 m cubes. RGB supplies their dynamic positions.\n'
                 '- **How are the two command sources separated?** The arbiter selects an owner, requires a fresh heartbeat and commands, and forwards to an independent limit.\n'
                 '- **What happens when the camera loses a cube near contact?** The robot bounds the odometric step, stops, retreats and requires a fresh position.\n'
                 '- **Does scoring use the control estimate?** The independent Gazebo pose probe verifies the entire rotated cube after retreat. The control estimate comes from RGB and TF.\n'
                 '- **What caused the largest early failures?** End-of-approach turns near walls could abort, diagonal pushes could drift, and the initial route used too much of the 480 s budget.\n')
