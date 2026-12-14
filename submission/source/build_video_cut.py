"""Build the silent simulation cut from original screenshots and the untouched mission video."""

import argparse
from datetime import datetime
import csv
import json
from pathlib import Path
import re
import subprocess
import tempfile

import imageio_ffmpeg
from PIL import Image, ImageDraw, ImageFont, ImageOps

ROOT = Path(__file__).resolve().parents[2]
ART = ROOT / 'artifacts'
OUT = ROOT / 'submission/video'
OUT.mkdir(exist_ok=True)
RUN = 'm08-official-gui-05'
ORIGINAL = ART / 'videos' / f'{RUN}.mp4'
TARGET = OUT / 'ISTUN_Simulation_Cut.mp4'
PREFIX_SECONDS = 60
SHOTS = [
    ('m03-gazebo-mapping.png', 'Mapping survey in Gazebo', 'Gazebo still from the accepted SLAM survey. The robot used its 2D LiDAR and odometry.', 15),
    ('m03-rviz-mapping.png', 'SLAM Toolbox in RViz', 'Recorded occupancy grid during mapping. The LiDAR returns define the walls and both passages.', 17),
    ('m04-rviz-traverse.png', 'Autonomous Nav2 traversal', 'Recorded RViz view of a NavigateToPose goal through the two openings on the saved map.', 15),
    ('m04-gazebo-traverse.png', 'Gazebo verification of navigation', 'Recorded traversal view. The robot crosses the fixed arena under AMCL and Nav2.', 13),
]

def make_card(source, title, description, path):
    font_dir = Path('/usr/share/fonts/truetype/dejavu')
    heading = ImageFont.truetype(str(font_dir / 'DejaVuSans-Bold.ttf'), 46)
    detail = ImageFont.truetype(str(font_dir / 'DejaVuSans.ttf'), 25)
    label = ImageFont.truetype(str(font_dir / 'DejaVuSans-Bold.ttf'), 20)
    canvas = Image.new('RGB', (1536, 864), '#eef5f6')
    draw = ImageDraw.Draw(canvas)
    draw.rectangle((0, 0, 1536, 132), fill='#132638')
    draw.text((54, 23), 'ISTUN  /  CSE412 · BYM412', fill='#b8e5e1', font=label)
    draw.text((52, 52), title, fill='white', font=heading)
    with Image.open(ART / 'screenshots' / source) as screen:
        fit = ImageOps.contain(screen.convert('RGB'), (1400, 635), Image.Resampling.LANCZOS)
    canvas.paste(fit, ((1536-fit.width)//2, 140+(635-fit.height)//2))
    draw.text((53, 792), description, fill='#132638', font=detail)
    draw.text((53, 830), 'Authentic screenshot from the stated integration test', fill='#476571', font=label)
    canvas.save(path)


def srt_time(t):
    ms = round(t * 1000)
    hours, rem = divmod(ms, 3600000)
    minutes, rem = divmod(rem, 60000)
    seconds, ms = divmod(rem, 1000)
    return f'{hours:02d}:{minutes:02d}:{seconds:02d},{ms:03d}'


def render_cut():
    if not ORIGINAL.is_file():
        raise SystemExit(f'Original mission capture required at {ORIGINAL}')
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    with tempfile.TemporaryDirectory(prefix='video-cut-', dir=OUT) as folder:
        stage = Path(folder)
        entries = []
        for index, (src, heading, description, length) in enumerate(SHOTS, 1):
            image = stage / f'card-{index}.png'
            make_card(src, heading, description, image)
            entries.extend((f"file '{image.name}'", f'duration {length}'))
        entries.append(f"file '{image.name}'")
        sequence = stage / 'cards.txt'
        sequence.write_text('\n'.join(entries)+'\n')
        card_track = stage / 'context.mp4'
        for command in [
            [ffmpeg, '-v', 'warning', '-y', '-f', 'concat', '-safe', '0', '-i', str(sequence),
             '-t', str(PREFIX_SECONDS), '-vf', 'fps=10,format=yuv420p,setsar=1',
             '-c:v', 'libx264', '-preset', 'ultrafast', '-crf', '19', '-threads', '2', str(card_track)],
            [ffmpeg, '-v', 'warning', '-y', '-i', str(card_track), '-i', str(ORIGINAL),
             '-filter_complex_threads', '1', '-filter_complex',
             '[0:v]setpts=PTS-STARTPTS[a];[1:v]fps=10,format=yuv420p,setsar=1,setpts=PTS-STARTPTS[b];[a][b]concat=n=2:v=1:a=0[cut]',
             '-map', '[cut]', '-c:v', 'libx264', '-preset', 'ultrafast', '-crf', '20', '-threads', '2',
             '-movflags', '+faststart', str(TARGET)],
        ]:
            subprocess.run(command, check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--metadata-only', action='store_true')
    args = parser.parse_args()
    if not args.metadata_only:
        render_cut()
    if not TARGET.is_file():
        raise SystemExit(f'Existing cut required at {TARGET}')
    evidence = ART / 'results' / RUN
    score = json.loads((evidence / 'summary.json').read_text())
    events = [json.loads(line) for line in (evidence / 'events.jsonl').read_text().splitlines()]
    recording_log = (ART / 'logs' / f'{RUN}-record.log').read_text()
    recorded_start = datetime.fromisoformat(re.search(r'^Started UTC (.+)$', recording_log, re.M)[1]).timestamp()
    raw_seconds = json.loads(next(line for line in recording_log.splitlines() if line.startswith('{"video"')))['wall_seconds']
    cues = []
    cursor = 0
    for _, heading, description, duration in SHOTS:
        cues.append((cursor + .5, cursor + min(9., duration - .5), heading + '\n' + description))
        cursor += duration
    def offset(event):
        return PREFIX_SECONDS + event['wall_time_s'] - recorded_start
    start = next(event for event in events if event['phase'] == 'START')
    cues.append((offset(start), offset(start)+7, 'Official autonomous mission begins.\nThe saved map and AMCL are ready.'))
    for event in events:
        if event['phase'] == 'NEXT_CUBE':
            name = event['color']
            tally = len(event['completed'])
            if name == 'blue':
                last_score = offset(start) + score['last_delivery_wall_s']
                cues.append((offset(event)-4, last_score, 'Blue reaches its target and the robot retreats.'))
                cues.append((last_score, PREFIX_SECONDS+raw_seconds-.1, '3/3 verified.'))
            else:
                cues.append((offset(event), offset(event)+6, f'{name.title()} placed. {tally}/3 completed.'))
    blocks = [f'{index}\n{srt_time(a)} --> {srt_time(b)}\n{subtitle}'
              for index, (a, b, subtitle) in enumerate(cues, 1)]
    (OUT / 'ISTUN_Simulation_Captions.srt').write_text('\n\n'.join(blocks) + '\n')
    with (OUT / 'ISTUN_Shot_List.csv').open('w', newline='') as stream:
        writer = csv.writer(stream, lineterminator='\n')
        writer.writerow(('cut_start_s', 'cut_end_s', 'phase', 'source'))
        cursor = 0
        for src, heading, _, duration in SHOTS:
            writer.writerow((cursor, cursor+duration, heading, f'artifacts/screenshots/{src}'))
            cursor += duration
        writer.writerow((cursor, round(cursor+raw_seconds, 2), 'Continuous official mission', f'artifacts/videos/{RUN}.mp4'))
    print(f'Wrote {TARGET.name} at approximately {PREFIX_SECONDS+raw_seconds:.2f} s. Original source retained.')


if __name__ == '__main__':
    main()
