"""2.10.28: kurulumdaki duman testi kendi onay cümlesine takılmaz; render ilerlemesi son kontrolün kaydına akar. Sentetik veri; ağ yok."""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys

import pytest

from conftest import ROOT

import checks as QC
import doctor as DR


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


def _endcard_video(path, hold_from: float):
    """2 sn hareketli görüntü; hold_from saniyesinden sonra sabit kare."""
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"testsrc=s=64x64:d={hold_from}:r=30", "-vf",
                    f"tpad=stop_mode=clone:stop_duration={4 - hold_from}", "-pix_fmt", "yuv420p", str(path)], check=True, stdin=subprocess.DEVNULL)


def _plan(layers):
    return {"scenes": [{"role": "hook", "start_s": 0, "dur_s": 2, "layers": [{"type": "video"}]},
                       {"role": "endcard", "start_s": 2, "dur_s": 2, "layers": layers}]}


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg yok")
def test_still_endcard_is_not_a_freeze(tmp_path):
    card, clip = [{"type": "component"}], [{"type": "video"}, {"type": "component"}]
    late, early = tmp_path / "kapanis.mp4", tmp_path / "erken.mp4"
    _endcard_video(late, 2.4)
    _endcard_video(early, 1.0)
    r = QC.black_freeze(str(late), plan=_plan(card))
    assert r["ok"] and r["endcard_hold"]
    assert not QC.black_freeze(str(late))["ok"]  # plan yoksa kural aynı
    assert not QC.black_freeze(str(late), plan=_plan(clip))["ok"]  # kapanıştaki video donmuşsa hata
    assert not QC.black_freeze(str(early), plan=_plan(card))["ok"]  # donma kapanıştan önce başlıyorsa hata


def test_hooks_pass_doctor_fixed_path_check():
    # doctor bu maddeyi yalnızca kurulumda çalıştırıyordu; bir yorumdaki örnek yol her kurulumu kırmızı yaptı
    assert DR.hooks_with_fixed_paths() == []
