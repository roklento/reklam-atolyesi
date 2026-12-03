"""2.10.20: veri içe aktarma ve markalar arası sınır (2.10.18 dış denetimi K-01, K-02, K-03, Y-04, K-06, Y-06, Y-08, D-01).
Sentetik veri; ağ yok."""
from __future__ import annotations

import json
import sys
import time

import pytest

from conftest import ROOT, make_active_profile
from test_store_stage import advance_to, new_campaign
from admem.s_meta import _num, detect_decimal
from admem.util import AdMemoryError, decode_import, now_iso

sys.path.insert(0, str(ROOT / "hooks"))
sys.path.insert(0, str(ROOT / "scripts" / "analytics"))
import upload_guard as UG  # noqa: E402
import coach as CO  # noqa: E402
import pano as PN  # noqa: E402

CTX = {"account_id": "act_A", "timezone": "Europe/Istanbul", "currency": "TRY", "result_definition": "purchase",
       "metric_definitions": {}, "attribution_window": "7d_click_1d_view", "action_report_time": "impression"}


def _file(store, pid, name, data: bytes):
    p = store.profile_dir(pid) / name
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(data)
    return p


# ------------------------------------------------------------------ K-01: "CTR (all)" para birimi değildir
def test_english_export_with_ctr_all_is_read(store):
    pid, cid, cy = new_campaign(store)
    t = "Day,Ad ID,Ad name,Impressions,Amount spent (TRY),CTR (all),CPC (all) (TRY)\n2026-03-02,901,a,1000,45.50,1.20,0.80\n"
    r = store.metrics_import_csv(pid, str(_file(store, pid, "en.csv", t.encode())), CTX)
    assert r["rows"] == 1 and r["decimal"] == "."


def test_real_currency_mismatch_still_refused(store):
    pid, cid, cy = new_campaign(store)
    t = "Day,Ad ID,Ad name,Impressions,Amount spent (USD),CTR (all)\n2026-03-02,901,a,1000,45.50,1.20\n"
    with pytest.raises(AdMemoryError, match="USD para biriminde"):
        store.metrics_import_csv(pid, str(_file(store, pid, "usd.csv", t.encode())), CTX)


# ------------------------------------------------------------------ K-02: işaretsiz cp1254 dosya UTF-16 sanılmaz
def test_cp1254_even_length_file_is_read(store):
    pid, cid, cy = new_campaign(store)
    t = "Gün;Reklam Kimliği;Reklam adı;Gösterimler;Harcanan Tutar (TRY)\n2026-03-02;901;ğüşıöç;1000;45,50\n"
    if len(t.encode("cp1254")) % 2:
        t = t.replace("ğüşıöç", "ğüşıöçx")
    p = _file(store, pid, "tr.csv", t.encode("cp1254"))
    assert len(p.read_bytes()) % 2 == 0
    text, enc = decode_import(p.read_bytes())
    assert enc == "cp1254" and "ğüşıöç" in text
    r = store.metrics_import_csv(pid, str(p), CTX)
    assert r["rows"] == 1 and r["decimal"] == ","


def test_utf16_with_bom_still_read():
    text, enc = decode_import("Gün\tTutar\n2026-03-02\t45,50\n".encode("utf-16"))
    assert enc == "utf-16" and text.startswith("Gün")


def test_meta_csv_check_uses_same_reader(tmp_path):
    sys.path.insert(0, str(ROOT / "scripts" / "meta"))
    import meta_tools as MT
    t = "Gün;Reklam Kimliği;Reklam adı;Gösterimler;Harcanan Tutar (TRY)\n2026-03-02;901;ğüşıöç;1000;45,50\n"
    if len(t.encode("cp1254")) % 2:
        t = t.replace("ğüşıöç", "ğüşıöçx")
    p = tmp_path / "tr.csv"
    p.write_bytes(t.encode("cp1254"))
    assert len(p.read_bytes()) % 2 == 0
    r = MT.csv_check(str(p))
    assert not r["missing_required"] and r["decimal"] == ","


# ------------------------------------------------------------------ K-03: ayırıcı emin değilken tahmin edilmez
def test_decimal_detection():
    assert detect_decimal(["0.045", "0.120"]) == "." and _num("0.045", ".") == 0.045
    assert detect_decimal(["12.50 USD"]) == "." and _num("12.50 USD", ".") == 12.5
    assert detect_decimal(["₺1.250,00"]) == ","
    assert detect_decimal(["1.250.000"], strict=True) == ","
    assert detect_decimal(["1.2345"], strict=True) == "."
    assert detect_decimal(["45.50", "1.234"]) == "."  # iki haneli kesir varsa o belirler (önceki davranış)
    # yalnızca tek 3 haneli grup: sütun ayırıcısı yerel ayarı gösterir; çelişki ya da bilinmeyen ayırıcı → sor
    assert detect_decimal(["1,250"], strict=True, delimiter=",") == "."
    assert detect_decimal(["1.250"], strict=True, delimiter=";") == ","
    assert detect_decimal(["1,250"], strict=True, delimiter=";") is None
    assert detect_decimal(["1.250"], strict=True, delimiter="\t") is None
    assert detect_decimal(["1.250"]) == ","  # strict değilken eski tahmin


def test_ambiguous_decimal_asks_before_writing(store):
    pid, cid, cy = new_campaign(store)
    t = "Gün;Reklam Kimliği;Reklam adı;Gösterimler;Harcanan Tutar (TRY);Sıklık\n2026-03-02;901;a;1000;1,250;1,500\n"
    with pytest.raises(AdMemoryError, match="ondalık ayırıcı belirsiz"):
        store.metrics_import_csv(pid, str(_file(store, pid, "amb.csv", t.encode())), CTX)
    assert store.q1("SELECT COUNT(*) AS n FROM metrics_daily")["n"] == 0
    r = store.metrics_import_csv(pid, str(_file(store, pid, "amb.csv", t.encode())), {**CTX, "csv_decimal": ","})
    assert r["rows"] == 1 and r["decimal"] == ","


def test_ambiguous_order_amount_asks(store, tmp_path):
    a = make_active_profile(store)
    pid = a["profile"]["id"]
    f = tmp_path / "o.tsv"
    f.write_bytes("No\tTarih\tTutar\tDurum\nW1\t2026-03-06\t1.250\tÖdendi\n".encode("utf-16"))
    m = {"date": "Tarih", "order_id": "No", "amount": "Tutar", "status": "Durum"}
    with pytest.raises(AdMemoryError, match="ondalık ayırıcı belirsiz"):
        store.sales_import_csv(pid, str(f), "Shopier", m, status_map={"Ödendi": "paid"}, currency="TRY")
    store.sales_import_csv(pid, str(f), "Shopier", m, status_map={"Ödendi": "paid"}, currency="TRY", decimal=",")
    assert store.q1("SELECT amount FROM sales_orders")["amount"] == 1250


# ------------------------------------------------------------------ Y-04: başka markanın klasöründeki dosya
def _two_brands(store):
    pid, cid, cy = new_campaign(store)
    pb = store.profile_create("Marka B")["id"]
    return pid, cid, cy, pb


def test_strategy_document_from_other_brand_refused(store):
    pid, cid, cy, pb = _two_brands(store)
    doc = _file(store, pb, "strateji.md", "B'nin stratejisi".encode())
    advance_to(store, pid, cid, cy, "S02")
    store.cycle_set(pid, cy, budget_plan_json={"allowed_test_ads": 3, "fits_total_budget": True}, test_days=7, cycle_days=14,
                    risk_limits_json={"per_ad": {"amount": 500, "currency": "TRY", "scope": "ad_launch_to_stop",
                                                 "approved_at": "2026-03-02T09:00:00Z", "note": "t"}, "mapping": {}})
    with pytest.raises(AdMemoryError, match="başka bir markanın klasöründe"):
        store.strategy_save(pid, cid, cy, {"positioning": {"type": "gap", "line": "x"}, "portfolio": {"gap": 1}}, document_path=str(doc))


def test_order_file_creative_and_generation_from_other_brand_refused(store):
    pid, cid, cy, pb = _two_brands(store)
    orders = _file(store, pb, "siparis.csv", "No;Tarih;Tutar;Durum\n1;2026-03-02;100,00;Ödendi\n".encode())
    with pytest.raises(AdMemoryError, match="başka bir markanın klasöründe"):
        store.sales_import_csv(pid, str(orders), "Shopier", {"date": "Tarih", "order_id": "No", "amount": "Tutar", "status": "Durum"},
                               status_map={"Ödendi": "paid"}, currency="TRY")
    vid = _file(store, pb, "MRK_K1_A_video_15_h1_novo_real_c1_r1_916.mp4", b"\x00" * 64)
    with pytest.raises(AdMemoryError, match="başka bir markanın klasöründe"):
        store.creative_register(pid, cid, cy, str(vid), "test")
    gid = store.ex("""INSERT INTO generations(profile_id, campaign_id, cycle_id, provider, model, kind, tool_name, params_json, params_hash,
                      estimate_credits, status, updated_at, created_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                   (pid, cid, cy, "p", "m", "video", "t", "{}", "h", 1.0, "running", now_iso(), now_iso())).lastrowid
    with pytest.raises(AdMemoryError, match="başka bir markanın klasöründe"):
        store.generation_update(pid, gid, output_path=str(vid))
    own = _file(store, pid, "cikti.mp4", b"\x00" * 64)
    assert store.generation_update(pid, gid, output_path=str(own))["output_path"] == str(own)


# ------------------------------------------------------------------ K-06: yükleme izni
def _perm_brand(store):
    a = make_active_profile(store)
    pa = a["profile"]["id"]
    pb = store.profile_create("Marka B")["id"]
    store.brand_upsert(pb, name="Marka B", processing_permissions_json={"providers": {"elevenlabs": {"basis": "sözleşme", "evidence": "x.pdf"}}})
    return pa, pb


def test_permission_refuses_other_brands_file(store):
    pa, pb = _perm_brand(store)
    fa = _file(store, pa, "kisi.jpg", b"\xff\xd8yuz")
    with pytest.raises(AdMemoryError, match="başka bir markanın klasöründe"):
        store.processing_permission_check(pb, "elevenlabs", "seslendirme", True, data_kinds=["face"], files=[str(fa)])


def test_face_or_voice_needs_person_consent(store):
    pa, pb = _perm_brand(store)
    fb = _file(store, pb, "kisi.jpg", b"\xff\xd8yuz")
    r = store.processing_permission_check(pb, "elevenlabs", "seslendirme", True, data_kinds=["face"], files=[str(fb)])
    assert not r["allowed"] and any("kişinin izni" in x for x in r["reasons"])
    r = store.processing_permission_check(pb, "elevenlabs", "seslendirme", False, data_kinds=["Ses"], files=[str(fb)])
    assert not r["allowed"] and any("kişisel veridir" in x for x in r["reasons"])
    r = store.processing_permission_check(pb, "elevenlabs", "logo", True, data_kinds=["logo"], files=[str(fb)])
    assert r["allowed"]  # kişi içermeyen tür kişi izni istemez; işletme dayanağı yeter


def _pending_session(data_dir, sid):
    sess = {"plugin_mode": True, "pending_uploads": [{"url": "https://up.example.com/put/abc123?sig=1", "t": time.time()}]}
    (data_dir / ".sessions").mkdir(parents=True, exist_ok=True)
    (data_dir / ".sessions" / f"{sid}.json").write_text(json.dumps(sess), encoding="utf-8")


@pytest.mark.parametrize("cmd", [
    "curl -X PUT --data-binary @x.jpg 'https://up.example.com/put/abc123?sig=1' # izinli_yukleme.py",
    "python scripts/ingest/izinli_yukleme.py --data-dir d; curl -T x.jpg https://up.example.com/put/abc123?sig=1",
    "curl -T x.jpg https://up.example.com/put/abc123?sig=1 && python scripts/ingest/izinli_yukleme.py",
    "bash -c 'curl https://up.example.com/put/abc123?sig=1' scripts/ingest/izinli_yukleme.py",
])
def test_upload_guard_needs_the_script_itself(data_dir, cmd):
    _pending_session(data_dir, "s-up-0001")
    v, _ = UG.guard_bytes({"tool_name": "Bash", "session_id": "s-up-0001", "tool_input": {"command": cmd}}, data_dir)
    assert v == "deny"


def test_upload_script_call_shapes():
    assert UG.is_script_call("python scripts/ingest/izinli_yukleme.py --data-dir d --session s --asset-id a1")
    assert UG.is_script_call("/d/.venv/bin/python /p/scripts/ingest/izinli_yukleme.py --data-dir '/d d' --asset-id a1")
    assert UG.is_script_call('& "C:\\Users\\a b\\.venv\\Scripts\\python.exe" "C:\\p\\scripts\\ingest\\izinli_yukleme.py" --data-dir "C:\\d"',
                             "PowerShell")
    assert not UG.is_script_call("python -c 'import os' scripts/ingest/izinli_yukleme.py")
    assert not UG.is_script_call("python scripts/ingest/izinli_yukleme.py $(cat x)")


# ------------------------------------------------------------------ Y-06: açılamayan oturum dosyası
def test_corrupt_session_with_forgotten_text_is_removed(store, data_dir):
    p = store.profile_create("H")["id"]
    it = store.memory_add("preference", "note", "Sentetik gizli tercih 7712", "user", profile_id=p, force_new=True)["created"]
    sd = data_dir / ".sessions"
    sd.mkdir(parents=True, exist_ok=True)
    bad = sd / "s-bozuk.json"
    bad.write_bytes("{bozuk Sentetik gizli tercih 7712".encode())
    r = store.memory_forget(it["id"], "unut", p)
    assert r["local_copies_complete"] and not bad.exists() and store._forget_pending() == []


def test_unremovable_session_is_kept_as_pending_and_resumed(store, data_dir, monkeypatch):
    from admem import s_memory as SM
    p = store.profile_create("H")["id"]
    it = store.memory_add("preference", "note", "Sentetik gizli tercih 8823", "user", profile_id=p, force_new=True)["created"]
    sd = data_dir / ".sessions"
    sd.mkdir(parents=True, exist_ok=True)
    bad = sd / "s-bozuk2.json"
    bad.write_bytes("{bozuk Sentetik gizli tercih 8823".encode())
    real = SM._drop_file
    monkeypatch.setattr(SM, "_drop_file", lambda f: False)  # silinemeyen dosya (ör. başka program açık tutuyor)
    r = store.memory_forget(it["id"], "unut", p)
    assert not r["local_copies_complete"] and str(bad) in r["backups_unreadable"]
    pend = store._forget_pending()
    assert pend and pend[0]["sessions"] == [str(bad)]
    monkeypatch.setattr(SM, "_drop_file", real)
    r2 = store.memory_forget(it["id"], "unut", p)  # aynı silme yeniden çağrılınca kalan yer tamamlanır
    assert r2["resumed"] and r2["local_copies_complete"] and not bad.exists() and store._forget_pending() == []


# ------------------------------------------------------------------ Y-08: ölçülmeyen izlenme sıfır değildir
def test_unmeasured_3s_view_is_not_zero_rate():
    snap = {"creatives": [{"concept": "A", "concept_features": {"stage": "tofu"}}, {"concept": "B", "concept_features": {"stage": "mofu"}}],
            "cycle": {"budget_plan_json": {}}, "extra": {}}
    rows = {"A": [{"impressions": 1000, "video_3s": None, "thruplay": None, "link_clicks": 10, "spend": 100.0}],
            "B": [{"impressions": 1000, "video_3s": 300, "thruplay": 90, "link_clicks": None, "spend": 100.0}]}
    out = {p["concept"]: p for p in CO.stage_section(snap, rows)["per_concept"]}
    assert out["A"]["metrics"]["hook_rate"] is None and "hook_rate" in out["A"]["unread"]
    assert out["B"]["metrics"]["ctr_link"] is None and "ctr_link" in out["B"]["unread"]
    rows["A"][0]["video_3s"] = 0
    assert CO.stage_section(snap, rows)["per_concept"][0]["metrics"]["hook_rate"] == 0.0  # ölçülen sıfır sıfırdır


# ------------------------------------------------------------------ D-01: panodaki toplam harcama
def test_pano_spent_counts_all_generations(store, data_dir):
    a = make_active_profile(store)
    pid = a["profile"]["id"]
    r = store.campaign_create(pid, a["product"]["id"], "Kampanya", goal="satış", result_type="purchase")
    cid, cyid = r["campaign"]["id"], r["cycle"]["id"]
    for i in range(35):
        store.ex("""INSERT INTO generations(profile_id, campaign_id, cycle_id, provider, model, kind, tool_name, params_json, params_hash,
                    estimate_credits, cost_credits, status, accepted, updated_at, created_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                 (pid, cid, cyid, "p", "m", "video", "t", "{}", f"h{i}", 2.0, 2.0, "completed", 1, now_iso(), now_iso()))
    store.close()
    d = PN.collect(data_dir, pid)
    assert len(d["generations"]) == 30 and d["spent_credits"] == 70.0
