"""2.10.25: ürün türüne göre ayrı organik içerik fikirleri ve yorum cevap taslakları. Sentetik veri."""
from __future__ import annotations

import datetime as dt

import candidates as CA
from conftest import ROOT


def _clip(i, score=0.8):
    return {"id": i, "kind": "footage", "path": f"footage/raw/k{i}.mp4", "score_json": {"overall": score},
            "best_ranges_json": [{"in_s": 0, "out_s": 5}], "used_in_json": [], "tags": "detail"}


def test_ideas_depend_on_product_type():
    titles = {t: [i["title"] for i in CA.ideas(t)] for t in CA.PRODUCT_TYPES}
    assert "Yapılış" in titles["handmade"] and "Yapılış" not in titles["digital"]
    assert "Ekran kaydı" in titles["digital"] and "Ekran kaydı" not in titles["service"]
    assert "İşin yapılışı" in titles["service"] and "Çalışma yeri" not in titles["digital"]
    assert all("Sık gelen soru" in v for v in titles.values())          # ortak fikir her türde
    assert CA.ideas(None) == [] and CA.ideas("bilinmeyen") == []        # tür bilinmiyorsa tahmin yok
    assert "Sezon hazırlığı" in [i["title"] for i in CA.ideas("physical", seasonal=True)]
    assert all(i["needs_shoot"] and i["why"] for i in CA.ideas("service"))


def test_ideas_fill_empty_calendar_days():
    start = dt.date(2026, 3, 2)
    r = CA.build([_clip(1), _clip(2)], per_week=3, start=start, product_type="handmade")
    assert len(r["calendar"]) == 6  # iki hafta: 2 klip + 4 fikir
    assert [c.get("candidate") for c in r["calendar"][:2]] == [0, 1]
    assert all(c["needs_shoot"] for c in r["calendar"][2:]) and r["calendar"][2]["idea"] == 0
    assert r["product_type"] == "handmade" and "izni" in r["idea_rules"]
    full = CA.build([_clip(i) for i in range(1, 8)], per_week=3, start=start, product_type="physical")
    assert not any("idea" in c for c in full["calendar"]) and full["ideas"]  # klipler yetiyorsa fikirler yalnızca listede
    none = CA.build([_clip(1)], per_week=3, start=start)
    assert none["ideas"] == [] and "sorulur" in none["idea_note"] and len(none["calendar"]) == 1


def test_comment_reply_rules_in_skill():
    org = (ROOT / "skills" / "organic" / "SKILL.md").read_text(encoding="utf-8")
    for phrase in ("Yorum cevap taslakları (2.10.25)", "Satın almaya yakın soru", "Şikâyet", "spam", "kaydedilmez",
                   'source_detail="comment"', "Otomatik cevap ya da toplu cevap kurulmaz", "--product-type"):
        assert phrase in org
    shoot = (ROOT / "skills" / "shoot-guide" / "SKILL.md").read_text(encoding="utf-8")
    assert "Organik için kısa çekimler" in shoot and "shoot_menu.json`'a" in shoot
