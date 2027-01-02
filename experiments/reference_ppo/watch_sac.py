"""Archive completed SAC checkpoints and stop the isolated trial on exit."""
import argparse
import hashlib
import json
import shutil
import subprocess
import time
from pathlib import Path

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("run_directory", type=Path)
parser.add_argument("--run-name", default="SAC_learning_seed42")
args = parser.parse_args()
run = args.run_directory.expanduser()
log = run / 'trainer.log'
archive = run / 'checkpoint-history'
archive.mkdir(exist_ok=True)
seen = 0

def session(name):
    return subprocess.run(['tmux', 'has-session', '-t', '=' + name],
                          stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 0

while True:
    data = log.read_text(errors='replace') if log.exists() else ''
    count = data.count('saved checkpoint in')
    if count > seen:
        path = run / 'checkpoints' / f'{args.run_name}_t.tcpt'
        if path.exists():
            target = archive / f'save-{count:03d}.tcpt'
            shutil.copy2(path, target)
            print(json.dumps({'save': count, 'file': str(target),
                              'sha256': hashlib.sha256(target.read_bytes()).hexdigest()}), flush=True)
            seen = count
    if not session('tmrl-curve-trainer') or not session('tmrl-curve-worker'):
        for name in ('tmrl-curve-trainer', 'tmrl-curve-worker', 'tmrl-curve-relay'):
            if session(name):
                subprocess.run(['tmux', 'send-keys', '-t', '=' + name, 'C-c'])
        print('A trial component exited; stopping the remaining components.', flush=True)
        break
    time.sleep(1)
