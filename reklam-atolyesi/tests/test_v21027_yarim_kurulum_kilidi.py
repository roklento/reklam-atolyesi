"""2.10.27: güncelleyicinin kilit dosyası yarım ilk kurulumu durdurmaz; güncelleyici yarım kurulumda çalışmaz. Ağ yok."""
from __future__ import annotations

import re

from conftest import ROOT, depo_testi

import doctor as DR

PACKAGE = ROOT.parent / "musteri-paketi"
UPDATER_FILES = {".guncelleme.lock", ".guncelleme-python-sha256"}


def test_setup_accepts_updater_files_in_data_dir():
    t = (ROOT / "scripts" / "setup" / "windows" / "kurulum.ps1").read_text(encoding="utf-8-sig")
    m = re.search(r"\$Allowed = @\((.*?)\)", t, re.S)
    allowed = set(re.findall(r'"([^"]+)"', m.group(1)))
    assert UPDATER_FILES <= allowed
    assert allowed <= DR.DATA_ALLOWED  # kurulumun kabul ettiğini son kontrol de kabul eder


def test_doctor_accepts_updater_files(tmp_path):
    dd = tmp_path / "veri"
    dd.mkdir()
    for name in UPDATER_FILES:
        (dd / name).write_text("")
    r = DR.Report()
    DR.check_data_dir_contents(r, dd, final=False, update=False)
    item = next(i for i in r.items if i["key"] == "data_dir_contents")
    assert item["ok"], item


@depo_testi
def test_updater_refuses_half_install_before_writing_lock():
    t = (PACKAGE / "guncelle.ps1").read_text(encoding="utf-8-sig")
    guard = t.index(".kurulum-statik-tamam")
    assert guard < t.index(".guncelleme.lock") and "kur.cmd" in t[guard:guard + 400]
