"""Exercise the packaged local view in an isolated Qt WebEngine process."""
import os
from pathlib import Path
import subprocess
import sys


def test_desktop_journey(tmp_path):
    root=Path(__file__).resolve().parents[1]
    env={**os.environ,'QT_QPA_PLATFORM':'offscreen','PYTHONIOENCODING':'utf-8',
         'QTWEBENGINE_CHROMIUM_FLAGS':'--disable-gpu --disable-gpu-compositing --log-level=3'}
    result=subprocess.run([sys.executable,str(root/'scripts/check_studio_ui.py'),'--output',str(tmp_path/'studio')],
                          cwd=root,env=env,capture_output=True,text=True,encoding='utf-8',timeout=90)
    assert result.returncode==0,result.stdout+'\n'+result.stderr
