"""2.10.19: onay ve yayın kaydı (2.10.18 dış denetimi K-04, K-05, Y-05). Sentetik veri; ağ yok."""
from __future__ import annotations

import inspect
import sys

import pytest

from conftest import ROOT, stage_doc
from test_analytics import build_campaign
from test_store_stage import advance_to, new_campaign
from admem import approval as AP
from admem.util import AdMemoryError

sys.path.insert(0, str(ROOT / "hooks"))
import navigator  # noqa: E402

KEY = "MRK_K1_A_video_15_h1_novo_real_c1_r1"


@pytest.fixture(autouse=True)
def _hook_clock(monkeypatch, clock):
    """Hook'un yazdığı mesaj zamanı testin saatinden gelsin (süre ve sıra denetimleri gerçekten sınansın)."""
    from admem.util import now_iso
    monkeypatch.setattr(navigator, "_now", now_iso)


def _say(store, sid, text, mid):
    store._session_update(sid, lambda s: navigator.record_prompt(s, "UserPromptSubmit", text, "", mid))


def _approved_package(store):
    """S14 paketi onaylanmış, yayın kaydı bekleyen tur."""
    pid, cid, cy = new_campaign(store)
    advance_to(store, pid, cid, cy, "S14")
    f = store.campaign_dir(pid, cid) / "out" / f"{KEY}_916.mp4"
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_bytes(b"\x00" * 64)
    cr = store.creative_register(pid, cid, cy, str(f), "test")
    store.creative_set_qc(pid, cid, [cr["id"]], "passed", "qc.md")
    rl = store.q1("SELECT risk_limits_json FROM cycles WHERE id=?", (cy,))["risk_limits_json"]
    rl["mapping"] = {KEY: {"amount": 500}}
    store.cycle_set(pid, cy, risk_limits_json=rl)
    store.stage_start(pid, "S14", cid, cy)
    run = store.stage_complete(pid, "S14", [{"path": stage_doc(store, pid, cid, cy, "S14", exhaust=True)}], "paket", cid, cy)["stage_run"]
    store.gate_approve(pid, run["id"], run["output_version"], "onaylıyorum", cycle_id=cy)
    return pid, cid, cy, run


def _launch(store, pid, cid, cy, run, text="", sid=None):
    return store.launch_confirm(pid, cid, cy, run["id"], run["output_version"], [{"meta_ad_id": "111", "creative_key": KEY}],
                                "2026-03-05T00:00:00+03:00", text, session_id=sid)


def _stage(store, cid):
    return store.q1("SELECT stage FROM campaigns WHERE id=?", (cid,))["stage"]


# ------------------------------------------------------------------ K-04: yayın kaydı kullanıcının kendi mesajından
@pytest.mark.parametrize("text", ["hayır, henüz yayınlamadım", "yayına almadım", "yayına alalım mı?", "bilmiyorum"])
def test_launch_refuses_denial_and_keeps_s14(store, text):
    pid, cid, cy, run = _approved_package(store)
    with pytest.raises(AdMemoryError, match="onay sayılmaz"):
        _launch(store, pid, cid, cy, run, text)
    assert _stage(store, cid) == "S14"
    store.stage_back(pid, cid, cy, "S10", "değişiklik")  # geri dönüş hâlâ açık


def test_launch_takes_users_last_message_not_model_text(store, clock):
    pid, cid, cy, run = _approved_package(store)
    sid = "oturum-yayin-01"
    store.session_bind(sid, pid)
    clock.advance(minutes=1)
    _say(store, sid, "hayır, daha yayınlamadım", "m1")
    with pytest.raises(AdMemoryError, match="onay sayılmaz"):
        _launch(store, pid, cid, cy, run, "yayına aldım", sid)  # model "yayına aldım" yazsa da kullanıcının mesajı esas
    assert _stage(store, cid) == "S14"
    clock.advance(minutes=1)
    _say(store, sid, "yayına aldım", "m2")
    assert _launch(store, pid, cid, cy, run, "", sid)["launched"]
    assert _stage(store, cid) == "S15"


def test_failed_launch_check_does_not_use_up_users_message(store, clock):
    """Kimlik hatası kullanıcının "yayına aldım" mesajını harcamaz; düzeltilmiş çağrı aynı mesajla geçer."""
    pid, cid, cy, run = _approved_package(store)
    sid = "oturum-yayin-03"
    store.session_bind(sid, pid)
    clock.advance(minutes=1)
    _say(store, sid, "yayına aldım", "m1")
    with pytest.raises(AdMemoryError, match="bulunamayan"):
        store.launch_confirm(pid, cid, cy, run["id"], run["output_version"], [{"meta_ad_id": "111", "creative_key": KEY}],
                             "2026-03-05T00:00:00+03:00", "", readback={"ad_ids": ["222"]}, session_id=sid)
    with pytest.raises(AdMemoryError, match="test kreatiflerinde yok"):
        store.launch_confirm(pid, cid, cy, run["id"], run["output_version"], [{"meta_ad_id": "111", "creative_key": "YOK"}],
                             "2026-03-05T00:00:00+03:00", "", session_id=sid)
    assert _launch(store, pid, cid, cy, run, "", sid)["launched"]


def test_launch_refuses_message_used_for_package_gate(store, clock):
    """Paketi onaylayan "evet" yayın kaydına da kullanılamaz: paket onayı yayın değildir (K03)."""
    pid, cid, cy = new_campaign(store)
    advance_to(store, pid, cid, cy, "S14")
    f = store.campaign_dir(pid, cid) / "out" / f"{KEY}_916.mp4"
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_bytes(b"\x00" * 64)
    cr = store.creative_register(pid, cid, cy, str(f), "test")
    store.creative_set_qc(pid, cid, [cr["id"]], "passed", "qc.md")
    rl = store.q1("SELECT risk_limits_json FROM cycles WHERE id=?", (cy,))["risk_limits_json"]
    rl["mapping"] = {KEY: {"amount": 500}}
    store.cycle_set(pid, cy, risk_limits_json=rl)
    store.stage_start(pid, "S14", cid, cy)
    run = store.stage_complete(pid, "S14", [{"path": stage_doc(store, pid, cid, cy, "S14", exhaust=True)}], "paket", cid, cy)["stage_run"]
    sid = "oturum-yayin-02"
    store.session_bind(sid, pid)
    clock.advance(minutes=1)
    _say(store, sid, "evet", "m1")
    store.gate_approve(pid, run["id"], run["output_version"], "", cycle_id=cy, session_id=sid)
    with pytest.raises(AdMemoryError, match="başka bir onay"):
        _launch(store, pid, cid, cy, run, "", sid)
    assert _stage(store, cid) == "S14"


def test_launch_tool_requires_session():
    sys.path.insert(0, str(ROOT / "servers" / "ad_memory"))
    import server
    params = inspect.signature(server.launch_confirm).parameters
    assert list(params)[0] == "session_id"
    assert "approval_call(session_id" in inspect.getsource(server.launch_confirm)


# ------------------------------------------------------------------ K-05: günlük Türkçe onaylar ve binlik ayırıcı
@pytest.mark.parametrize("text", ["evet, devam edelim", "tamam, geçebiliriz", "evet, beğendim", "tamam, üretebilirsin",
                                  "evet, başlayabilirsin", "tamam, kaydedelim", "evet çok güzel", "hadi başlayalım evet"])
def test_everyday_turkish_approvals_accepted(text):
    assert AP.check(text) == (True, None)


@pytest.mark.parametrize("text", ["evet ama bütçeyi düşür", "geçmeyelim", "evet, beğenmedim", "tamam ama sonra", "devam edelim mi?",
                                  "hayır, devam etmeyelim", "çok pahalı", "evet, devam edelim ama metni değiştir"])
def test_conditions_and_denials_still_refused(text):
    assert not AP.check(text)[0]


def test_turkish_thousands_separator():
    assert AP.check("evet, 1.250 kredi", 1250) == (True, None)
    assert AP.check("evet 12.500 kredi", 12500) == (True, None)
    assert not AP.check("evet, 1.250 kredi", 125)[0]
    assert AP.check("evet 1,5", 1.5) == (True, None)  # virgül ondalık
    assert not AP.check("evet 1.2,5", 12.5)[0]  # karışık biçim okunamaz, eşleşmez


# ------------------------------------------------------------------ K-05: kapı mesajında birlikte gösterilen kararlar tek "evet"le
def test_group_shares_one_message_only_within_group(store, clock):
    sid = "oturum-grup-01"
    p = store.profile_create("Grup")["id"]
    store.session_bind(sid, p)
    _say(store, sid, "evet, hepsi olsun", "m1")
    assert store._user_approval(sid, None, None, profile_id=p, group="coach:7")
    assert store._user_approval(sid, None, None, profile_id=p, group="coach:7")  # aynı kapının ikinci maddesi
    with pytest.raises(AdMemoryError, match="başka bir onay"):
        store._user_approval(sid, None, None, profile_id=p, group="coach:8")  # başka turun kararları
    with pytest.raises(AdMemoryError, match="başka bir onay"):
        store._user_approval(sid, None, None, profile_id=p)  # grupsuz (ör. ücretli üretim)
    clock.advance(minutes=31)
    with pytest.raises(AdMemoryError, match="dakikadan eski"):
        store._user_approval(sid, None, None, profile_id=p, group="coach:7")  # süre paylaşımda da geçerli


def test_ungrouped_approval_is_not_shared_by_a_group(store):
    sid = "oturum-grup-02"
    p = store.profile_create("Grup2")["id"]
    store.session_bind(sid, p)
    _say(store, sid, "evet", "m1")
    store._user_approval(sid, None, None, profile_id=p)
    with pytest.raises(AdMemoryError, match="başka bir onay"):
        store._user_approval(sid, None, None, profile_id=p, group="coach:7")


def test_gate_and_items_use_matching_groups():
    src_stage = (ROOT / "servers" / "ad_memory" / "admem" / "s_stage.py").read_text(encoding="utf-8")
    src_coach = (ROOT / "servers" / "ad_memory" / "admem" / "s_coach.py").read_text(encoding="utf-8")
    assert 'f"coach:{run[\'cycle_id\']}"' in src_stage and 'group=f"coach:{it[\'cycle_id\']}"' in src_coach
    assert 'f"learn:{int(profile_id)}"' in src_stage and 'group=f"learn:{int(profile_id)}"' in src_coach


# ------------------------------------------------------------------ Y-05: kalıcı kural
def _proposal_ready(store):
    pid, cid, cyid = build_campaign(store)
    store.ex("UPDATE cycles SET test_start='2026-04-01T00:00:00Z' WHERE id=?", (cyid,))
    h = store.hypothesis_add(pid, "Örnek hipotez", "hook_rate", cid, cyid, is_primary=True,
                             pre_registration={"arm_a": "A", "arm_b": "B", "metric": "hook_rate", "direction": "A>B", "comparison_ids": [1, 2]})
    ev = {"hypothesis_id": h["id"], "discovery_cycle_id": 999, "validation_cycle_id": cyid, "discovery_same_direction": True,
          "p_superiority_validation_only": 0.97, "sufficient_data": True,
          "lower_funnel": {"metric": "ctr_link", "same_direction": True, "sufficient": True, "preselected": True}}
    return pid, cyid, ev


def test_playbook_needs_recorded_structure(store):
    pid, cyid, ev = _proposal_ready(store)
    store.ex("UPDATE cycles SET structure_detected=NULL WHERE id=?", (cyid,))
    with pytest.raises(AdMemoryError, match="kaydedilmedi"):
        store.playbook_propose(pid, "kural", ev)
    store.ex("UPDATE cycles SET structure_detected='creative_test' WHERE id=?", (cyid,))
    assert store.playbook_propose(pid, "kural", ev)["status"] == "proposed"


def test_playbook_activation_message_must_follow_proposal(store, clock):
    pid, cyid, ev = _proposal_ready(store)
    store.ex("UPDATE cycles SET structure_detected='creative_test' WHERE id=?", (cyid,))
    sid = "oturum-kural-01"
    store.session_bind(sid, pid)
    _say(store, sid, "evet", "m1")  # kural önerilmeden önce
    clock.advance(minutes=1)
    r = store.playbook_propose(pid, "kural", ev)
    with pytest.raises(AdMemoryError, match="gösterilmeden önce"):
        store.playbook_activate(pid, r["id"], "", session_id=sid)
    clock.advance(minutes=1)
    _say(store, sid, "evet", "m2")
    assert store.playbook_activate(pid, r["id"], "", session_id=sid)["status"] == "active"
