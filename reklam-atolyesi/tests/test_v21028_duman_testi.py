"""2.10.28: kurulumdaki duman testi kendi onay cümlesine takılmaz; render ilerlemesi son kontrolün kaydına akar. Sentetik veri; ağ yok."""
from __future__ import annotations

import json
import os
import subprocess
import sys

from conftest import ROOT


def test_smoke_steps_without_render_pass(tmp_path):
    # Hızlı adımlar (3. adım 4K video işler, 4. adım Remotion ister). 1. adım düşerse 3, 4 ve 5 de onun verisiyle düşer.
    dd = tmp_path / "veri dizini"
    dd.mkdir()
    out = tmp_path / "smoke.json"
    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    r = subprocess.run([sys.executable, str(ROOT / "scripts" / "selftest" / "smoke.py"), "--data-dir", str(dd), "--out", str(out),
                        "--only", "1,2,5,9"], capture_output=True, stdin=subprocess.DEVNULL, timeout=900, env=env, cwd=str(ROOT))
    steps = {s["step"]: s for s in json.loads(out.read_text(encoding="utf-8"))["steps"]}
    bad = {n: s.get("error") for n, s in steps.items() if not s["ok"]}
    assert not bad, bad
    assert set(steps) == {1, 2, 5, 9}


def test_render_progress_goes_to_step_log():
    src = (ROOT / "scripts" / "render" / "render.py").read_text(encoding="utf-8")
    assert 'os.environ.get("REKLAM_RENDER_ILERLEME")' in src and "stderr=None" in src
    assert 'REKLAM_RENDER_ILERLEME="1"' in (ROOT / "scripts" / "setup" / "kurulum_dogrula.py").read_text(encoding="utf-8")
    assert "of: cfg.jobs.length" in (ROOT / "scripts" / "render" / "render.mjs").read_text(encoding="utf-8")
