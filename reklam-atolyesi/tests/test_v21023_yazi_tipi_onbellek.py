"""2.10.23: yazı tipi paketinin sürümü sahne önbelleği anahtarına girer; güncelleyici markanın yazı tiplerini korur. Sentetik veri."""
from __future__ import annotations

import json

from conftest import ROOT, depo_testi
import scene_cache as SC


def _lock(d, fonts):
    pk = {"": {}, "node_modules/remotion": {"version": "4.0.0"}, "node_modules/left-pad": {"version": "1.0.0"}}
    pk.update({f"node_modules/@fontsource/{n}": {"version": v} for n, v in fonts.items()})
    d.mkdir(parents=True, exist_ok=True)
    (d / "package-lock.json").write_text(json.dumps({"packages": pk}), encoding="utf-8")
    return SC.lock_versions(d)


def test_font_package_version_changes_scene_key(tmp_path):
    a = _lock(tmp_path / "a", {"inter": "5.3.0", "marka-yazi": "5.1.0"})
    b = _lock(tmp_path / "b", {"inter": "5.3.0", "marka-yazi": "5.2.0"})
    assert a["@fontsource/marka-yazi"] == "5.1.0" and "left-pad" not in a
    plan = {"format": "9x16", "fps": 30, "scenes": [{"id": "s1", "start_s": 0, "dur_s": 2, "layers": []}]}
    key = lambda lock: SC.scene_key(plan, 0, source_hashes={}, style_sha=None, quality="final", scale=1.0, render_versions=lock,
                                    component_sha="x")
    assert key(a) != key(b)  # yazı tipi paketi güncellenince eski sahne yeniden kullanılmaz
    assert key(a) == key(_lock(tmp_path / "c", {"inter": "5.3.0", "marka-yazi": "5.1.0"}))


@depo_testi
def test_updater_reinstalls_brand_fonts_after_clean_install():
    up = (ROOT.parent / "musteri-paketi" / "guncelle.ps1").read_text(encoding="utf-8-sig")
    i_read, i_copy, i_ci = up.index("@fontsource/*"), up.index("Copy-Item -LiteralPath (Join-Path $tpl 'package.json')"), up.index("@('ci',")
    assert i_read < i_copy < i_ci  # liste kopyadan önce okunur
    assert "@('install', '--no-audit', '--no-fund') + $fontlar" in up[i_ci:]
