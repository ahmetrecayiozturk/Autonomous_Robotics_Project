#!/usr/bin/env python3
"""Start and stop only this workspace's recorded launch process group."""

import argparse
import datetime
import fcntl
from pathlib import Path
import os
import shlex
import signal
import subprocess
import time


def start_time(pid):
    try:
        return Path(f'/proc/{pid}/stat').read_text().rsplit(')', 1)[1].split()[19]
    except (FileNotFoundError, ProcessLookupError):
        return None


def running(path):
    if path.exists():
        pid_text, expected = path.read_text().split()
        pid = int(pid_text)
        if start_time(pid) == expected and os.getpgid(pid) == pid:
            return pid
    return None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('operation', choices=['start', 'stop'])
    parser.add_argument('backend', choices=['native', 'docker'])
    parser.add_argument('log', nargs='?')
    args, command = parser.parse_known_args()
    directory = Path('.runtime')
    directory.mkdir(exist_ok=True)
    record = directory / f'{args.backend}.session'
    with (directory / f'{args.backend}.lock').open('w') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        pid = running(record)
        if args.operation == 'stop':
            if pid is not None:
                os.killpg(pid, signal.SIGINT)
                deadline = time.monotonic() + 18
                while running(record) and time.monotonic() < deadline:
                    time.sleep(0.1)
                if running(record):
                    os.killpg(pid, signal.SIGTERM)
            record.unlink(missing_ok=True)
            return
        if pid is not None:
            parser.error(f'launch {pid} is already active; stop the project first')
        if args.log is None or not command:
            parser.error('start requires a log file and command')
        with Path(args.log).open('w') as log:
            print(f'Started UTC {datetime.datetime.now(datetime.timezone.utc).isoformat()}', file=log)
            print(f'Command {shlex.join(command)}', file=log, flush=True)
            process = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=log,
                                       stderr=subprocess.STDOUT, start_new_session=True)
            record.write_text(f'{process.pid} {start_time(process.pid)}\n')
        print(f'Launch PID {process.pid}, log {args.log}')


if __name__ == '__main__':
    main()
