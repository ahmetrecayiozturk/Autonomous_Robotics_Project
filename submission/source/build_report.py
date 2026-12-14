"""Build the technical report from the archived Gazebo evidence and confirmed roster."""

import json
from html import escape
from pathlib import Path

from PIL import Image as RasterImage
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Image, PageBreak, Paragraph, Preformatted, SimpleDocTemplate, Spacer, Table, TableStyle

from team_metadata import load_team

ROOT = Path(__file__).resolve().parents[2]
SUB = ROOT / 'submission'
ART = ROOT / 'artifacts'
RESULTS = ART / 'results'
FONT = Path('/usr/share/fonts/truetype/dejavu')
for name, filename in [('DV', 'DejaVuSans.ttf'), ('DVB', 'DejaVuSans-Bold.ttf'), ('DVM', 'DejaVuSansMono.ttf')]:
    pdfmetrics.registerFont(TTFont(name, str(FONT / filename)))
pdfmetrics.registerFontFamily('DV', normal='DV', bold='DVB')
INK = colors.HexColor('#132638')
TEAL = colors.HexColor('#00746e')
MUTED = colors.HexColor('#466072')
styles = {
    'body': ParagraphStyle('body', fontName='DV', fontSize=9.1, leading=14.0, spaceAfter=8, textColor=INK, alignment=TA_LEFT),
    'title': ParagraphStyle('title', fontName='DVB', fontSize=32, leading=39, spaceAfter=13, textColor=INK),
    'section': ParagraphStyle('section', fontName='DVB', fontSize=22, leading=29, spaceAfter=12, textColor=INK),
    'sub': ParagraphStyle('sub', fontName='DVB', fontSize=11, leading=15, spaceBefore=7, spaceAfter=5, textColor=TEAL),
    'caption': ParagraphStyle('caption', fontName='DV', fontSize=8, leading=11.5, spaceAfter=10, textColor=MUTED),
    'cell': ParagraphStyle('cell', fontName='DV', fontSize=8, leading=11, textColor=INK),
    'header': ParagraphStyle('header', fontName='DVB', fontSize=8, leading=11, textColor=colors.white),
    'code': ParagraphStyle('code', fontName='DVM', fontSize=7.6, leading=11.5, backColor=colors.HexColor('#eef4f5'),
                           borderPadding=7, spaceBefore=4, spaceAfter=12, textColor=INK),
}
metadata = load_team()
team = metadata["students"]
repository = escape(metadata["repository_url"], quote=True)
proof = json.loads((RESULTS / 'm08-final-acceptance.json').read_text())
history = json.loads((RESULTS / 'm08-benchmark-summary.json').read_text())
vision = json.loads((RESULTS / 'm08-regression-verified-perception.json').read_text())
body = []


def p(text, style='body'):
    body.append(Paragraph(text, styles[style]))


def section(title):
    body.append(PageBreak())
    p(title, 'section')


def figure(relative, caption, max_height=250):
    path = ART / relative
    with RasterImage.open(path) as bitmap:
        width, height = bitmap.size
    factor = min(485 / width, max_height / height)
    picture = Image(str(path), width=width * factor, height=height * factor)
    picture.hAlign = 'CENTER'
    body.append(picture)
    p(caption, 'caption')


def table(headers, rows, widths, caption):
    grid = [[Paragraph(escape(str(value)), styles['header']) for value in headers]]
    grid += [[Paragraph(escape(str(value)), styles['cell']) for value in row] for row in rows]
    item = Table(grid, colWidths=widths, repeatRows=1, hAlign='LEFT')
    item.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), TEAL),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.HexColor('#edf4f5'), colors.white]),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'), ('TOPPADDING', (0, 0), (-1, -1), 5),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
    ]))
    body.append(item)
    body.append(Spacer(1, 4))
    p(caption, 'caption')


def code(text):
    body.append(Preformatted(text, styles['code']))


def footer(canvas, doc):
    canvas.setFillColor(MUTED)
    canvas.setFont('DV', 8)
    canvas.drawString(52, 33, 'ISTUN  /  CSE412 · BYM412  /  Robotics')
    canvas.drawRightString(A4[0] - 52, 33, f'{doc.page:02d}')
    canvas.setStrokeColor(colors.HexColor('#d1e1e5'))
    canvas.line(52, 47, A4[0] - 52, 47)


p('ISTANBUL HEALTH AND TECHNOLOGY UNIVERSITY', 'sub')
p('Autonomous<br/>Object-Pushing<br/>Challenge', 'title')
p('Technical report • CSE412 / BYM412 Robotics • Fall 2026–2027')
p('Instructor  Dr. Abdurrahman Bayrak')
figure('screenshots/m08-official-gui-05-recording-end.png',
       '<b>Figure 1.</b> Final frame of the accepted GUI run. Gazebo shows all three placements, RViz shows the camera-derived blue estimate, and the project terminal records COMPLETE.', 254)
p('Abstract', 'sub')
p('A differential-drive robot created a LiDAR occupancy grid in Gazebo, localized with AMCL and pushed three 0.18 m cubes into their matching zones using a passive pusher. RGB geometry supplied cube centers and Nav2 reached pre-push positions. An independent evaluator verified each rotated cube after retreat. All five runs on the final controller and perception revision delivered 3/3 within 480 s on both clocks. Mean mission time was 441.80 simulation seconds and 442.79 wall seconds.')

section('1  Problem and requirements')
p('The assignment supplies a fixed 6.0 × 4.0 m arena and three destination zones. The objective is to move each cube fully inside its matching zone within 480 seconds. Mapping and AMCL localization take place before the timer. The mission starts after the robot returns to the defined starting state and the competition node enters READY. The controller itself handles navigation and pushing after the trigger [1].')
table(['Item', 'Specification and implementation'], [
    ('Start', '(-2.4, -1.4) m, yaw 0 rad, facing +X. The origin is the arena center.'),
    ('Cubes', 'Red, green and blue at x = -1.6 m and y = +1.2, 0, -1.2 m. Side length 0.18 m.'),
    ('Targets', 'All at x = 2.35 m and corresponding cube-row y. Each marking is 0.60 × 0.60 m.'),
    ('Walls', 'Thickness 0.10 m and height 0.50 m. Inner opening 1 at x = -0.35 m spans y = -0.55 to 0.55 m. Opening 2 at x = 0.90 m spans y = -1.00 to 0.20 m.'),
    ('Hard limits', '0.8 m/s linear and 1.5 rad/s angular. Timed run allows 480 s.'),
], [95, 389], '<b>Table 1.</b> Official geometry, positions and limits. Figure 2 shows the as-launched arrangement.')
figure('screenshots/m01-arena.png', '<b>Figure 2.</b> Actual Gazebo arena with the two offset openings, original cube locations and matching destinations.', 235)
p('Team and presentation responsibilities', 'sub')
table(['Name and student number', 'Presentation responsibility', 'Individual development contribution'], [
    (f"{row['name']} / {row['student_id'] or 'Academic copy only'}",
     row['presentation_responsibility'], row['contribution'] or 'Pending team verification')
    for row in team
], [158, 177, 149], '<b>Table 2.</b> The roster and speaking assignments are confirmed. The team still needs to verify who individually implemented or tested each component.')

section('2  ROS 2 system and TF')
p('Gazebo integrates the wheel and cube physics and renders the camera and LiDAR. The bridge exposes ROS sensor and time messages. Robot State Publisher publishes the robot link transforms from Xacro and joint states. The differential-drive system supplies odometry. SLAM Toolbox during mapping or AMCL during navigation supplies the global correction [2–4].')
code('Mapping             SLAM Toolbox                 -> map -> odom\n'
     'Timed mission       AMCL                         -> map -> odom\n'
     'Navigation TF       odom -> base_footprint -> base_link\n'
     'Sensor TF           base_link -> lidar_link\n'
     '                    base_link -> camera_link -> camera_optical_frame\n'
     'Control             Nav2 or direct push -> arbiter -> guard -> Gazebo')
table(['Interface', 'Type / publisher and use'], [
    ('/clock, /odom', 'Clock and Odometry from Gazebo via ros_gz_bridge. Nodes share simulation time.'),
    ('/scan', 'LaserScan from the 2D LiDAR. SLAM, AMCL and costmaps consume it.'),
    ('/camera/image_raw, /camera/camera_info', 'Image and CameraInfo from the RGB camera. The vision node fits the cube.'),
    ('/tf, /tf_static, /joint_states', 'TFMessage and JointState. Dynamic map and odometry transforms have separate owners.'),
    ('/pushing/cube_observation', 'CubeObservation with frame, acquisition timestamp, confidence, position and yaw.'),
    ('/pushing/camera/debug, /pushing/cube_markers', 'Image and MarkerArray from camera inference for diagnosis and visualization.'),
    ('/navigate_to_pose, /pushing/start', 'NavigateToPose action to the BT Navigator and Trigger service for the autonomous run.'),
    ('/pushing/nav_cmd, /pushing/push_cmd', 'Separate Twist inputs to the competition arbiter.'),
    ('/cmd_vel, /pushing/drive/cmd_vel', 'Arbitrated Twist and independently bounded Twist passed to the bridge.'),
    ('/pushing/mission_events', 'Mission state and timing records. The evaluator observes the stream.'),
], [178, 306], '<b>Table 3.</b> Interfaces from sensor acquisition to command output and test telemetry.')
p('The official starting pose initializes the map origin. Arena coordinates map approximately to (x + 2.4, y + 1.4). Only the independent test probe queries Gazebo model poses. The operational mission uses camera observations, TF, odometry, LiDAR and the saved map.')

section('3  Gazebo, robot and physics')
p('The world SDF defines ground, lighting, boundary and inner walls, dynamic collision boxes and non-obstructing floor marks. Each 0.18 m cube includes mass, inertia and surface friction. The robot is original Xacro with a 0.40 × 0.30 × 0.20 m chassis, powered 0.10 m diameter wheels at 0.30 m center spacing, and a passive rear caster. A fixed 0.24 m wide contact bar reaches x = 0.270 m ahead of the base footprint.')
p('The LiDAR plane is 0.25 m above ground, remaining above all cubes in their settled state. The RGB camera faces forward, pitches down 0.14 rad and supplies 640 × 480 images with a 1.32 rad horizontal field of view. CameraInfo and optical-frame TF calibrate the image geometry. The 2 ms physics step was exercised at approximately real-time factor 1.0.')
figure('screenshots/m02-physical-contact.png', '<b>Figure 3.</b> Genuine robot integration capture during physical contact. Independent Gazebo measurements found 0.309 m of blue-cube displacement.', 290)
table(['Runtime check', 'Measured value'], [
    ('Forward and turn', '0.220 m forward. 0.867 rad turn.'),
    ('Sensor rates', '50.00 Hz odometry, 12.20 Hz LiDAR and 15.15 Hz RGB and CameraInfo.'),
    ('Velocity guard', '0.800 m/s and 1.500 rad/s clipping. Stale commands return to zero.'),
], [145, 339], '<b>Table 4.</b> M02 measurements reproduced in the M08 robot regression.')

section('4  SLAM Toolbox mapping')
p('The robot followed 18 exploration waypoints with timestamped /scan, odometry and TF. SLAM Toolbox ran in online asynchronous mapping mode. Nav2 Map Saver exported the image and metadata from the live grid. Mapping used the upstream Jazzy raster fix at revision f84dad92a6579aeff4fe0c2590bbc74d3348e5af, which resolves missing cells at the positive map edges [4].')
code('scan_topic: /scan                   mode: mapping\n'
     'map_frame: map                      odom_frame: odom\n'
     'base_frame: base_footprint           resolution: 0.03')
figure('screenshots/m03-rviz-final.png', '<b>Figure 4.</b> Actual RViz final SLAM map generated from simulated laser scans. The two passages appear as free openings.', 272)
p('The saved competition map is 202 × 136 cells at 0.03 m/cell. The regression export matched all 27,472 live grid cells. All sampled wall landmarks and both opening center lines passed the geometry checks. The 8,004 sampled interior points and all initial cube footprints were free. Regression SLAM position error was 0.003 m and measured cube displacement was zero. The verified submission includes the original PGM and YAML.')

section('5  AMCL and Navigation2')
p('Map Server loads the saved LiDAR grid. AMCL initializes at (0, 0, 0) in map coordinates, uses a differential motion model and a likelihood-field laser model, and maintains 300–1,200 particles. The lifecycle manager activates the map, localizer, planner, controller, behavior server and BT Navigator in order. NavFn plans on the static layer and Regulated Pure Pursuit tracks the path at 20 Hz [3].')
p('Both costmaps use 0.03 m cells and a polygon footprint that includes the pusher. They apply 0.012 m padding and 0.36 m inflation. The local costmap uses live obstacle returns. During competition the camera-derived cube estimates also populate global and local keepout masks. A position-only approach goal allows Nav2 to finish the requested position before a separate clearance-checked turn.')
figure('screenshots/m04-rviz-traverse.png', '<b>Figure 5.</b> Recorded RViz traversal plan using the saved map and localized robot.', 262)
p('The M08 regression completed all six NavigateToPose goals and traversed both openings both ways with zero recoveries. Maximum measured TF position error was 0.038 m and minimum physical wall clearance was 0.243 m. The robot produced 52 plans and 605 physical trajectory samples. The cubes remained in place during this navigation-only regression.')

section('6  Perception and autonomous mission')
p('OpenCV thresholds RGB frames in HSV with two bands for red hue wraparound. Morphology cleans contours. A calibrated projected cuboid fit estimates the position of an upright 0.18 m cube using the camera intrinsics, sensor pose and floor geometry. The node rejects poor fits, ambiguous candidates and positions beyond a 2 m output range. Tracking smooths successive estimates and preserves the acquisition timestamp for freshness checks [5].')
table(['Color', 'Observations', 'Observed range', 'Map P95'], [
    (name.title(), m['count'], f"{m['range_m'][0]:.2f}–{m['range_m'][1]:.2f} m",
     f"{100*m['p95_map_error_m']:.2f} cm") for name, m in vision.items()
], [98, 106, 150, 130], '<b>Table 5.</b> Independent comparison against Gazebo ground truth in the accepted 55-observation regression. Three empty target markings yielded zero detections.')
figure('screenshots/m08-regression-verified-blue_mid_range.png',
       '<b>Figure 6.</b> Real RGB debug view with the fitted blue contour, estimated distance and confidence.', 205)
p('The state machine searches, plans, navigates, aligns, pushes, retreats, reacquires and verifies. Green delivery clears the shared corridor. Red is reacquired face-on before its upper boundary approach. Red and blue turn west of the delivered green cube, then make the final eastward push along the target row. The controller checks projected clearance and can switch the feasible boundary staging side after a failure.')
p('Near contact the pusher can occlude the full silhouette. Odometry bounds each push increment to 0.245 m without vision, or 0.320 m on qualifying straight full-course segments. Each increment is followed by retreat and fresh camera feedback. Nav2 and direct pushing have exclusive command ownership. The independent evaluator projects all eight cube corners into the target footprint and confirms containment with dwell after separation.')

section('7  Results, reliability and decisions')
table(['Final run', 'Cubes', 'Last score sim / wall (s)', 'Mission sim / wall (s)', 'Recoveries'], [
    (name.replace('m08-official-', ''), '3/3',
     f"{m['last_delivery_sim_s']:.2f} / {m['last_delivery_wall_s']:.2f}",
     f"{m['mission_duration_sim_s']:.2f} / {m['mission_duration_wall_s']:.2f}",
     m['recoveries']) for name, m in proof['runs'].items()
], [96, 46, 130, 126, 86], '<b>Table 6.</b> All five independent final-revision trials. Times come from the independent simulation and wall clocks.')
p(f"The final cohort had {proof['accepted']}/5 successes. Mean mission time was {proof['mean_sim_s']:.2f} s simulated and {proof['mean_wall_s']:.2f} s wall time. Minimum robot-wall clearance was {proof['minimum_wall_clearance_m']:.3f} m, with peak speeds 0.420 m/s and 1.050 rad/s. No unintended cube displacement exceeded the 0.016 m diagnostic threshold. The development dataset contains {history['passed']}/{history['runs']} successes across changing revisions.")
table(['Isolated cube', 'Final delivery sim / wall (s)'], [
    ('Green', '131.278 / 131.311'), ('Red', '228.120 / 229.263'), ('Blue', '219.684 / 219.772'),
], [145, 339], '<b>Table 7.</b> Separate M06 runs with the other two cubes at their official poses. All three passed both openings and were scored after retreat.')
p('The initial full routes timed out at 2/3. A diagonal final route caused slip and excess corrections, so the final route uses axis-aligned pushes and measured increments. Near-wall Nav2 aborts led to a centered red reobservation, position/turn separation and alternative staging. A 2.51 m blue measurement exceeded the accuracy gate. The operating-range check and middle-distance validation addressed it. Expected timeout, paused/replayed camera data, and Nav2 deactivation each produced a stationary terminal state.')
figure('results/m08-performance.png',
       '<b>Figure 7.</b> All 19 official test scores and measured trajectories from the latest accepted run. Raw failures and their logs remain in the evidence archive.', 193)

section('8  Reproduction, limitations and references')
p('The audited stack is Ubuntu 24.04.4 host and Ubuntu 24.04.5 Docker runtime, ROS 2 Jazzy, Gazebo Harmonic Sim 8.15.0, ros_gz_bridge 1.0.24, SLAM Toolbox 2.8.5 with the pinned fix, Nav2/AMCL 1.3.13, RViz2 14.1.24, Xacro 2.1.1, Python 3.12.3, OpenCV 4.6.0 and cv_bridge 4.1.0. Colcon core 0.21.3 and rosdep 0.27.0 were audited. ROS domain 74 and the project Gazebo partition isolate the runtime.')
code('docker build -t istun-pushing-dependencies:jazzy -f docker/Dockerfile.compatible docker\n'
     'export PUSHING_BACKEND=docker\n'
     'PUSHING_BASE_IMAGE=istun-pushing-dependencies:jazzy scripts/project setup\n'
     'scripts/project build\n'
     'scripts/project start competition gui:=true rviz:=true\n'
     'scripts/project trial official-demo\n'
     'scripts/project stop')
p('Use a fresh run name and omit the GUI arguments for headless operation. To recreate the map, start mapping, run <font name="DVM">scripts/project explore</font>, then use <font name="DVM">scripts/project save-map</font> with a separate output stem. The source archive contains six packages for description, simulation, navigation, perception, mission and bringup. README and the reproducibility document describe the audited image and public compatibility recipe.')
p('The validation applies to the specified fixed arena and audited host. Contact diagnostics infer unintended contacts from displacement and have limited sensitivity to very light touches. The archive build uses the previously validated project image. A completely fresh public Docker base build remains unverified.')
p('Conclusion', 'sub')
p('Five independent final-revision runs delivered all three cubes within the time limit. The fixed pusher and a camera-guided retreat and reacquisition cycle made repeatable physical delivery possible in the assigned arena.')
p(f'<link href="{repository}" color="#00746e">{repository}</link>')
p('References', 'sub')
p('[1] A. Bayrak, <i>Autonomous Object-Pushing Challenge</i>, CSE412/BYM412 course brief, ISTUN, Fall 2026–2027.', 'caption')
p('[2] Gazebo, <link href="https://gazebosim.org/docs/harmonic/ros2_integration/">Harmonic and ROS 2 integration</link>.', 'caption')
p('[3] Open Navigation, <link href="https://github.com/ros-navigation/navigation2/tree/jazzy">Navigation2 Jazzy source and configuration</link>.', 'caption')
p('[4] S. Macenski et al., <link href="https://github.com/SteveMacenski/slam_toolbox/tree/jazzy">SLAM Toolbox Jazzy</link> and <link href="https://github.com/SteveMacenski/slam_toolbox/commit/f84dad92a6579aeff4fe0c2590bbc74d3348e5af">upstream raster edge fix</link>.', 'caption')
p('[5] OpenCV, <link href="https://github.com/opencv/opencv/blob/4.6.0/doc/tutorials/imgproc/threshold_inRange/threshold_inRange.markdown">HSV thresholding with inRange</link>.', 'caption')
p('[6] Project evidence, <i>m08-final-acceptance.json</i>, <i>m08-benchmark.csv</i> and the recorded trial trajectories.', 'caption')

document = SimpleDocTemplate(str(SUB / 'ISTUN_Technical_Report.pdf'), pagesize=A4,
                             leftMargin=53, rightMargin=53, topMargin=46, bottomMargin=56,
                             title='Autonomous Object-Pushing Challenge — Technical Report')
document.build(body, onFirstPage=footer, onLaterPages=footer)
