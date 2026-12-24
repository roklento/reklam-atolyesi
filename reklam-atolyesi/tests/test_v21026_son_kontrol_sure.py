"""2.10.26: kurulumdaki son kontrol süre aşımında ya da beklenmeyen hatada sessizce kapanmaz.
Özet dosyası her durumda yazılır, takılan adım ve takılan test özette görünür, kurulum penceresi var olmayan dosyayı istemez.
Sentetik veri; ağ yok."""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from pathlib import Path

import pytest

from conftest import ROOT

import common
import kurulum_dogrula as KD


def test_run_logged_stops_on_timeout_and_keeps_output(tmp_path):
    log = tmp_path / "adim.log"
    t0 = time.time()
    cp = common.run_logged([sys.executable, "-c", "import time; print('basladi', flush=True); time.sleep(60)"], log, timeout=2)
    assert time.time() - t0 < 30
    assert cp.returncode == 124 and cp.timed_out
    text = log.read_text(encoding="utf-8")
    assert "basladi" in text and "[süre aşımı]" in text


def test_run_logged_closes_input(tmp_path):
    # giriş bekleyen bir program sonsuza dek beklemez: girişi kapalıdır, hemen dosya sonu görür
    cp = common.run_logged([sys.executable, "-c", "import sys; print(repr(sys.stdin.read()))"], tmp_path / "g.log", timeout=30)
    assert cp.returncode == 0 and b"''" in cp.stdout


def test_conftest_names_stuck_test(tmp_path):
    slow = tmp_path / "test_yavas.py"
    slow.write_text("import time\n\ndef test_takilan():\n    time.sleep(60)\n", encoding="utf-8")
    kl = tmp_path / "kayit"
    env = dict(os.environ, REKLAM_TEST_SURE_SINIRI="2", REKLAM_TEST_TAKILMA_KLASORU=str(kl),
               PYTHONPATH=os.pathsep.join([str(ROOT / "tests"), os.environ.get("PYTHONPATH", "")]))
    cp = common.run_logged([sys.executable, "-m", "pytest", str(slow), "-q", "-p", "no:cacheprovider", "-p", "conftest"],
                           tmp_path / "p.log", timeout=120, cwd=str(tmp_path), env=env)
    assert cp.returncode != 0 and not cp.timed_out
    texts = [f.read_text(encoding="utf-8") for f in kl.glob("takilma-*.txt")]
    assert any("Timeout (" in t and "test_takilan" in t for t in texts)


def _fake_args(data_dir: Path, work: Path) -> list[str]:
    return ["kurulum_dogrula.py", "--data-dir", str(data_dir), "--work", str(work)]


def _summary(data_dir: Path) -> dict:
    files = sorted((data_dir / "logs").glob("kurulum-dogrulama-*.json"))
    assert files, "özet dosyası yazılmadı"
    return json.loads(files[-1].read_text(encoding="utf-8"))


def test_timeout_is_recorded_in_summary(tmp_path, monkeypatch):
    data_dir = tmp_path / "veri"
    data_dir.mkdir()

    def fake_run_py(args, timeout, label):
        log = KD.RUN_DIR / f"{label}.log"
        log.write_text("[süre aşımı]\n", encoding="utf-8")
        cp = subprocess.CompletedProcess(args, 124, b"[s\xc3\xbcre a\xc5\x9f\xc4\xb1m\xc4\xb1]", b"[s\xc3\xbcre a\xc5\x9f\xc4\xb1m\xc4\xb1]")
        cp.timed_out = True
        (KD.RUN_DIR / "takilma-1.txt").write_text("Test: tests/test_x.py::test_y\nTimeout (0:05:00)!\n", encoding="utf-8")
        return cp

    monkeypatch.setattr(KD, "run_py", fake_run_py)
    monkeypatch.setattr(KD, "handle_global_skills", lambda *a, **k: (None, {}))
    monkeypatch.setattr(KD, "handle_plugins", lambda *a, **k: (None, {}))
    monkeypatch.setattr(KD, "RUN_DIR", None)
    monkeypatch.setattr(sys, "argv", _fake_args(data_dir, tmp_path / "w"))
    with pytest.raises(SystemExit) as e:
        KD.main()
    assert e.value.code == 1
    s = _summary(data_dir)
    assert s["ok"] is False
    smoke = next(x for x in s["steps"] if x["step"].startswith("Sentetik duman"))
    assert "sure_asimi" in smoke["detail"] and smoke["detail"]["kayit"].endswith("duman-testi.log")
    assert s["takilan_testler"][0]["test"] == "tests/test_x.py::test_y"
    assert list((data_dir / "logs").glob("kurulum-dogrulama-*/ilerleme.txt"))


def test_unexpected_error_still_writes_summary(tmp_path, monkeypatch):
    data_dir = tmp_path / "veri"
    data_dir.mkdir()

    def boom():
        raise RuntimeError("deneme hatası")

    monkeypatch.setattr(KD, "tz_check", boom)
    monkeypatch.setattr(KD, "RUN_DIR", None)
    monkeypatch.setattr(sys, "argv", _fake_args(data_dir, tmp_path / "w"))
    with pytest.raises(SystemExit) as e:
        KD.main()
    assert e.value.code == 1
    s = _summary(data_dir)
    assert s["ok"] is False and s["steps"][-1]["step"] == "Beklenmeyen hata"
    assert "deneme hatası" in s["steps"][-1]["detail"]["hata"]


def test_windows_setup_does_not_point_to_missing_file():
    t = (ROOT / "scripts" / "setup" / "windows" / "kurulum.ps1").read_text(encoding="utf-8-sig")
    i = t.index("if ($code -ne 0) {", t.index("& $py @args2"))
    block = t[i:i + 1200]
    assert "Get-ChildItem" in block and "if ($ozet)" in block
    assert "sonuç dosyası yazılamadı" in block
