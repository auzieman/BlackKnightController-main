"""Refresh only idle E'ifyd windows after a package update."""
import fcntl
import os
import pwd
import signal
import subprocess
import time

lock = open('/run/lock/eifyd-install.lock', 'w')
fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
user = pwd.getpwnam('alpine')
result = subprocess.run(['pgrep', '-u', str(user.pw_uid), '-x', 'eifyd-installer'],
                        capture_output=True, text=True)
for pid in result.stdout.split():
    os.kill(int(pid), signal.SIGTERM)
subprocess.run(['su', '-s', '/bin/sh', 'alpine', '-c',
                'DISPLAY=:0 XAUTHORITY=/home/alpine/.Xauthority ELM_ENGINE=software_x11 '
                'ECORE_EVAS_ENGINE=software_x11 ELM_ACCEL=none '
                'nohup eifyd-installer > /home/alpine/.local/state/eifyd/gui.log 2>&1 &'], check=True)
time.sleep(3)
subprocess.run(['pgrep', '-u', str(user.pw_uid), '-x', 'eifyd-installer'], check=True)
print('Refreshed idle installer windows; no installation action invoked.')
