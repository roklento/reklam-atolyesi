"""2.10.21: talimat ile sunucu uyumu (2.10.18 dış denetimi Y-01, O-01, O-05). Sentetik veri; ağ yok."""
from __future__ import annotations

import ast
import re
import sys

import pytest

from conftest import ROOT, make_active_profile, out_file, stage_doc
from test_store_stage import advance_to, new_campaign
from admem.s_creative import _speaking_person
from admem.util import AdMemoryError

sys.path.insert(0, str(ROOT / "hooks"))
import navigator  # noqa: E402


@pytest.fixture(autouse=True)
def _hook_clock(monkeypatch, clock):
    from admem.util import now_iso
    monkeypatch.setattr(navigator, "_now", now_iso)


def _say(store, sid, text, mid):
    store._session_update(sid, lambda s: navigator.record_prompt(s, "UserPromptSubmit", text, "", mid))


# ------------------------------------------------------------------ talimattaki örnek çağrılar ↔ sunucu (Y-01; geri gelmesin)
def _tools() -> dict:
    tree = ast.parse((ROOT / "servers" / "ad_memory" / "server.py").read_text(encoding="utf-8"))
    out = {}
    for n in tree.body:
        if isinstance(n, ast.FunctionDef) and any("tool" in ast.unparse(d) for d in n.decorator_list):
            out[n.name] = [x.arg for x in n.args.args + n.args.kwonlyargs]
    return out


def _split(s: str) -> list[str]:
    out, depth, cur = [], 0, ""
    for ch in s:
        depth += ch in "([{"
        depth -= ch in ")]}"
        if ch == "," and depth == 0:
            out.append(cur)
            cur = ""
        else:
            cur += ch
    return [x.strip() for x in out + [cur]]


def test_instruction_calls_match_server_signatures():
    """Skill, ajan ve komut metinlerinde `araç(...)` biçimindeki her örnek çağrı: adlandırılmış ve adıyla yazılmış her parametre
    sunucuda var; onayı kullanıcının mesajından alan araçlarda (ilk parametre session_id) session_id yazılmış."""
    tools = _tools()
    call = re.compile(r"`([a-z_][a-z0-9_]*)\(([^`]*)\)`")
    probs, seen = [], 0
    files = sorted(list(ROOT.glob("skills/*/SKILL.md")) + list(ROOT.glob("agents/*.md")) + list(ROOT.glob("commands/*.md")))
    for f in files:
        t = f.read_text(encoding="utf-8")
        for m in call.finditer(t):
            name = m.group(1)
            if name not in tools:
                continue
            seen += 1
            params, args = tools[name], _split(m.group(2))
            where = f"{f.relative_to(ROOT)}:{t[:m.start()].count(chr(10)) + 1} {name}"
            for x in args:
                kw = re.match(r"^([a-z_][a-z0-9_]*)\s*=", x)
                if kw and kw.group(1) not in params:
                    probs.append(f"{where}: sunucuda olmayan parametre {kw.group(1)}")
                elif not kw and re.fullmatch(r"[a-z_][a-z0-9_]*", x) and x not in params:
                    probs.append(f"{where}: sunucuda olmayan parametre adı {x}")
            if params[:1] == ["session_id"] and not any(x.startswith("session_id") for x in args):
                probs.append(f"{where}: session_id yazılmamış (onay kullanıcının mesajından alınır)")
    assert seen > 100  # denetim gerçekten çağrı buluyor
    assert not probs, "\n".join(probs)


# ------------------------------------------------------------------ Y-01: talimattaki biçimler sunucuyu çökertmez
def test_flat_provider_list_is_normalised_and_checked(store):
    p = store.profile_create("Düz")["id"]
    store.brand_upsert(p, name="Düz", processing_permissions_json={"basis": "sözleşme", "document_path": "izin.pdf",
                                                                    "providers": ["elevenlabs"]})
    perms = store.q1("SELECT processing_permissions_json FROM brands WHERE id=?", (store._brand_id(p),))["processing_permissions_json"]
    perms = perms if isinstance(perms, dict) else __import__("json").loads(perms)
    assert perms["providers"] == {"elevenlabs": {"basis": "sözleşme", "evidence": "izin.pdf"}}
    assert store.processing_permission_check(p, "elevenlabs", "ses", True)["allowed"]
    assert not store.processing_permission_check(p, "baska", "ses", True)["allowed"]


def test_old_flat_record_does_not_crash(store):
    p = store.profile_create("Eski")["id"]
    store.brand_upsert(p, name="Eski")
    store.ex("UPDATE brands SET processing_permissions_json=? WHERE id=?",
             ('{"basis": "x", "document_path": "y", "providers": ["elevenlabs"]}', store._brand_id(p)))
    assert store.processing_permission_check(p, "elevenlabs", "ses", True)["allowed"]


def test_differentiator_accepts_claim_key(store):
    a = make_active_profile(store)
    pid, prod = a["profile"]["id"], a["product"]["id"]
    store.product_upsert(pid, "Ürün A", product_id=prod, provable_claims_json=[{"claim": "el yapımı", "evidence_kind": "video",
                                                                               "needs_document": False, "verified": True}])
    c = store.campaign_create(pid, prod, "K", goal="satış", result_type="purchase")["campaign"]
    ins = {"kind": "differentiator", "label": "user", "statement": "El yapımı", "evidence": {"claim_ref": "el yapımı"}}
    assert store.competitive_insights_save(pid, [ins], campaign_id=c["id"])["saved"] == 1
    with pytest.raises(AdMemoryError, match="kanıtlanabilir"):
        store.competitive_insights_save(pid, [{**ins, "evidence": {"claim_ref": "yok böyle"}}], campaign_id=c["id"])


def test_feature_meta_keys_are_ignored(store):
    p = store.profile_create("F")["id"]
    assert store._validate_features(p, {"taxonomy_version": "1", "competitive_role": "gap"}) == {}
    with pytest.raises(AdMemoryError, match="bilinmeyen eksen"):
        store._validate_features(p, {"uydurma": "x"})


def _hooks_ready(store):
    pid, cid, cy = new_campaign(store)
    advance_to(store, pid, cid, cy, "S03")
    store.taxonomy_value_add(pid, "buyer", "alici-a", "Örnek alıcı", status="active", user_said="ok")
    k = store.concept_upsert(pid, cid, cy, "A", "Konsept A", "general", decision="accepted", user_said="A olsun",
                             features={"proof": "process", "first_frame": "product", "buyer": "alici-a"},
                             message={"stage": "mofu", "stage_basis": "assumption", "belief": "b", "focus": "desire",
                                      "evidence": [{"kind": "none"}], "expected_action": "x"})
    store.hook_upsert(pid, k["id"], "h1", "product", "ürün", "itme", "ses", "Metin", decision="accepted", user_said="ok")
    return pid, cid, cy, k


def test_hooks_table_can_be_regenerated(store):
    pid, cid, cy, k = _hooks_ready(store)
    first = store.hooks_export_csv(pid, cid, cy)
    assert store.hooks_export_csv(pid, cid, cy)["unchanged"]  # içerik aynı: hiçbir şey değişmez
    store.hook_upsert(pid, k["id"], "h2", "product", "ürün", "itme", "ses", "İkinci", decision="accepted", user_said="ok")
    again = store.hooks_export_csv(pid, cid, cy)
    assert again["path"] == first["path"] and again["rows"] == 2 and again["previous"].endswith("c1-hooks-v1.csv")
    from pathlib import Path
    assert "İkinci" not in Path(again["previous"]).read_text(encoding="utf-8")  # önceki tablo olduğu gibi duruyor
    assert "İkinci" in Path(again["path"]).read_text(encoding="utf-8")


def test_speaking_person_reads_measure_fields():
    assert _speaking_person({"audio_json": {"speech_detected": True}, "score_json": {"person_on_camera": True}})
    assert _speaking_person({"audio_json": {"speech": True, "person_on_camera": True}})
    assert _speaking_person({"people_json": [{"t": 1, "kind": "face", "speaking": True}]})
    assert not _speaking_person({"audio_json": {"speech_detected": True}, "score_json": {"person_on_camera": False}})
    assert not _speaking_person({"audio_json": None, "score_json": None, "people_json": None})


# ------------------------------------------------------------------ O-01: taslak denetiminde tur belge başına
def test_draft_round_is_counted_per_document(store):
    pid, cid, cy = new_campaign(store)
    advance_to(store, pid, cid, cy, "S03")
    store.stage_start(pid, "S03", cid, cy)
    f1 = stage_doc(store, pid, cid, cy, "S03", exhaust=True)
    assert store.draft_check(pid, "S03", f1, cid, cy)["round"] == 1
    f2 = out_file(store, pid, cid, "referans-tahtasi.md", "# Referans tahtası\n\nboş")
    assert store.draft_check(pid, "S03", f2, cid, cy)["round"] == 1


def test_meta_text_scan_failure_is_reported(store, monkeypatch):
    pid, cid, cy = new_campaign(store)
    advance_to(store, pid, cid, cy, "S14")
    store.stage_start(pid, "S14", cid, cy)
    f = stage_doc(store, pid, cid, cy, "S14", exhaust=True)
    monkeypatch.setattr(type(store), "_meta_text_warnings", lambda self, text: None)
    r = store.draft_check(pid, "S14", f, cid, cy)
    assert any(i["code"] == "meta_text" for i in r["issues"])


# ------------------------------------------------------------------ O-05: düzeltilemeyen reklam yedeğe
KEYS = ("MRK_K1_A_video_15_h1_novo_real_c1_r1", "MRK_K1_A_video_15_h2_novo_real_c1_r1")


def _qc_round(store):
    pid, cid, cy = new_campaign(store)
    advance_to(store, pid, cid, cy, "S13")
    ids = []
    for key in KEYS:
        f = store.campaign_dir(pid, cid) / "out" / f"{key}_916.mp4"
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_bytes(key.encode())
        ids.append(store.creative_register(pid, cid, cy, str(f), "test")["id"])
    store.creative_set_qc(pid, cid, [ids[0]], "passed", "qc.md")
    store.creative_set_qc(pid, cid, [ids[1]], "failed", "qc.md")
    store.stage_start(pid, "S13", cid, cy)
    run = store.stage_complete(pid, "S13", [{"path": stage_doc(store, pid, cid, cy, "S13", exhaust=True)}], "qc", cid, cy)["stage_run"]
    return pid, cid, cy, run, ids


def test_failed_ad_moves_to_reserve_and_gate_passes_with_same_yes(store, clock):
    pid, cid, cy, run, ids = _qc_round(store)
    sid = "oturum-qc-01"
    store.session_bind(sid, pid)
    clock.advance(minutes=1)
    _say(store, sid, "evet, devam edelim", "m1")
    with pytest.raises(AdMemoryError, match="QC'den geçmemiş"):
        store.gate_approve(pid, run["id"], run["output_version"], "", cycle_id=cy, session_id=sid)
    r = store.creative_to_reserve(pid, cid, cy, KEYS[1], "son kontrolde düzeltilemeyen yazı taşması", session_id=sid)
    assert r["moved"] == 1 and r["test_left"] == 1
    assert store.q1("SELECT delivery_role FROM creatives WHERE id=?", (ids[1],))["delivery_role"] == "reserve"
    assert store.gate_approve(pid, run["id"], run["output_version"], "", cycle_id=cy, session_id=sid)


def test_reserve_refused_when_no_test_ad_would_remain_or_after_denial(store, clock):
    pid, cid, cy, run, ids = _qc_round(store)
    sid = "oturum-qc-02"
    store.session_bind(sid, pid)
    clock.advance(minutes=1)
    _say(store, sid, "hayır, düzeltelim", "m1")
    with pytest.raises(AdMemoryError, match="onay sayılmaz"):
        store.creative_to_reserve(pid, cid, cy, KEYS[1], "neden", session_id=sid)
    store.creative_to_reserve(pid, cid, cy, KEYS[1], "neden", "evet")
    with pytest.raises(AdMemoryError, match="başka test reklamı kalmıyor"):
        store.creative_to_reserve(pid, cid, cy, KEYS[0], "neden", "evet")


def test_qc_reviewer_fixes_shape_matches_workflow():
    wf = (ROOT / "workflows" / "qc-review.js").read_text(encoding="utf-8")
    agent = (ROOT / "agents" / "qc-reviewer.md").read_text(encoding="utf-8")
    assert "fixes: { type: 'array', items: { type: 'string' } }" in wf and "{madde, öneri}" not in agent
    for js in ("qc-review.js", "render-variants.js"):
        assert not re.search(r"`[^`\n]*:\s*python \$\{a\.plugin_root\}", (ROOT / "workflows" / js).read_text(encoding="utf-8"))
