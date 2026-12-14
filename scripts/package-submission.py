#!/usr/bin/env python3
"""Package the academic deliverables, ROS 2 source, and measured evidence."""

import argparse
import hashlib
from pathlib import Path, PurePosixPath
import subprocess
from tempfile import NamedTemporaryFile
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[1]
PREFIX = PurePosixPath('ISTUN_Autonomous_Pushing')
DIRECTORIES = ('docker/', 'docs/', 'ros2_ws/src/', 'scripts/', 'tests/',
               'artifacts/logs/', 'artifacts/results/', 'artifacts/screenshots/',
               'submission/source/', 'submission/video/')
ROOT_FILES = {'README.md', 'AGENTS.md', '.gitignore', 'ISTUN_CSE412_BYM412_Simulation_Competition_EN.pdf'}
ACADEMIC = {'submission/ISTUN_Technical_Report.pdf', 'submission/ISTUN_Presentation.pdf',
            'submission/ISTUN_Presentation.pptx', 'submission/ISTUN_Speaker_Notes.md',
            'submission/README.md', 'submission/VIDEO_LINK.txt', 'submission/GITHUB_LINK.txt',
            'submission/source/team-academic.json'}
EXCLUDED_SUFFIXES = {'.zip', '.mp4', '.mkv', '.mov', '.webm', '.pyc', '.pyo'}


def git(*args):
    return subprocess.check_output(['git', *args], cwd=ROOT).decode()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path,
                        default=ROOT / 'submission/ISTUN_Robotics_Autonomous_Object_Pushing.zip')
    args = parser.parse_args()
    missing = sorted(name for name in ACADEMIC if not (ROOT / name).is_file())
    if missing:
        parser.error('missing academic files: ' + ', '.join(missing))
    tracked = set(git('ls-files', '-z').rstrip('\0').split('\0'))
    files = sorted(
        name for name in tracked | ACADEMIC
        if (name in ROOT_FILES | ACADEMIC or name.startswith(DIRECTORIES))
        and PurePosixPath(name).suffix.lower() not in EXCLUDED_SUFFIXES
        and '__pycache__' not in PurePosixPath(name).parts
    )
    revision = git('rev-parse', 'HEAD')
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=args.output.parent, prefix='.istun-', suffix='.zip', delete=False) as stream:
        temporary = Path(stream.name)
    try:
        manifest = []
        with ZipFile(temporary, 'w', ZIP_DEFLATED, compresslevel=6) as archive:
            for name in files:
                path = ROOT / name
                archive.write(path, str(PREFIX / name))
                with path.open('rb') as stream:
                    checksum = hashlib.file_digest(stream, 'sha256').hexdigest()
                manifest.append(f'{checksum}  {name}\n')
            archive.writestr(str(PREFIX / 'SOURCE_REVISION'), revision)
            manifest.append(f"{hashlib.sha256(revision.encode()).hexdigest()}  SOURCE_REVISION\n")
            archive.writestr(str(PREFIX / 'SHA256SUMS.txt'), ''.join(manifest))
        with ZipFile(temporary) as archive:
            bad_member = archive.testzip()
            if bad_member:
                raise RuntimeError(f'Corrupt archive member: {bad_member}')
            print(f'{args.output}: {len(archive.infolist())} files; source {revision.strip()}')
        temporary.chmod(0o644)
        temporary.replace(args.output)
    finally:
        temporary.unlink(missing_ok=True)


if __name__ == '__main__':
    main()
