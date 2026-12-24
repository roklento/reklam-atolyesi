"""2.10.32: canlı kabul denemesinin adımları manifest'tedir ve "geçti" kaydı her adımın sonucunu ister. Sentetik veri; ağ yok."""
from __future__ import annotations

import json
import re

import pytest

import manifest as MF
from admem.util import AdMemoryError
from conftest import ROOT

STEPS = {s["id"] for s in MF.ACCEPTANCE_STEPS}


def _run_steps(store) -> dict:
    """Listedeki adımları gerçek Store üzerinde sırayla uygular; her adımın beklenen sonucunu doğrular."""
    seen = {}
    a, b = (store.profile_create(f"Deneme {n}", synthetic=True)["id"] for n in (1, 2))
    assert store.profile_list()["profiles"] == []
    seen["test_profili"] = "iki profil açıldı, listede yok"
    store.brand_upsert(a, name="Deneme 1", timezone="Europe/Istanbul")
    store.brand_upsert(b, name="Deneme 2", timezone="Europe/Istanbul")
    prod = store.product_upsert(a, "Örnek ürün", price=100, currency="TRY")
    assert [(p["name"], p["price"], p["currency"]) for p in store.product_list(a)["products"]] == [("Örnek ürün", 100, "TRY")]
    seen["marka_ve_urun"] = "ürün geri okundu"
    with pytest.raises(AdMemoryError):
        store.product_upsert(b, "Başka ad", product_id=prod["id"])
    assert store.product_list(a)["products"][0]["name"] == "Örnek ürün"
    seen["profil_yalitimi"] = "reddedildi"
    store.memory_add("preference", "style", "kabulnotu sakin müzik", "user", profile_id=a)
    assert "kabulnotu" in json.dumps(store.memory_search("kabulnotu", a), ensure_ascii=False, default=str).replace('"query": "kabulnotu"', "")
    assert "sakin müzik" not in json.dumps(store.memory_search("kabulnotu", b), ensure_ascii=False, default=str)
    seen["hafiza"] = "yalnızca ilk profilde"
    store.checkpoint_save(a, "S00a", {"next_step": "deneme"})
    assert "deneme" in json.dumps(store.checkpoint_get(a)["open"], default=str)
    store.checkpoint_close(a, "S00a", "deneme bitti")
    assert store.checkpoint_get(a)["open"] == []
    seen["devam_notu"] = "okundu, kapandı"
    run = store.stage_start(a, "S00a")
    with pytest.raises(AdMemoryError):
        store.stage_complete(a, "S00a", [], "boş")
    seen["bos_cikti_reddi"] = "reddedildi"
    with pytest.raises(AdMemoryError, match="kapıda değil"):
        store.gate_approve(a, run["id"], run["output_version"], "evet")
    seen["bitmemis_asama_onayi"] = "reddedildi"
    for p in (a, b):
        store.profile_update(p, status="archived")
    with pytest.raises(AdMemoryError):
        store.brand_upsert(a, name="Yeni ad")
    seen["arsiv"] = "arşivde, yazma reddedildi"
    return {"profile_id": a, "steps": {k: {"ok": True, "seen": v} for k, v in seen.items()}}


@pytest.fixture
def evidence(store, data_dir):
    store.plugin_root = data_dir / "plug"
    store.plugin_root.mkdir()
    (store.plugin_root / "system_manifest.json").write_text(
        json.dumps({"live_checks": [c for c in MF.LIVE_CHECKS if c["id"] == "acceptance_16_5"]}), encoding="utf-8")
    data = _run_steps(store)
    f = data_dir / "logs" / "kabul.json"
    f.parent.mkdir(exist_ok=True)

    def record(change=lambda d: None, status="passed", **kw):
        d = json.loads(json.dumps(data))
        change(d)
        f.write_text(json.dumps(d), encoding="utf-8")
        return store.runtime_record("acceptance_16_5", status, **{"evidence_ref": str(f), **kw})
    return record


def test_every_listed_step_works_and_is_accepted(evidence):
    r = evidence()["recorded"]
    assert r["status"] == "passed" and r["component_hashes"]["acceptance_sha256"]


@pytest.mark.parametrize("step", sorted(STEPS))
def test_missing_or_failed_step_is_refused(evidence, step):
    with pytest.raises(AdMemoryError, match=f"yazılmamış.*{step}"):
        evidence(lambda d: d["steps"].pop(step))
    with pytest.raises(AdMemoryError, match=f"geçmeyen.*{step}"):
        evidence(lambda d: d["steps"][step].update(ok=False))
    with pytest.raises(AdMemoryError, match=f"yazılmamış.*{step}"):
        evidence(lambda d: d["steps"][step].update(seen=" "))


def test_record_needs_evidence_and_a_real_test_profile(evidence, store):
    with pytest.raises(AdMemoryError, match="kanıt ister"):
        evidence(evidence_ref=None)
    with pytest.raises(AdMemoryError, match="uygulanamaz"):
        evidence(status="not_applicable", not_applicable_reason="istemiyorum")
    for bad in (None, 9999, "1", True):
        with pytest.raises(AdMemoryError, match="test profili"):
            evidence(lambda d: d.update(profile_id=bad))
    real = store.profile_create("Gerçek marka")["id"]
    with pytest.raises(AdMemoryError, match="test profili"):
        evidence(lambda d: d.update(profile_id=real))
    empty = store.profile_create("Boş deneme", synthetic=True)["id"]
    with pytest.raises(AdMemoryError, match="arşivlenmemiş"):
        evidence(lambda d: d.update(profile_id=empty))
    store.profile_update(empty, status="archived")
    with pytest.raises(AdMemoryError, match="ürün kaydı yok"):
        evidence(lambda d: d.update(profile_id=empty))


def test_failed_result_can_be_recorded_without_evidence(evidence):
    assert evidence(status="failed", evidence_ref=None)["recorded"]["status"] == "failed"


def test_shipped_manifest_has_the_steps():
    m = json.loads((ROOT / "system_manifest.json").read_text(encoding="utf-8"))
    c = next(c for c in m["live_checks"] if c["id"] == "acceptance_16_5")
    assert c["steps"] == MF.ACCEPTANCE_STEPS


def test_steps_use_only_free_memory_tools():
    server = (ROOT / "servers" / "ad_memory" / "server.py").read_text(encoding="utf-8")
    for s in MF.ACCEPTANCE_STEPS:
        assert "creative_" not in s["do"] and "ads_" not in s["do"]
        for tool in re.findall(r"\b((?:profile|brand|product|memory|checkpoint|stage|gate)_(?:create|list|upsert|add|search|save|get|close|start|complete|approve|update))\b", s["do"]):
            assert f"def {tool}(" in server


def test_price_queries_reuse_one_flow():
    cmd = (ROOT / "commands" / "kurulum-kontrol.md").read_text(encoding="utf-8")
    skill = (ROOT / "skills" / "materials" / "SKILL.md").read_text(encoding="utf-8")
    free = json.loads((ROOT / "hooks" / "elevenlabs_tools.json").read_text(encoding="utf-8"))["free"]
    para = cmd[cmd.index("Fiyat sorgusu `flow_id`"):cmd.index("Maliyet korumasının")]
    used = set(re.findall(r"creative_\w+", para))
    assert "flow_id" in para and used and used <= set(free)  # izin listesinde olmayan araç plugin modunda reddedilir
    assert "`flow_id` sorguda, kayıtta (6) ve gerçek çağrıda aynıdır" in skill
