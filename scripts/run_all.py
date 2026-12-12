#!/usr/bin/env python3
"""On the local Windows or Intel macOS host: publish, measure, analyze."""
import subprocess
import sys
from pathlib import Path
from publish_all import publish, host_rid, ROOT
from measure_all import measure

if __name__ == '__main__':
    try:
        rid=host_rid()
        publish(rid)
        report=measure(10,2,100000,50000,10000,2026)
        subprocess.run([sys.executable,str(ROOT/'scripts'/'Аналіз результатів.py'),
                       '--input',str(report),
                       '--output',str(report.parent/'Підсумок')],check=True)
        print(f'Experiment finished on {rid}; see {report.parent}')
    except (OSError,ValueError,RuntimeError,subprocess.CalledProcessError) as exc:
        sys.exit(f'Experiment stopped: {exc}')
