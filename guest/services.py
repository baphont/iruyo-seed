"""Local system services. No network or host disk."""
import os
from pathlib import Path

def snapshot():
    mem=Path('/proc/meminfo').read_text().splitlines()
    ram={r.split(':')[0]:int(r.split()[1])//1024 for r in mem if r.startswith(('MemTotal:', 'MemAvailable:'))}
    return dict(cpu=os.cpu_count(),memory=ram['MemTotal'],free=ram['MemAvailable'],
                kernel=os.uname().release,seconds=int(float(Path('/proc/uptime').read_text().split()[0])))
