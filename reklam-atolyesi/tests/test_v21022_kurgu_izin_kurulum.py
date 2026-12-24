"""2.10.22: kurgu geçişi ve açıklama metni, izin geri çekme, yardımcı betikler, kurulum ve güncelleme
(2.10.18 dış denetimi Y-02, Y-03, Y-07, O-02, O-03, O-04, O-06, O-07, D-02). Sentetik veri; ağ yok."""
from __future__ import annotations

import datetime as dt
import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

from conftest import ROOT, make_active_profile, run_hook, depo_testi
from test_store_stage import new_campaign
from test_v160_plugins import fake_home  # noqa: F401  (fixture)
from admem import editplan
from admem.util import AdMemoryError, jdump, jload, now_iso

import kurulum_dogrula as KD
import plugin_scan as PS
import doctor as DR


# ------------------------------------------------------------------ Y-02: açıklama metni videoda yazı olarak yer almalı
def _plan(status="ready", disclaimer=None, extra_text=None):
    p = {"campaign": "k", "cycle_id": 1, "concept": "A", "hook": "h1", "format": "9x16", "purpose": "production", "status": status,
         "version": 1, "style_snapshot_sha256": "x", "duration_s": 4, "fps": 30, "style": "styles/v1.json",
         "scenes": [
             {"id": "s1", "role": "hook", "start_s": 0, "dur_s": 2, "audio": {"mode": "none", "decision_id": "d1"},
              "layers": [{"type": "video", "source": {"kind": "footage", "asset": "a1", "in_s": 0, "out_s": 2}},
                         {"type": "text", "preset": "text_reveal", "text": "Kısa giriş", "anchor": "safe_top"}]},
             {"id": "s2", "role": "endcard", "start_s": 2, "dur_s": 2, "audio": {"mode": "none", "decision_id": "d2"},
              "layers": [{"type": "component", "component": "EndCard", "props": {"brand": "Marka", "cta": "İncele"}}]}]}
    if disclaimer is not None:
        p["disclaimer"] = disclaimer
    if extra_text:
        p["scenes"][1]["layers"].append({"type": "text", "preset": "text_reveal", "text": extra_text, "anchor": "safe_top"})
    return p


DISC = {"on": True, "text": "Bu reklamdaki  görüntülerin bir kısmı   yapay zekâyla hazırlandı.", "reason": "ai"}


def test_disclaimer_text_must_be_a_text_layer():
    """Şablon açıklama metnini çizmez; hazır plan metni bir yazı katmanında taşımazsa geçmez, taslakta uyarıdır."""
    r = editplan.validate(_plan(disclaimer=DISC))
    assert not r["valid"] and any("disclaimer" in e for e in r["errors"])
    r = editplan.validate(_plan(status="draft", disclaimer=DISC))
    assert not any("disclaimer" in e for e in r["errors"]) and any("disclaimer" in w for w in r["warnings"])
    # boşluk ve büyük/küçük harf farkı önemsiz
    ok = editplan.validate(_plan(disclaimer=DISC, extra_text="BU REKLAMDAKİ görüntülerin bir kısmı yapay zekâyla hazırlandı."))
    assert not any("disclaimer" in e for e in ok["errors"]), ok["errors"]
    off = editplan.validate(_plan(disclaimer={"on": False, "text": DISC["text"]}))
    assert not any("disclaimer" in e for e in off["errors"])


def test_master_template_draws_scene_during_incoming_transition():
    """Geçiş öncesi (sceneFrame < 0) gelen sahne ilk karesinde dondurulmuş olarak çizilir; çizilmezse geçiş boşluğa açılır."""
    src = (ROOT / "templates" / "remotion" / "src" / "Master.tsx").read_text(encoding="utf-8")
    slot = src[src.index("SceneSlot"):]
    assert re.search(r"sceneFrame\s*<\s*0", slot)
    assert re.search(r"<Freeze\s+frame=\{0\}>", slot)


# ------------------------------------------------------------------ Y-03: izin geri çekme bileşen kaynaklarını da tarar
def _consent_setup(store):
    pid, cid, cyid = new_campaign(store)
    ev = store.profile_dir(pid) / "riza.pdf"
    ev.write_bytes(b"%PDF")
    c = store.consent_add(pid, "Kişi 1", "image", "açık rıza", "2026-03-01", str(ev), {"providers": []})
    aid = store.ex("INSERT INTO assets(profile_id,kind,path,sha256,people_json,created_at) VALUES(?,?,?,?,?,?)",
                   (pid, "footage", "malzeme/kisi.mp4", "0" * 64, jdump([{"label": "Kişi 1", "kind": "person", "consent_id": c["id"]}]),
                    now_iso())).lastrowid
    return pid, cid, cyid, c["id"], aid


def _plan_row(store, cid, cyid, layers):
    plan = {"scenes": [{"id": "s1", "layers": layers}]}
    return store.ex("""INSERT INTO edit_plans(campaign_id,cycle_id,format,purpose,status,version,plan_json,sha256,created_at)
                       VALUES(?,?,?,?,?,?,?,?,?)""", (cid, cyid, "9x16", "production", "ready", 1, jdump(plan), "x", now_iso())).lastrowid


def _creative(store, cid, cyid, plan_id, key):
    return store.ex("""INSERT INTO creatives(campaign_id,cycle_id,edit_plan_id,creative_key,file_path,file_name,sha256,media_type,
                       source_variant,delivery_role,format,qc_status,created_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                    (cid, cyid, plan_id, key, f"{key}.mp4", f"{key}.mp4", "0" * 64, "video", "real", "test", "9x16", "passed",
                     now_iso())).lastrowid


def test_consent_withdraw_finds_component_sources_and_launched_creatives(store):
    pid, cid, cyid, consent, aid = _consent_setup(store)
    with store.tx():
        p1 = _plan_row(store, cid, cyid, [{"type": "component", "component": "BeforeAfter",
                                           "props": {"before": {"kind": "footage", "asset": f"a{aid}"},
                                                     "after": {"kind": "footage", "asset": "a999"}}}])
        p2 = _plan_row(store, cid, cyid, [{"type": "component", "component": "PictureInPicture",
                                           "props": {"inset": {"kind": "footage", "asset": f"a{aid}"}}}])
        p3 = _plan_row(store, cid, cyid, [{"type": "video", "source": {"kind": "footage", "asset": "a999"}}])
        c1 = _creative(store, cid, cyid, p1, "k-onceSonra")
        c2 = _creative(store, cid, cyid, p2, "k-kose")
        c3 = _creative(store, cid, cyid, p3, "k-ilgisiz")
        store.ex("INSERT INTO ads(brand_id,campaign_id,cycle_id,creative_key,meta_ad_id,meta_ad_name) VALUES(?,?,?,?,?,?)",
                 (store._brand_id(pid), cid, cyid, "k-kose", "120000001", "Köşe video"))
    r = store.consent_withdraw(pid, consent, "kişi vazgeçti")
    assert sorted(r["plans_affected"]) == sorted([p1, p2])
    # yayındaki kreatif de eskir; ilgisiz kreatife dokunulmaz
    assert sorted(r["creatives_marked_stale"]) == sorted([c1, c2])
    assert store.q1("SELECT qc_status FROM creatives WHERE id=?", (c3,))["qc_status"] == "passed"
    assert len(r["human_actions_created"]) == 1
    item = store.q1("SELECT * FROM action_items WHERE id=?", (r["human_actions_created"][0],))
    assert jload(item["after_json"], {}) == {"status": "PAUSED"} and item["target_meta_id"] == "120000001"


# ------------------------------------------------------------------ O-02: organik konuşma klibi de izin kuralından geçer
def test_organic_talking_clip_needs_consent():
    import candidates as OC
    assets = [{"id": 7, "kind": "footage", "path": "malzeme/kurucu.mp4", "score_json": {"overall": 0.2},
               "people_json": [{"kind": "person", "speaking": True}]},  # izinsiz ve düşük puanlı
              {"id": 8, "kind": "footage", "path": "malzeme/izinli.mp4", "score_json": {"overall": 0.2},
               "people_json": [{"kind": "person", "speaking": True, "consent_id": 3}]}]
    words = [{"text": "x"}] * 20
    r = OC.build(assets, None, [{"in": "analysis/speech/kurucu.wav", "words": words},
                                {"in": "analysis/speech/izinli.wav", "words": words},
                                {"in": "analysis/speech/bilinmeyen.wav", "words": words}])
    talk = [c for c in r["candidates"] if c["kind"] == "talking_clip"]
    assert [Path(c["source"]).stem for c in talk] == ["izinli", "bilinmeyen"]
    assert "consent_check" not in talk[0] and "consent_check" in talk[1]
    # izni geçersiz liste (consent_query) de dökümü dışarıda bırakır
    r = OC.build(assets, None, [{"in": "izinli.wav", "words": words}], no_consent_assets={"8"})
    assert not [c for c in r["candidates"] if c["kind"] == "talking_clip"]


# ------------------------------------------------------------------ O-03: hata hook'u plugin dışı araçta susar
def test_error_hook_silent_for_other_tools_when_it_fails_itself(tmp_path):
    payload = {"session_id": "s-1", "tool_name": "Bash", "error": "komut başarısız"}
    assert run_hook("error_notify.py", payload, None) is None  # veri klasörü yok: başka aracın hatasında plugin konuşmaz
    own = run_hook("error_notify.py", {**payload, "tool_name": "mcp__plugin_reklam-atolyesi_ad_memory__brand_get"}, None)
    assert own and "hata" in own["systemMessage"]


# ------------------------------------------------------------------ O-04: hızlı önizleme ayrı önbellek; kare yazımı Türkçe yolda
def test_fast_preview_does_not_share_final_cache_name(tmp_path, monkeypatch):
    import scenes as SN
    src = tmp_path / "kaynak.mp4"
    src.write_bytes(b"v" * 32)
    monkeypatch.setattr(SN.CM, "plan_corrections", lambda *a, **k: {"enabled": False, "ref": None, "layers": {}, "retake_candidates": []})
    monkeypatch.setattr(SN.CM, "filter_for", lambda *a, **k: None)

    def fake_ffmpeg(args, check=True):
        Path(args[-1]).write_bytes(b"out" + args[-1].encode())
        return subprocess.CompletedProcess(args, 0)
    monkeypatch.setattr(SN, "ffmpeg", fake_ffmpeg)
    plan = {"format": "9x16", "fps": 30, "scenes": [{"id": "s1", "start_s": 0, "dur_s": 2, "audio": {"mode": "none"},
                                                    "layers": [{"type": "video", "source": {"kind": "footage", "asset": "a1", "in_s": 0, "out_s": 2}}]}]}
    assets = {"a1": {"cfr_sdr": str(src)}}
    fast = SN.build(plan, assets, tmp_path / "out", "final", None, None, fast=True)
    final = SN.build(plan, assets, tmp_path / "out", "final", None, None, fast=False)
    assert fast["scenes"]["s1"]["0"]["path"] != final["scenes"]["s1"]["0"]["path"]
    assert final["built"] == 1 and final["reused"] == 0  # final, hızlı önizlemenin düşük kaliteli dosyasını yeniden kullanmaz


def test_sfx_frames_written_even_when_cv2_cannot_write_path(tmp_path, monkeypatch):
    import cv2
    import numpy as np
    import sfx_moments as SF
    video = tmp_path / "klip.mp4"
    w = cv2.VideoWriter(str(video), cv2.VideoWriter_fourcc(*"mp4v"), 10, (32, 32))
    for i in range(10):
        w.write(np.full((32, 32, 3), i * 20, np.uint8))
    w.release()
    monkeypatch.setattr(cv2, "imwrite", lambda *a, **k: False)  # Windows'ta Türkçe karakterli yolda böyle davranır
    moments = [{"t": 0.3, "kind": "cut"}]
    SF.write_frames(str(video), moments, str(tmp_path / "kareler ğüş"))
    assert moments[0].get("frame") and Path(moments[0]["frame"]).is_file() and Path(moments[0]["frame"]).stat().st_size > 0


# ------------------------------------------------------------------ O-06: uzlaştırma canlı çalışan işin kilidini silmez
def test_reconcile_does_not_drop_a_live_claim(store, clock):
    pid, cid, cyid = new_campaign(store)
    j = store.job_upsert(pid, "takip", cid, schedule="09:00")
    assert store.job_claim(pid, j["job_id"], "oturum-aaaa")["claimed"]
    with pytest.raises(AdMemoryError, match="hâlâ çalışıyor"):
        store.job_finish(pid, j["job_id"], "oturum-bbbb", "reconciled")
    clock.advance(minutes=181)  # sahiplenme yarım kalmış sayılır
    assert store.job_finish(pid, j["job_id"], "oturum-bbbb", "reconciled")["last_status"] == "reconciled"
    assert store.job_claim(pid, j["job_id"], "oturum-bbbb")["claimed"]
    store.job_finish(pid, j["job_id"], "oturum-bbbb", "reconciled")  # kendi kilidini her zaman uzlaştırabilir


def test_scheduled_mode_rules_written_into_sub_instructions():
    analyze = (ROOT / "skills" / "analyze" / "SKILL.md").read_text(encoding="utf-8")
    assert "Zamanlanmış" in analyze and "soru sorulmaz" in analyze
    bakim = (ROOT / "commands" / "bakim.md").read_text(encoding="utf-8")
    assert "arşivlenmemiş bir kampanya" in bakim


# ------------------------------------------------------------------ O-07: Türkçe büyük İ ve başarısız kapatma
def test_video_pattern_matches_turkish_uppercase():
    rx = PS.rules()["_video_re"]
    for text in ("VİDEO DÜZENLEME ARACI", "Reels İçin MONTAJ", "KURGU"):
        assert any(p.search(PS.trigger_text({"name": "x", "description": text})) for p in rx), text
    assert not any(p.search(PS.trigger_text({"name": "x", "description": "Toplantı notlarını özetler"})) for p in rx)


def test_failed_disable_is_not_recorded_as_user_acceptance(fake_home, data_dir, monkeypatch):  # noqa: F811
    monkeypatch.setattr(PS, "rows_from_cli", lambda *a, **k: None)
    monkeypatch.setattr(PS.subprocess, "run", lambda args, **k: subprocess.CompletedProcess(args, 1, b"", b"permission denied"))
    monkeypatch.setattr(DR, "find_claude", lambda c=None: "claude")
    rec, det = KD.handle_plugins(data_dir, "devre-disi", interactive=False, claude="claude")
    # kuruma zorunlu plugin sapma olarak kalır; komutu hata veren plugin'ler kullanıcı kabulü diye yazılmaz
    assert rec["plugin_ids"] == ["ses@synced"]
    assert set(det["kapatilamayan"]) == {"altyazi-araci@skills-dir", "remotion@remotion"}
    monkeypatch.setattr(DR, "find_claude", lambda c=None: None)
    rec, det = KD.handle_plugins(data_dir, "devre-disi", interactive=False, claude=None)
    assert rec is None and "kaydedilmedi" in det["karar"]


# ------------------------------------------------------------------ Y-07: kurulum ve güncelleme en düşük Claude Code sürümü
def _ps(name):
    return (ROOT.parent / "musteri-paketi" / name).read_text(encoding="utf-8-sig")


@depo_testi
def test_install_and_update_require_hook_failure_mode_version():
    want = '[version]"2.1.295"'
    assert want in _ps("kur.ps1") and want in _ps("guncelle.ps1")
    up = _ps("guncelle.ps1")
    assert "Get-ClaudeSurum" in up and "$cv -lt $EnDusukClaude" in up
    # boş damga dosyası hata vermez: damgalar tek bir güvenli okuyucudan geçer
    assert "(Get-Content -LiteralPath $pythonStamp -Raw).Trim()" not in up
    assert up.count("Read-Damga $pythonStamp") == 2 and "Read-Damga $nodeStamp" in up


# ------------------------------------------------------------------ D-02: kapı mesajlarında sabit para birimi yok
def test_gate_messages_do_not_hardcode_currency():
    for sk in ("product-onboarding", "brief", "strategy", "launch-pack"):
        t = (ROOT / "skills" / sk / "SKILL.md").read_text(encoding="utf-8")
        gate = t[t.index("## Kapı mesajı"):]
        assert not re.search(r"… TL\b", gate), sk
        assert "<para birimi>" in gate, sk
