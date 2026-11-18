"""Isolated Chromium process keeps Qt WebEngine lifecycle separate from QWidget tests."""
import os
from pathlib import Path
import subprocess
import sys


def test_real_offline_learning_journey(tmp_path):
    root=Path(__file__).resolve().parents[1]
    env={**os.environ,'QT_QPA_PLATFORM':'offscreen',
         'QTWEBENGINE_CHROMIUM_FLAGS':'--disable-gpu --disable-gpu-compositing --log-level=3',
         'PYTHONIOENCODING':'utf-8'}
    result=subprocess.run([sys.executable,str(root/'scripts/check_learning_ui.py'),'--output',str(tmp_path/'web-qa')],
                          cwd=root,env=env,capture_output=True,text=True,encoding='utf-8',timeout=90)
    assert result.returncode==0,result.stdout+'\n'+result.stderr
