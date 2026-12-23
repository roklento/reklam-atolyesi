"""Organik paylaşım adayları (1.5.0): reklam için çekilmiş ama kullanılmamış iyi klipler, kazanan reklamlar ve konuşma dökümleri.

Kaynaklar (yalnızca yerel kayıtlar): asset_query(scope='profile', kind='footage') sonucu (puan, en iyi aralıklar, etiketler, used_in),
isteğe bağlı koçluk analizi (decisions: 'büyüt'/'tut' konseptleri) ve konuşma dökümleri (analysis/speech/*.transcript.json).
Paylaşım yapılmaz: aday listesi, önerilen biçim ve haftalık takvim üretilir; metin taslaklarını skill yazar, kullanıcı paylaşır.
Kişili klipte izin (consent) yoksa aday olmaz.

Organik için ayrı içerik fikirleri (2.10.25): reklam kliplerinden kendiliğinden çıkmayan, güven veren içerikler (yapılış, çalışma yeri,
sık gelen soru gibi) ürün türüne göre önerilir. Bunlar yeni çekim ister; mevcut klip adayları takvimi doldurmuyorsa boş günlere girer.
Ürün türü kayıttan güvenle ayrılmadığı için kullanıcıya sorulur (hizmet kaydı varsa hizmet).

Kullanım: candidates.py --assets assets.json [--analysis analysis.json] [--speech-dir analysis/speech] [--per-week 3] [--start 2026-10-22]
          [--product-type physical|handmade|digital|service] [--seasonal] --out organik.json
"""
from __future__ import annotations

import argparse
import datetime as dt
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "lib"))
from common import emit, read_json, write_json  # noqa: E402

MIN_SCORE = 0.6     # yerel: organik için de görüntü kalitesi eşiği
MIN_RANGE_S = 3.0   # en kısa kullanılabilir aralık
PRODUCT_TYPES = ("physical", "handmade", "digital", "service")
# Organik fikir: (başlık, ne çekilir, neden güven verir). Yerel öneri listesi; genel yazılmıştır, markaya ya da ürüne özgü değildir.
IDEAS: dict[str, list[tuple[str, str, str]]] = {
    "handmade": [
        ("Yapılış", "Ürünün yapılışından 3–4 kısa an: malzeme, eller, son dokunuş. Yüz göstermek gerekmez.",
         "Ürünün nasıl ve kimin elinden çıktığını gösterir; emeği ve fiyatı açıklar."),
        ("Çalışma yeri", "Çalışılan masa ya da oda, alet ve malzemeler; sabah hazırlığı gibi gerçek bir an.",
         "Arkada gerçek bir insan ve gerçek bir yer olduğunu gösterir."),
        ("Paketleme", "Bir siparişin paketlenmesi: kutu, not, kapanış.", "Siparişin özenle hazırlandığını gösterir."),
    ],
    "physical": [
        ("Yakın plan ayrıntı", "Malzeme, dikiş, doku ya da yüzey; elde çevirerek, gün ışığında.",
         "Fotoğrafta görünmeyen kaliteyi gösterir; ekrandan alan kişinin en çok merak ettiği şeydir."),
        ("Kullanım anı", "Ürünün gerçek bir günde kullanılışı; tek hareket, 7–10 saniye.", "Ürünün hayatta nasıl durduğunu gösterir."),
        ("Paketleme ve gönderim", "Siparişin hazırlanıp kargoya verilmesi.", "Siparişin gerçekten gönderildiğini ve nasıl geldiğini gösterir."),
    ],
    "digital": [
        ("Ekran kaydı", "Ürünün tek bir işi 20 saniyede nasıl yaptığı; ekran kaydı ve kısa yazı.",
         "Dijital ürünü elle tutulur yapar; alan kişi ne alacağını görür."),
        ("Kullanım ipucu", "Ürünü alanların az bildiği bir özellik ya da kısa yol.", "Alana değer verildiğini ve ürünün yaşadığını gösterir."),
        ("Nasıl hazırlandı", "Ürünün hazırlanışından bir an: taslak, düzeltme, deneme.", "Arkada emek ve bilgi olduğunu gösterir."),
    ],
    "service": [
        ("İşin yapılışı", "Hizmetin bir adımı baştan sona, kısa kesitlerle. Müşteri görünüyorsa izni alınır.",
         "Ne aldığını bilmeyen kişiye süreci gösterir; belirsizliği azaltır."),
        ("Ekip ve çalışma yeri", "Çalışma yeri, kullanılan araçlar, ekipten biri işin başında.", "Kiminle çalışacağını gösterir."),
        ("Bir günümüz", "Bir iş gününden 4–5 kısa an.", "Hizmetin arkasındaki düzeni gösterir."),
    ],
}
COMMON_IDEAS = [
    ("Sık gelen soru", "Mesajlarda en çok sorulan bir soruya kameraya ya da yazıyla kısa cevap.",
     "Soran kişinin tereddüdünü giderir; aynı soruyu soracak başkalarına da cevap olur."),
    ("Kamera arkası", "Çekim ya da hazırlık sırasında olan küçük, gerçek bir an.", "Profili canlı ve gerçek gösterir."),
]
SEASON_IDEA = ("Sezon hazırlığı", "Sezon için yapılan hazırlıktan bir an; son sipariş günü yalnızca gerçek tarih biliniyorsa yazılır.",
               "Takvimi olan alıcıya ne zaman sipariş vermesi gerektiğini hatırlatır; uydurma aciliyet yoktur.")
IDEA_RULES = ("Kişi görünüyorsa izni alınır (consent_add). İddialar yalnızca ürün kartındakilerdir. Önce/sonra ve sonuç gösteren "
              "içerikte ref-legal-tr-meta kuralları geçerlidir. Bunlar yeni çekim ister; çekim rehberine 'organik için' diye eklenebilir.")


def ideas(product_type: str | None, seasonal: bool = False) -> list[dict]:
    """Ürün türüne göre organik içerik fikirleri (2.10.25). Tür bilinmiyorsa boş liste (tahmin yok; skill kullanıcıya sorar)."""
    if product_type not in PRODUCT_TYPES:
        return []
    rows = list(IDEAS[product_type]) + COMMON_IDEAS + ([SEASON_IDEA] if seasonal else [])
    return [{"kind": "organic_idea", "title": t, "shoot": shoot, "why": why, "format": "Reels 9:16, 7–15 sn ya da kaydırmalı gönderi",
             "needs_shoot": True} for t, shoot, why in rows]


ANGLE_BY_TAG = {"process": "süreç / nasıl yapılıyor", "detail": "yakın çekim doku", "hands": "el işçiliği", "packaging": "paketleme",
                "unboxing": "kutu açılışı", "use": "kullanım anı", "behind": "kamera arkası", "person": "kişi / kurucu"}


def _j(v, default):
    if v is None:
        return default
    if isinstance(v, str):
        import json
        try:
            return json.loads(v)
        except ValueError:
            return default
    return v


def _f(v) -> float:
    try:
        return float(v or 0)
    except (TypeError, ValueError):
        return 0.0


def _no_consent(a: dict, bad_consent: set) -> bool:
    people = _j(a.get("people_json"), []) or []
    tags = [t for t in (a.get("tags") or "").split(",") if t]
    return a.get("id") in bad_consent or "izinsiz" in tags or \
        any((p.get("kind") in ("person", "face") or p.get("speaking")) and not p.get("consent_id") for p in people)


def build(assets: list[dict], analysis: dict | None = None, transcripts: list[dict] | None = None, per_week: int = 3,
          start: dt.date | None = None, no_consent_assets: set | None = None, product_type: str | None = None,
          seasonal: bool = False) -> dict:
    """no_consent_assets: consent_query(...).assets_without_valid_consent kimlikleri (geri çekilmiş izin dahil)."""
    bad_consent = {int(x) for x in (no_consent_assets or set()) if str(x).isdigit()}
    no_consent_stems: set[str] = set()  # 2.10.22: konuşma dökümü de aynı izin kuralından geçer
    for a in assets:
        if a.get("path") and _no_consent(a, bad_consent):
            no_consent_stems.add(Path(str(a["path"])).stem)
    cands, skipped = [], {"used_in_ads": 0, "organic_posted": 0, "low_score": 0, "no_consent": 0, "short": 0}
    for a in assets:
        if a.get("kind") not in (None, "footage"):
            continue
        score = (_j(a.get("score_json"), {}) or {}).get("overall", 0) or 0
        used = _j(a.get("used_in_json"), []) or []
        tags = [t for t in (a.get("tags") or "").split(",") if t]
        if used:
            organic = all(isinstance(u, dict) and u.get("role") == "organic" for u in used)
            skipped["organic_posted" if organic else "used_in_ads"] += 1
            continue
        if score < MIN_SCORE:
            skipped["low_score"] += 1
            continue
        if _no_consent(a, bad_consent):
            skipped["no_consent"] += 1
            continue
        ranges = [r for r in (_j(a.get("best_ranges_json"), []) or []) if isinstance(r, dict) and _f(r.get("out_s")) - _f(r.get("in_s")) >= MIN_RANGE_S]
        if not ranges:
            skipped["short"] += 1
            continue
        angle = next((ANGLE_BY_TAG[t] for t in tags if t in ANGLE_BY_TAG), "ürün anı")
        cands.append({"kind": "unused_clip", "asset_id": a.get("id"), "path": a.get("path"), "ranges": ranges[:3], "score": round(score, 2),
                      "angle": angle, "format": "Reels 9:16, 7–15 sn", "why": "reklam için çekildi ama reklamda kullanılmadı"})
    for d in (analysis or {}).get("decisions", []) or []:
        if d.get("decision") in ("büyüt", "tut") and "kanıt" in (d.get("label") or ""):
            cands.append({"kind": "winning_ad", "concept": d["concept"], "format": "aynı reklam videosu (normal gönderi olarak) ya da sessiz, altyazılı kısa bir kurgusu",
                          "why": f"reklam olarak iyi sonuç verdi ({d['decision']}); normal paylaşımda da aynı mesajı kullanabiliriz", "note": "reklam gönderisi zaten "
                          "profildeyse yeniden paylaşılmaz; reklamı büyütmek için gönderiyi taşımak ayrı bir iştir"})
    known = {Path(str(a["path"])).stem for a in assets if a.get("path")}
    for t in transcripts or []:
        words = t.get("words") or []
        if len(words) >= 12:
            stem = Path(str(t.get("in") or "")).stem
            # 2.10.22: konuşan kişi kişisel veridir. İzni olmayan klibin dökümü aday olmaz; varlık kaydı bulunamayan döküm
            # aday olur ama paylaşmadan önce izin denetimi ister.
            if stem in no_consent_stems:
                skipped["no_consent"] += 1
                continue
            c = {"kind": "talking_clip", "source": t.get("in"), "format": "konuşmalı kısa video", "tool": "asr_local.py cuts",
                 "words": len(words), "why": "kameraya konuşulan bir çekim var: ipucu, soru-cevap ya da kurucunun anlatımı için kullanılabilir"}
            if stem not in known:
                c["consent_check"] = "bu kaydın varlık kaydı bulunamadı: paylaşmadan önce konuşan kişinin izni denetlenir (consent_query)"
            cands.append(c)
    order = {"winning_ad": 0, "talking_clip": 1, "unused_clip": 2}
    cands.sort(key=lambda c: (order[c["kind"]], -(c.get("score") or 0)))
    start = start or dt.date.today()
    per_week = max(1, min(int(per_week), 7))
    gap = 7 / per_week
    slots = per_week * 2
    plan = [{"date": (start + dt.timedelta(days=round(i * gap))).isoformat(), "candidate": i} for i in range(min(len(cands), slots))]
    idea_rows = ideas(product_type, seasonal)
    # Mevcut klipler iki haftayı doldurmuyorsa boş günlere çekim isteyen organik fikirler girer (2.10.25)
    for j, _ in enumerate(idea_rows[:max(0, slots - len(plan))]):
        i = len(plan)
        plan.append({"date": (start + dt.timedelta(days=round(i * gap))).isoformat(), "idea": j, "needs_shoot": True})
    return {"candidates": cands, "skipped": skipped, "calendar": plan, "per_week": per_week,
            "ideas": idea_rows, "product_type": product_type if product_type in PRODUCT_TYPES else None,
            **({"idea_rules": IDEA_RULES} if idea_rows else
               {"idea_note": "Ürün türü verilmedi: organik fikirler için kullanıcıya sorulur (el yapımı, fabrika ürünü, dijital ya da hizmet)."}),
            "note": "Paylaşımı kullanıcı yapar. Organik performans yalnızca beğeni/yorum sayısıyla izlenir (erişim bu bağlantıda yok); "
                    "reklam kararlarına girmez."}


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--assets", required=True)
    ap.add_argument("--analysis")
    ap.add_argument("--speech-dir")
    ap.add_argument("--per-week", type=int, default=3)
    ap.add_argument("--consent", help="consent_query sonucu (assets_without_valid_consent): izni geçersiz kişili klipler aday olmaz")
    ap.add_argument("--start")
    ap.add_argument("--product-type", choices=PRODUCT_TYPES, help="organik fikirler için ürün türü (kullanıcıya sorulur)")
    ap.add_argument("--seasonal", action="store_true", help="sezonluk ürün: sezon hazırlığı fikri eklenir")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    assets = read_json(a.assets)
    if isinstance(assets, dict):
        assets = assets.get("assets") or []
    trs = [read_json(p) for p in sorted(Path(a.speech_dir).glob("*.transcript.json"))] if a.speech_dir and Path(a.speech_dir).is_dir() else []
    bad = {str(x.get("asset_id")) for x in (read_json(a.consent).get("assets_without_valid_consent") or [])} if a.consent else set()
    res = build(assets, read_json(a.analysis) if a.analysis else None, trs, a.per_week,
                dt.date.fromisoformat(a.start) if a.start else None, bad, a.product_type, a.seasonal)
    write_json(a.out, res)
    emit({"out": a.out, "candidates": len(res["candidates"]), "ideas": len(res["ideas"]), "skipped": res["skipped"]})


if __name__ == "__main__":
    main()
