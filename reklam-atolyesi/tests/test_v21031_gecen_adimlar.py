"""2.10.31: yarıda kalan ilk kurulum, aynı sürümde geçmiş uzun kontrol adımlarını tekrar etmez.
Kuşkulu her durumda (sürüm, araç, dosya ya da zaman değişmişse) adım baştan çalışır. Sentetik veri; ağ yok."""
from __future__ import annotations

import json
import subprocess
import sys
import time
from pathlib import Path

import pytest

import kurulum_dogrula as KD

SMOKE = {"ok": True, "partial": False, "selftest_dir_removed": True, "steps": [{"step": i, "ok": True} for i in range(1, 10)]}


class Setup:
    """main()'i sahte alt adımlarla çalıştırır; hangi adımın gerçekten çalıştığını sayar."""

    def __init__(self, tmp_path: Path, mp) -> None:
        self.dd, self.tmp, self.mp, self.n = tmp_path / "veri", tmp_path, mp, 0
        self.dd.mkdir()
        self.iz, self.fail, self.calls, self.doctor_sees = "iz-1", set(), [], {}
        mp.setattr(KD, "run_py", self._run)
        mp.setattr(KD, "setup_fingerprint", lambda data_dir: self.iz)
        mp.setattr(KD, "handle_global_skills", lambda *a, **k: (None, {}))
        mp.setattr(KD, "handle_plugins", lambda *a, **k: (None, {}))
        mp.setattr(KD, "compare_turkish", lambda p: {"ok": True})
        mp.setattr(KD, "compare_gallery", lambda p: {"ok": True})
        mp.setattr(KD, "backup_before_update", lambda *a: {})

    def _run(self, args, timeout, label):
        self.calls.append(label)
        opt = lambda k: Path(args[args.index(k) + 1])  # noqa: E731
        ok, out = label not in self.fail, b""
        if label == "duman-testi":
            opt("--out").write_text(json.dumps({**SMOKE, "ok": ok}), encoding="utf-8")
        elif label in ("turkce-render", "galeri") and ok:
            o = opt("--out")
            o.parent.mkdir(parents=True, exist_ok=True)
            o.write_bytes(b"video")
            o.with_suffix(".png").write_bytes(b"kare")
            out = json.dumps({"components": 42, "failed": [], "frames_all_black": []}).encode()
        elif label == "doctor":
            rd = opt("--results-dir")
            self.doctor_sees = {n: json.loads((rd / f"{n}.json").read_text(encoding="utf-8")) for n in ("smoke", "turkish", "gallery")
                                if (rd / f"{n}.json").exists()}
            self.video_ok = Path(self.doctor_sees.get("turkish", {}).get("out", "yok")).exists()
            opt("--json-out").write_text(json.dumps({"ok": ok, "items": [], "write_ok": {"written": ok}}), encoding="utf-8")
        return subprocess.CompletedProcess(args, 0 if ok else 1, out, b"")

    def run(self, *extra) -> tuple[int, list[str]]:
        self.n += 1
        self.calls = []
        self.mp.setattr(KD, "RUN_DIR", None)
        self.mp.setattr(sys, "argv", ["kurulum_dogrula.py", "--data-dir", str(self.dd), "--work", str(self.tmp / f"w{self.n}"),
                                      "--json-out", str(self.tmp / "ozet.json"), *extra])
        with pytest.raises(SystemExit) as e:
            KD.main()
        return e.value.code, list(self.calls)

    @property
    def kayit(self) -> Path:
        return self.dd / "logs" / "gecen-adimlar"


ALL = ["duman-testi", "turkce-render", "galeri", "doctor"]


@pytest.fixture
def setup(tmp_path, monkeypatch):
    return Setup(tmp_path, monkeypatch)


def test_second_try_runs_only_what_is_left(setup):
    setup.fail = {"doctor"}
    assert setup.run() == (1, ALL)
    setup.fail = set()
    assert setup.run() == (0, ["doctor"])
    assert setup.doctor_sees["smoke"] == SMOKE  # son denetim aynı kanıtı görür
    assert setup.doctor_sees["gallery"]["components"] == 42 and setup.doctor_sees["gallery"]["visual_review"]["ok"] is True
    assert setup.doctor_sees["turkish"]["visual_review"]["ok"] is True and setup.video_ok
    assert not setup.kayit.exists()  # kurulum tamamlanınca kayıt silinir
    assert setup.run()[1] == ALL


def test_failed_step_is_never_reused(setup):
    setup.fail = {"duman-testi", "galeri"}
    assert setup.run()[0] == 1
    assert setup.run()[1] == ["duman-testi", "galeri", "doctor"]


def test_interrupted_gallery_keeps_earlier_steps(setup, monkeypatch):
    real = setup._run

    def closed(args, timeout, label):
        if label == "galeri":
            raise KeyboardInterrupt
        return real(args, timeout, label)

    monkeypatch.setattr(KD, "run_py", closed)
    assert setup.run()[0] == 1
    monkeypatch.setattr(KD, "run_py", real)
    assert setup.run() == (0, ["galeri", "doctor"])


@pytest.mark.parametrize("change", ["surum", "iz_yok", "eski", "gelecek", "bozuk_video", "bozuk_kayit", "guncelleme"])
def test_doubtful_results_are_not_reused(setup, change):
    setup.fail = {"doctor"}
    setup.run()
    k = setup.kayit / "turkce-render" / "kayit.json"
    want, extra = ALL, []
    if change == "surum":
        setup.iz = "iz-2"
    elif change == "iz_yok":
        setup.iz = None
    elif change == "guncelleme":
        extra = ["--guncelleme"]
    else:
        want = ["turkce-render", "doctor"]
        if change == "bozuk_video":
            (setup.kayit / "turkce-render" / "tr_final.mp4").write_bytes(b"baska")
        elif change == "bozuk_kayit":
            k.write_text("{yarım", encoding="utf-8")
        else:
            d = json.loads(k.read_text(encoding="utf-8"))
            d["at"] = time.time() + (3600 if change == "gelecek" else -KD.REUSE_MAX_AGE_S - 60)
            k.write_text(json.dumps(d), encoding="utf-8")
    assert setup.run(*extra)[1] == want


def test_fingerprint_follows_plugin_and_programs(tmp_path, monkeypatch):
    root, dd = tmp_path / "eklenti", tmp_path / "veri"
    lock = dd / ".node" / "node_modules" / ".package-lock.json"
    (root / "scripts").mkdir(parents=True)
    lock.parent.mkdir(parents=True)
    lock.write_text("{}")
    (root / "scripts" / "a.py").write_text("x = 1\n")
    tools = {"node": "v1", "ffmpeg": "f1"}
    monkeypatch.setattr(KD, "_tool_version", lambda name, arg: tools[name])
    base = KD.setup_fingerprint(dd, root)
    assert base and KD.setup_fingerprint(dd, root) == base
    (root / "scripts" / "__pycache__").mkdir()
    (root / "scripts" / "__pycache__" / "a.pyc").write_bytes(b"0")
    assert KD.setup_fingerprint(dd, root) == base  # Python'ın kendi yazdığı ara dosyalar sonucu değiştirmez
    seen = {base}
    (root / "scripts" / "a.py").write_text("x = 2\n")
    seen.add(KD.setup_fingerprint(dd, root))
    tools["ffmpeg"] = "f2"
    seen.add(KD.setup_fingerprint(dd, root))
    lock.write_text('{"a": 1}')
    seen.add(KD.setup_fingerprint(dd, root))
    assert len(seen) == 4 and None not in seen
    lock.unlink()
    assert KD.setup_fingerprint(dd, root) is None  # hesaplanamıyorsa bütün adımlar baştan çalışır
