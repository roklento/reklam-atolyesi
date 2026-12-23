"""2.10.24: teklif takibi (ileri tarihli takip, son geçerlilik, önerilen takip, üç gruplu liste, organik kaynak ayrıntısı), huni uyarısı,
kreatif testi bittikten sonraki talimat ve organik "yapılmaz" kuralı. Sentetik veri."""
from __future__ import annotations

import json

import pytest

from admem import db as DB
from admem.s_creative import _all_bofu_warning
from admem.util import AdMemoryError
from conftest import ROOT, make_active_profile
from test_s03_portfolio import at_s03, concept


def _pid(store):
    return make_active_profile(store)["profile"]["id"]


def _read(rel):
    return (ROOT / rel).read_text(encoding="utf-8")


# --- teklif takibi ----------------------------------------------------------------------------------
def test_future_follow_up_and_quote_deadline_accepted(store, clock):
    pid = _pid(store)  # saat 2026-03-02T09:00Z (İstanbul 12:00)
    t = store.dm_thread_open(pid, "whatsapp", segment="corporate", intent="bulk")
    e = store.dm_thread_event(pid, t["ref"], "follow_up", next_follow_up_at="2026-03-16")  # önceden "gelecekte olamaz" diye reddediliyordu
    assert e["next_follow_up_at"] == "2026-03-15T21:00:00Z"
    with pytest.raises(AdMemoryError, match="bir yıldan"):
        store.dm_thread_event(pid, t["ref"], "follow_up", next_follow_up_at="2027-06-01")
    with pytest.raises(AdMemoryError, match="gelecekte"):  # olayın kendi zamanı hâlâ gelecekte olamaz
        store.dm_thread_event(pid, t["ref"], "note", "2026-03-05")
    q = store.dm_thread_event(pid, t["ref"], "quoted", amount=12000, currency="TRY", valid_until="2026-03-20",
                              next_follow_up_at="2026-03-09")
    assert q["quote_valid_until"] == "2026-03-20T20:59:59Z"  # yalnızca tarih: o günün sonuna kadar (markanın saati)
    assert q["next_follow_up_at"] == "2026-03-08T21:00:00Z" and "follow_up_suggested" not in q
    with pytest.raises(AdMemoryError, match="yalnızca teklif"):
        store.dm_thread_event(pid, t["ref"], "note", valid_until="2026-03-20")
    with pytest.raises(AdMemoryError, match="önce olamaz"):
        store.dm_thread_event(pid, t["ref"], "quoted", valid_until="2026-03-01")


@pytest.mark.parametrize("segment,expected", [("individual", "2026-03-03T09:00:00Z"), ("corporate", "2026-03-05T09:00:00Z"),
                                               ("unknown", "2026-03-04T09:00:00Z")])
def test_quote_without_follow_up_gets_suggestion_by_buyer(store, clock, segment, expected):
    pid = _pid(store)
    t = store.dm_thread_open(pid, "instagram_dm", segment=segment)
    q = store.dm_thread_event(pid, t["ref"], "quoted", amount=500, currency="TRY")
    assert q["follow_up_suggested"] is True and q["next_follow_up_at"] == expected


def test_suggestion_moves_to_last_day_morning(store, clock):
    pid = _pid(store)
    t = store.dm_thread_open(pid, "email", segment="corporate")
    q = store.dm_thread_event(pid, t["ref"], "quoted", amount=900, currency="EUR", valid_until="2026-03-03")
    assert q["next_follow_up_at"] == "2026-03-03T07:00:00Z"  # son günün sabahı 10:00 (İstanbul), 3 günden önce
    t2 = store.dm_thread_open(pid, "email", segment="corporate")
    q2 = store.dm_thread_event(pid, t2["ref"], "quoted", valid_until="2026-03-02")  # son gün bugün ve sabah geçti: hemen
    assert q2["next_follow_up_at"] == "2026-03-02T09:00:00Z"


def test_follow_up_list_groups_and_order(store, clock):
    pid = _pid(store)
    old = store.dm_thread_open(pid, "whatsapp", "2026-02-20", segment="individual")
    store.dm_thread_event(pid, old["ref"], "follow_up", "2026-02-21", next_follow_up_at="2026-02-25")      # gecikmiş
    small = store.dm_thread_open(pid, "whatsapp", "2026-03-01")
    store.dm_thread_event(pid, small["ref"], "quoted", "2026-03-01", amount=100, currency="TRY",
                          next_follow_up_at="2026-03-02")                                                  # bugün, küçük teklif
    big = store.dm_thread_open(pid, "email", "2026-03-01", segment="corporate")
    store.dm_thread_event(pid, big["ref"], "quoted", "2026-03-01", amount=50000, currency="TRY",
                          next_follow_up_at="2026-03-02T15:00:00+03:00")                                   # bugün, büyük teklif
    expiring = store.dm_thread_open(pid, "phone", "2026-03-01", segment="corporate")
    store.dm_thread_event(pid, expiring["ref"], "quoted", "2026-03-01", amount=300, currency="TRY", valid_until="2026-03-03",
                          next_follow_up_at="2026-03-07")                                                  # son güne 1 gün
    waiting = store.dm_thread_open(pid, "email", "2026-02-20", segment="corporate")
    store.dm_thread_event(pid, waiting["ref"], "quoted", "2026-02-20", next_follow_up_at="2026-03-20")       # 10 gün sessiz, ileri takip
    week = store.dm_thread_open(pid, "instagram_dm", "2026-03-01")
    store.dm_thread_event(pid, week["ref"], "follow_up", "2026-03-01", next_follow_up_at="2026-03-06")       # bu hafta
    silent = store.dm_thread_open(pid, "messenger", "2026-02-26")                                           # 4 gün sessiz

    r = store.dm_follow_ups(pid)
    g = {k: [x["ref"] for x in v] for k, v in r["groups"].items()}
    assert r["today"] == "2026-03-02"
    assert g["overdue"] == [old["ref"]]
    assert g["today"][:3] == [big["ref"], expiring["ref"], small["ref"]]  # teklif aşaması önce, sonra tutar
    assert silent["ref"] in g["today"] and waiting["ref"] not in sum(g.values(), [])
    assert g["this_week"] == [week["ref"]]
    exp = next(x for x in r["groups"]["today"] if x["ref"] == expiring["ref"])
    assert exp["quote_expires_in_days"] == 1 and "süresinin dolmasına 1 gün" in exp["reason"]
    assert [x["ref"] for x in r["due"]] == g["overdue"] + g["today"] and r["quoted_due"] == 3
    assert r["counts"] == {"overdue": 1, "today": 4, "this_week": 1}


def test_organic_source_detail_and_by_source(store, clock):
    pid = _pid(store)
    with pytest.raises(AdMemoryError, match="yalnızca organik"):
        store.dm_thread_open(pid, "instagram_dm", source="referral", source_detail="profile")
    with pytest.raises(AdMemoryError, match="source_detail"):
        store.dm_thread_open(pid, "instagram_dm", source="organic", source_detail="takipci")
    a = store.dm_thread_open(pid, "instagram_dm", source="organic", source_detail="profile",
                             source_evidence="müşteri profili inceledikten sonra yazdığını söyledi")
    store.dm_thread_open(pid, "instagram_dm", source="organic", source_detail="comment")
    store.dm_thread_open(pid, "instagram_dm", source="organic")
    store.dm_thread_open(pid, "whatsapp", source="referral")
    store.dm_thread_event(pid, a["ref"], "won", amount=800, currency="TRY", paid_via="bank_transfer")
    s = store.dm_summary(pid)
    assert s["by_source"] == {"organic:comment": {"threads": 1, "won": 0}, "organic:profile": {"threads": 1, "won": 1},
                              "organic:unspecified": {"threads": 1, "won": 0}, "referral": {"threads": 1, "won": 0}}


def test_migration_adds_columns(store):
    cols = {r["name"] for r in store.qa("PRAGMA table_info(dm_threads)")}
    assert {"quote_valid_until", "source_detail"} <= cols and DB.SCHEMA_VERSION >= 11


# --- huni uyarısı ------------------------------------------------------------------------------------
def test_all_bofu_warning_rule():
    row = lambda code, stage: {"code": code, "message_json": json.dumps({"stage": stage}) if stage else None}
    assert _all_bofu_warning([row("A", "bofu"), row("B", "bofu")], {"A", "B"})
    assert not _all_bofu_warning([row("A", "bofu"), row("B", "mofu")], {"A", "B"})
    assert not _all_bofu_warning([row("A", "bofu")], {"A"})                       # tek fikirde uyarı yok
    assert not _all_bofu_warning([row("A", "bofu"), row("B", None)], {"A", "B"})   # kartsız fikir: hesap yapılmaz
    assert not _all_bofu_warning([row("A", "bofu"), row("B", "bofu"), row("C", "tofu")], {"A", "B", "C"})


def test_all_bofu_warning_in_check_does_not_block(store):
    pid, cid, cyid = at_s03(store)
    a = concept(store, pid, cid, cyid, "A", {"buyer": "alici-a", "emotion": "duygu-a", "moment": "an-a"}, (("h1", "product", False),))
    b = concept(store, pid, cid, cyid, "B", {"buyer": "alici-b", "emotion": "duygu-b", "moment": "an-a"}, (("h1", "person", False),))
    r = store.concept_diversity_check(pid, cid, cyid)
    assert r["passed"] and r["warnings"] == []
    for k in (a, b):  # mesaj kartını doğrudan "almaya yakın" yap (kanıt denetimi bu testin konusu değil)
        store.ex("UPDATE concepts SET message_json=? WHERE id=?", (json.dumps({"stage": "bofu"}), k["id"]))
    r = store.concept_diversity_check(pid, cid, cyid)
    assert r["passed"] and len(r["warnings"]) == 1 and "satın almaya yakın" in r["warnings"][0]


# --- talimat metinleri -------------------------------------------------------------------------------
def test_after_test_instruction_in_pack_and_coach():
    tpl = _read("templates/reports/yayin-paketi.md")
    assert "Test bitince" in tpl and "kendiliğinden durmaz" in tpl and "1423851372208214" in tpl
    assert "Test bitince (2.10.24" in _read("skills/launch-pack/SKILL.md")
    assert "Kreatif testi bittikten sonra" in _read("skills/coach/SKILL.md")
    assert "okundu 2026-12-23" in _read("skills/ref-legal-tr-meta/SKILL.md")


def test_organic_never_list():
    org = _read("skills/organic/SKILL.md")
    for word in ("takipçi satın alma", "takip et/bırak", "otomatik yorum", "otomatik beğeni", "varsayılan yöntem"):
        assert word in org
    assert "source_detail" in org and "source_detail" in _read("skills/dm-sales/SKILL.md")
