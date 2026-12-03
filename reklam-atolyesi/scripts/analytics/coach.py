"""S16 analiz boru hattı (spec 6.3–6.11, 6.16). YALNIZCA değişmez karar girdisi kopyasını okur (decision_input_snapshot);
hesap sırasında tablodan tekrar veri almaz. Çıktı deterministiktir: aynı kopya → aynı sonuç.

Kullanım: coach.py --snapshot reports/c1-coach_report-input-v1.json --out reports/c1-analysis-v1.json
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "lib"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import emit, read_json, sha256_file, write_json  # noqa: E402
import bayes as B  # noqa: E402
import budget as BU  # noqa: E402

UPPER = ("hook_rate", "hold_rate")
STAGE_METRICS = ("tofu", "mofu", "bofu")
METRICS = ("hook_rate", "hold_rate", "ctr_link", "cvr")
UNMAPPED = "(konseptsiz)"


def _sum(rows, k):
    return sum(float(r.get(k) or 0) for r in rows)


def _jobj(v) -> dict:
    if isinstance(v, str):
        import json
        try:
            return json.loads(v) or {}
        except ValueError:
            return {}
    return v or {}


def scale_layer_of(snap: dict) -> dict | None:
    return _jobj(snap["cycle"].get("budget_plan_json")).get("scale_layer")


def scale_split(snap: dict) -> tuple[list[dict], list[dict]]:
    """Ölçekleme setinin satırları test hesabından ayrılır (coach 6a): (test yapısındaki satırlar, ölçekleme satırları)."""
    layer = scale_layer_of(snap)
    sid = str(layer.get("adset_id")) if layer and layer.get("adset_id") else None
    if not sid:
        return list(snap["rows"]), []
    main, scale = [], []
    for r in snap["rows"]:
        (scale if str(r.get("adset_id") or "") == sid else main).append(r)
    return main, scale


def split_rows(snap: dict, rows: list[dict] | None = None) -> dict:
    w = snap.get("test_window") or {}
    full = set(w.get("full_days") or [])
    excl = set(w.get("excluded_boundary_days") or [])
    test, post, pre, boundary = [], [], [], []
    test_end_day = max(full) if full else None
    for r in (snap["rows"] if rows is None else rows):
        d = r["date"]
        if d in full:
            test.append(r)
        elif d in excl:
            boundary.append(r)
        elif test_end_day and d > test_end_day:
            post.append(r)
        else:
            pre.append(r)
    return {"test": test, "post": post, "pre": pre, "boundary": boundary, "full_days": sorted(full), "excluded_days": sorted(excl)}


def concept_of(snap: dict) -> dict:
    return {c["creative_key"]: c.get("concept") for c in snap.get("creatives", [])}


def role_of(snap: dict) -> dict:
    return {c["creative_key"]: c.get("competitive_role") for c in snap.get("creatives", [])}


def stage_of_concept(snap: dict) -> dict:
    """Konsept kodu → huni aşaması (1.9.0; mesaj kartından sözlüğe yazılan `stage`). Aşaması olmayan konsept yer almaz."""
    out = {}
    for c in snap.get("creatives", []):
        st = _jobj(c.get("concept_features")).get("stage")
        if c.get("concept") and st in STAGE_METRICS:
            out[c["concept"]] = st
    return out


def round_mode_of(snap: dict) -> str:
    return _jobj(snap["cycle"].get("budget_plan_json")).get("round_mode") or "explore"


def _ratio(num, den):
    return round(num / den, 4) if den else None


PAIRED_MIN_COVERAGE = 0.5


def paired_totals(rows: list[dict], num: str, den: str) -> tuple[float | None, float | None, float | None]:
    """Oranın payı ve paydası yalnızca ikisinin birden ölçüldüğü satırlardan toplanır (2.10.2). Bir satırda pay ölçülmemişse o satırın
    paydası da oranın dışında kalır: ölçülmemiş değer sıfır sayılmaz, paydayı da şişirmez. Dönen: (pay, payda, kapsama). Kapsama, oranın
    dayandığı paydanın bütün ölçülmüş paydaya oranıdır. Pay hiç ölçülmemişse (None, None, None)."""
    n = d = 0.0
    seen = False
    d_all = 0.0
    for r in rows:
        dv = r.get(den)
        if dv is None:
            continue
        d_all += float(dv)
        nv = r.get(num)
        if nv is None:
            continue
        seen = True
        n += float(nv)
        d += float(dv)
    if not seen:
        return None, None, None
    return n, d, (round(d / d_all, 4) if d_all else None)


COST_MIN_COVERAGE = 0.8  # 2.10.8: sonuç sayısının ölçüldüğü günlerin harcamadaki payı bu eşiğin altındaysa maliyet hükmü verilmez


def cost_measured(rows: list[dict], target, verified: bool) -> dict:
    """2.10.8: sonuç başı maliyet yalnızca sonucun ölçüldüğü günlerin harcamasıyla hesaplanır (oranlardaki 2.10.2 kuralı). Önceden
    ölçülmemiş satış 0 sayılıyor, bütün günlerin harcaması tek günün satışına bölünüp 'kapat · kanıt' çıkıyordu. Ölçülen günler
    harcamanın COST_MIN_COVERAGE kadarını kapsamıyorsa eşik geçilmiş sayılmaz: ne kapat ne büyüt, etiket 'yetersiz ölçüm'."""
    n_res, d_spend, _ = paired_totals(rows, "results", "spend")
    spend_all = _sum(rows, "spend")
    if n_res is None:  # sonuç hiç ölçülmemiş (ör. pikselsiz hesap): eskisi gibi sonuçsuz, eşik altı
        out = B.cost_posterior(spend_all, 0, target, verified)
        # 2.10.13: ölçülmemiş sonuç sıfır değildir; hedefin altına inme olasılığı verilmez
        out.update(coverage=None, measured=False, threshold_met=False, label="ölçülmedi", gated="measurement_coverage",
                   note="sonuç bu dönemde hiç ölçülmedi; maliyet hükmü verilmez")
        out.pop("p_below_target", None)
        return out
    cov = (d_spend / spend_all) if spend_all else None
    out = B.cost_posterior(d_spend, n_res, target, verified)
    out.update(coverage=round(cov, 4) if cov is not None else None, measured=True)
    if cov is None or cov < COST_MIN_COVERAGE:
        out.update(threshold_met=False, label="yetersiz ölçüm", gated="measurement_coverage",
                   note=f"sonuç sayısı harcamanın yalnızca %{(cov or 0) * 100:.0f}'inin yapıldığı günlerde ölçülmüş; maliyet hükmü verilmez")
        out.pop("p_below_target", None)
    return out


def budget_gate(dec: list[dict], lim: list[dict], cmap: dict) -> None:
    """2.10.8: harcama sınırları öneriden önce tek yerde uygulanır. Kampanyanın toplam sınırı aşıldıysa ya da kalan bütçe yetmiyorsa,
    ya da bir reklam onaylanan reklam başı sınıra ulaştıysa o fikir için 'büyüt' önerilmez; iyi giden fikir 'tut' olarak kalır."""
    total = next((a for a in lim if a["kind"] in ("total_exceeded", "total_near")), None)
    capped = {cmap.get(a.get("creative_key")) for a in lim if a["kind"] == "risk_limit"}
    for d in dec:
        if d["decision"] != "büyüt":
            continue
        if total:
            why = ("kampanyanın toplam harcama sınırı aşıldı" if total["kind"] == "total_exceeded"
                   else "kalan bütçe yarınki kontrole kadar planlanan harcamaya yetmiyor")
        elif d["concept"] in capped:
            why = "bu fikrin bir reklamı onayladığın reklam başı harcama sınırına ulaştı"
        else:
            continue
        d.update(decision="tut", ads_manager=None, gated="budget_limit",
                 why=d["why"] + f"; fikir iyi gidiyor ama {why}: bütçe artırılmaz, önce sınırı birlikte konuşalım")


def stage_section(snap: dict, by_concept: dict) -> dict | None:

    """Huni aşaması teşhisi (1.9.0). Her konsept KENDİ aşamasının metriğiyle okunur; hüküm yine sonuç türüyle verilir. Piksel bir olayı
    göndermiyorsa o metrik okunamadı yazılır (sıfır sayılmaz). Kitle segmenti dökümü (yeni / etkileşime geçmiş / mevcut müşteri) yalnızca
    girdi olarak verildiyse kullanılır; aşama bir kitle değildir, reklamı kimin gördüğü bu dökümle okunur."""
    stages = stage_of_concept(snap)
    if not stages:
        return None
    seg_in = ((snap.get("extra") or {}).get("audience_segments") or {})
    per = []
    for k in sorted(stages):
        rows = by_concept.get(k, [])
        st = stages[k]

        def tot(col):
            vals = [r.get(col) for r in rows if r.get(col) is not None]
            return sum(float(v) for v in vals) if vals else None
        def prate(col):  # 2.10.2: tıklama başına oran yalnızca olayın ölçüldüğü satırlardan; kapsama yetmezse okunamadı
            n, d, cov = paired_totals(rows, col, "link_clicks")
            return _ratio(n, d) if n is not None and cov is not None and cov >= PAIRED_MIN_COVERAGE else None
        imp, v3, thru, clicks = tot("impressions"), tot("video_3s"), tot("thruplay"), tot("link_clicks")
        lpv, vc, atc, ic, pur, spend = (tot(c) for c in ("landing_page_views", "view_content", "add_to_cart", "initiate_checkout",
                                                          "purchases", "spend"))
        # 2.10.20: ölçülmeyen olay sıfır değildir (2.10.8): 3 saniyelik izlenme ya da tıklama hiç ölçülmediyse oran okunamadı sayılır
        # (durağan görselde "açılışı izleme oranı %0" yazılmaz)
        m = {"tofu": {"hook_rate": _ratio(v3, imp) if v3 is not None else None, "hold_rate": _ratio(thru or 0, v3) if v3 else None,
                      "spend_per_3s_view": round(spend / v3, 4) if (spend and v3) else None},
             "mofu": {"ctr_link": _ratio(clicks, imp) if clicks is not None else None, "landing_page_view_rate": prate("landing_page_views"),
                      "view_content_rate": prate("view_content")},
             "bofu": {"add_to_cart_rate": prate("add_to_cart"),
                      "checkout_rate": prate("initiate_checkout"),
                      "cost_per_purchase": round(spend / pur, 2) if (spend and pur) else None}}[st]
        unread = [n for n, v in m.items() if v is None]
        seg = None
        raw = seg_in.get(k)
        if isinstance(raw, dict):
            total = sum(float(raw.get(x) or 0) for x in ("new", "engaged", "existing"))
            if total > 0:
                seg = {x: round(float(raw.get(x) or 0) / total, 4) for x in ("new", "engaged", "existing")}
        note = None
        if seg and st == "bofu" and seg["new"] >= 0.5:
            note = "BOFU mesajının harcamasının çoğu yeni kitleye gitti: mesaj tereddüdü olan kişiye değil, yeni kişiye gösterildi"
        per.append({"concept": k, "stage": st, "metrics": m, "unread": unread, "segments": seg, "segment_note": note,
                    "denominators": {"impressions": imp, "video_3s": v3, "link_clicks": clicks}})
    return {"round_mode": round_mode_of(snap), "per_concept": per,
            "segments_read": bool(seg_in),
            "rule": ("Bu ölçüler yalnızca sorunun nerede olduğunu anlamak içindir; karar, kampanyanın sonuç türüne göre verilir. Farklı aşamalara "
                     "seslenen reklamların sonuç maliyetini karşılaştırmak yalnızca bir ön bakıştır: kısa bir denemede almaya yakın olanlara "
                     "seslenen reklam doğal olarak öne çıkabilir. Oranlar birbiriyle çarpılmaz.")}


def priors_for(snap: dict) -> dict:
    out = {}
    for p in (snap.get("priors") or {}).get("priors", []) or []:
        out[p["metric"]] = (float(p["a"]), float(p["b"]))
    return out


def aggregate(rows: list[dict], key) -> dict:
    g = defaultdict(list)
    for r in rows:
        g[key(r)].append(r)
    return g


def posteriors(groups: dict, priors: dict) -> dict:
    out = {}
    for k, rows in groups.items():
        tot = {c: _sum(rows, c) for c in ("impressions", "video_3s", "thruplay", "link_clicks", "purchases", "spend", "results", "revenue")}
        # 2.10.13: sonucun ölçüldüğü günler (A/B ve maliyet aynı "ölçülmedi" kuralını kullanır; _sum ölçülmeyeni 0 sayar)
        n_res, d_sp, _ = paired_totals(rows, "results", "spend")
        tot["results_measured"] = n_res
        tot["spend_measured"] = d_sp
        tot["results_coverage"] = (d_sp / tot["spend"]) if (n_res is not None and tot["spend"]) else None
        d = {"totals": tot, "rates": {}}
        for m in METRICS:
            num, den = B.RATE_DEF[m]
            # 2.0.0: oran yalnızca payı ve paydası birlikte ölçülmüş günlerden. Önceden ölçülmemiş pay (ör. ThruPlay sütunu olmayan CSV,
            # pikselsiz hesapta satın alma) 0 sayılıyor, "tutma %0 · kanıt" gibi yanlış ve kesin görünen bir oran çıkıyordu.
            ok = [r for r in rows if r.get(num) is not None and r.get(den) is not None]
            if not ok:
                d["rates"][m] = None
                continue
            post = B.rate_posterior(m, _sum(ok, num), _sum(ok, den), priors.get(m), _sum(ok, den))
            d["rates"][m] = post.as_dict() if post else None
        out[k] = d
    return out


def spend_distribution(groups: dict) -> dict:
    total = sum(_sum(rows, "spend") for rows in groups.values()) or 0.0
    out = {}
    for k, rows in groups.items():
        sp = _sum(rows, "spend")
        share = sp / total if total else 0.0
        out[k] = {"spend": round(sp, 2), "share": round(share, 4), "starved": share < 0.10}
    return out


def fatigue(rows_by_creative: dict) -> list[dict]:
    """6.7: 7 günlük hook oranı ilk 3 günlük bazın %20'den fazla altı; frekans artarken CTR düşüşü; CPM 1,5× sıçrama."""
    alerts = []
    for k, rows in rows_by_creative.items():
        rows = sorted(rows, key=lambda r: r["date"])
        if len(rows) < 6:
            continue
        base = rows[:3]
        last7 = rows[3:][-7:]  # baz günleriyle örtüşmez (2.0.0: 6–9 günde son 7 gün bazı da içeriyor, düşüşü sulandırıyordu)
        def rate(rs, n, d):  # ölçülmemiş gün 0 sayılmaz (2.0.0)
            rs = [r for r in rs if r.get(n) is not None and r.get(d) is not None]
            den = _sum(rs, d)
            return _sum(rs, n) / den if den else None
        hb, h7 = rate(base, "video_3s", "impressions"), rate(last7, "video_3s", "impressions")
        if hb and h7 is not None and h7 < hb * 0.8:
            alerts.append({"creative": k, "kind": "hook_decline", "base": round(hb, 4), "last7": round(h7, 4),
                           "msg": "son 7 günde videonun açılışını izleyenlerin oranı, ilk 3 güne göre %20'den fazla düştü; izleyenler reklamdan sıkılmış olabilir (kesin değil)"})
        f_first = statistics.mean([float(r.get("frequency") or 0) for r in base])
        f_last = statistics.mean([float(r.get("frequency") or 0) for r in last7])
        c_first, c_last = rate(base, "link_clicks", "impressions"), rate(last7, "link_clicks", "impressions")
        if f_last > f_first * 1.15 and c_first and c_last is not None and c_last < c_first * 0.85:
            alerts.append({"creative": k, "kind": "freq_up_ctr_down", "msg": "aynı kişiler reklamı daha sık görüyor ve tıklama oranı düşüyor; izleyenler reklamdan sıkılmış olabilir"})
        cpm_base = _sum(base, "spend") / _sum(base, "impressions") * 1000 if _sum(base, "impressions") else None
        for r in last7:
            if cpm_base and r.get("impressions") and float(r["spend"] or 0) / float(r["impressions"]) * 1000 > cpm_base * 1.5:
                alerts.append({"creative": k, "kind": "cpm_spike", "date": r["date"], "msg": "1.000 gösterimin maliyeti ilk günlerin 1,5 katına çıktı; Meta'da rekabet artmış ya da kitle daralmış olabilir"})
                break
    return alerts


def retention(snap: dict, rows_by_creative: dict) -> list[dict]:
    """6.8: p25…p100 → tutma eğrisi; beklenen eğri = aynı format/süredeki kreatiflerin ortancası (yoksa kampanya ortancası).
    Kayıp sahneye olasılık cümlesiyle bağlanır; kesin neden yüklenmez."""
    plans = snap.get("edit_plans") or {}
    cr = {c["creative_key"]: c for c in snap.get("creatives", [])}
    curves = {}
    for k, rows in rows_by_creative.items():
        plays = _sum(rows, "video_3s") or _sum(rows, "impressions")
        if plays <= 0 or k not in cr:
            continue
        pts = [_sum(rows, p) / plays for p in ("p25", "p50", "p75", "p95", "p100")]
        if not any(pts):
            continue
        curves[k] = pts
    if len(curves) < 2:
        return []
    campaign_expected = [statistics.median(c[i] for c in curves.values()) for i in range(5)]

    def group(k):  # aynı format ve süre (saniyeye yuvarlanmış); süre yüzdelik noktaların saniyesini değiştirir
        c = cr[k]
        return (c.get("format"), round(float(c.get("duration_s") or 0)))
    out = []
    for k, pts in curves.items():
        peers = [v for o, v in curves.items() if group(o) == group(k)]
        # 2.0.0: beklenen eğri belgede yazdığı gibi önce aynı format/süredeki kreatiflerin ortancası (kendisi dahil en az 2); yoksa kampanya
        expected = [statistics.median(c[i] for c in peers) for i in range(5)] if len(peers) >= 2 else campaign_expected
        dev = [pts[i] - expected[i] for i in range(5)]
        i = min(range(5), key=lambda j: dev[j])
        if dev[i] > -0.05:
            continue
        c = cr[k]
        plan = plans.get(str(c.get("edit_plan_id"))) or plans.get(c.get("edit_plan_id")) or {}
        dur = float(c.get("duration_s") or plan.get("duration_s") or 15)
        frac = [0.25, 0.5, 0.75, 0.95, 1.0][i]
        t_end = dur * frac
        t_start = dur * ([0.0, 0.25, 0.5, 0.75, 0.95][i])
        scene = None
        for s in plan.get("scenes", []):
            if s["start_s"] <= (t_start + t_end) / 2 < s["start_s"] + s["dur_s"]:
                scene = s
        out.append({"creative": k, "interval_s": [round(t_start, 2), round(t_end, 2)], "deviation": round(dev[i], 4),
                    "scene": scene["id"] if scene else None, "role": scene["role"] if scene else None,
                    "statement": (f"{k} reklamında izleyenler {round(t_start,1)}. ile {round(t_end,1)}. saniyeler arasında beklenenden hızlı ayrılıyor olabilir"
                                  + (f" (sahne {scene['id']}, {scene['role']})" if scene else "")
                                  + ". Meta bunu yalnızca 5 noktada ölçtüğü için bu bir olasılıktır, kesin neden değildir.")})
    return out


def limit_alerts(snap: dict, all_rows: list[dict]) -> list[dict]:
    """6.3/6.10: onaylı reklam başı harcama sınırı ve kampanya toplam sınırı; sonuç sayısı 10'un altında ya da sıfır olsa da uyarır."""
    alerts = []
    cyc = snap["cycle"]
    rl = cyc.get("risk_limits_json") or {}
    if isinstance(rl, str):
        import json
        rl = json.loads(rl)
    per = (rl.get("per_ad") or {}).get("amount")
    mapping = rl.get("mapping") or {}
    by_ad = aggregate(all_rows, lambda r: r["meta_ad_id"])
    for ck, m in mapping.items():
        for ad in m.get("meta_ad_ids", []):
            sp = _sum(by_ad.get(ad, []), "spend")
            if per and sp >= float(per):
                res = _sum(by_ad.get(ad, []), "results")
                alerts.append({"kind": "risk_limit", "creative_key": ck, "meta_ad_id": ad, "spend": round(sp, 2), "limit": per, "results": res,
                               "msg": "bu reklam, onayladığın harcama sınırına ulaştı ya da geçti. Durdurmanı ya da sınırı yeniden ayarlamanı öneririm "
                                      "(bu, reklamın kaybettiği anlamına gelmez)"})
    bt = snap["campaign"].get("budget_total")
    if bt is not None:
        total = _sum(all_rows, "spend")
        daily = float(cyc.get("adset_budget_daily") or 0)
        remaining = float(bt) - total
        if remaining <= 0:
            alerts.append({"kind": "total_exceeded", "spend": round(total, 2), "budget_total": bt, "msg": "kampanyanın toplam harcama sınırı aşıldı"})
        elif daily and remaining < daily:
            alerts.append({"kind": "total_near", "remaining": round(remaining, 2), "msg": "kalan bütçe, yarınki kontrole kadar planlanan harcamaya yetmiyor"})
    return alerts


def scale_section(snap: dict, scale_rows: list[dict]) -> dict | None:
    """Ölçekleme katmanı raporu: test verisi değildir; yalnızca harcama, sıklık, sonuç ve yorgunluk (hüküm 'Meta'nın dağıtımı altında')."""
    layer = scale_layer_of(snap)
    if not layer:
        return None
    by_ck = aggregate(scale_rows, lambda r: r.get("creative_key") or r["meta_ad_id"])
    members = []
    for m in layer.get("members") or []:
        rows = sorted(by_ck.get(m["creative_key"], []), key=lambda r: r["date"])
        last7 = rows[-7:]
        sp, res = _sum(rows, "spend"), _sum(rows, "results")
        members.append({"creative_key": m["creative_key"], "meta_ad_id": m["meta_ad_id"], "post_id": m.get("post_id"),
                        "days": len(rows), "spend": round(sp, 2), "impressions": int(_sum(rows, "impressions")), "results": res,
                        "cost_per_result": round(sp / res, 2) if res else None,
                        "frequency_last7": round(statistics.mean([float(r.get("frequency") or 0) for r in last7]), 2) if last7 else None})
    fat = fatigue({f"{k} @ölçekleme": v for k, v in by_ck.items()})
    return {"campaign_meta_id": layer.get("campaign_meta_id"), "adset_id": layer.get("adset_id"), "status": layer.get("status", "active"),
            "daily_budget": layer.get("daily_budget"), "min_daily": layer.get("min_daily"), "learning_warning": layer.get("learning_warning"),
            "spend": round(_sum(scale_rows, "spend"), 2), "members": members, "fatigue": fat,
            "label": "bütçeyi Meta paylaştırıyor; deneme verisi değil",
            "rule": "Büyütülen reklamların verisi deneme sonuçlarına, başlangıç beklentisine ya da kalıcı kurallarımıza katılmaz (coach 6a)."}


def _days_left(snap: dict) -> int:
    cyc = snap["cycle"]
    start = (cyc.get("launched_at") or cyc.get("launch_at") or "")[:10]
    cut = (snap.get("data_cutoff") or "")[:10]
    try:
        end = dt.date.fromisoformat(start) + dt.timedelta(days=int(cyc.get("cycle_days") or 0))
        ref = dt.date.fromisoformat(cut) if cut else dt.date.fromisoformat(start)
        return max(0, (end - ref).days)
    except ValueError:
        return int(cyc.get("cycle_days") or 7)


def scale_candidates(dec: list[dict], snap: dict, structure: str | None, test_rows: list[dict], all_rows: list[dict]) -> list[dict]:
    """"Büyüt" hükmü alan her konsept için ölçekleme katmanına taşıma uygunluğu (coach 6a). Gönderi kimliği burada yoktur:
    skill salt okumayla okur; kimlik yoksa madde yazılmaz."""
    from admem.s_lead import target_for
    target, exact = target_for(snap["campaign"].get("result_type"), snap.get("economics"))
    layer = scale_layer_of(snap)
    active = bool(layer and layer.get("status", "active") == "active")
    cmap = concept_of(snap)
    out = []
    for d in dec:
        if d["decision"] != "büyüt":
            continue
        ads = sorted({(r.get("creative_key"), r["meta_ad_id"]) for r in test_rows if cmap.get(r.get("creative_key")) == d["concept"]})
        chk = BU.scale_check(structure=structure, cost_ok=True, target_cpa=target, economics_exact=exact,
                             proposed_daily=float(layer["daily_budget"]) if active else None,
                             budget_total=snap["campaign"].get("budget_total"), spend_to_date=_sum(all_rows, "spend"),
                             other_daily=float(snap["cycle"].get("adset_budget_daily") or 0), days_left=_days_left(snap))
        out.append({"concept": d["concept"], "layer_exists": active, "source_ads": [{"creative_key": k, "meta_ad_id": a} for k, a in ads],
                    **chk, "action": ("büyütme kampanyasındaki reklam setine, mevcut gönderiyi kullanarak ekle" if active else
                                       "iyi giden reklamlar için ayrı bir büyütme kampanyası aç ve bu reklamı mevcut gönderiyi kullanarak ekle")
                    if chk["eligible"] else "reklam şimdiki reklam setinde kalsın; setin günlük bütçesini en fazla %20 artır"})
    return out


# Huni teşhisi eşikleri (1.4.7; YEREL sezgisel değerler, Meta kuralı değil): konseptler arası ortancanın %80'i altı "zayıf" sayılır;
# reklam sonrası (sayfa/teklif) şüphesi için kampanyada en az 100 bağlantı tıklaması ve sıfır görünür satış.
WEAK_VS_MEDIAN = 0.8
PAGE_MIN_CLICKS = 100


def _overlaps(row: dict, days: list[str]) -> bool:
    if not days:
        return True
    return not (row.get("period_end", "") < days[0] or row.get("period_start", "") > days[-1])


STORE_CHANNELS = ("site", "shopier", "pazaryeri", "magaza")
PIXEL_CHANNELS = ("site", "shopier")  # Meta pikselinin görebildiği satış yerleri (pazaryeri ve fiziksel mağaza görünmez)
DM_TO_SALES = {"instagram_dm": "instagram_dm", "messenger": "messenger", "whatsapp": "whatsapp", "phone": "telefon",
               "web_chat": "diger", "email": "diger", "other": "diger"}


def _in_days(day, days: list) -> bool:
    return bool(day) and (not days or days[0] <= day <= days[-1])


def channel_summary(snap: dict, days: list) -> dict:
    """Satış ve talepler kanala göre, tek defter (1.4.7, 1.4.8). Öncelik (çift sayım yok): mağaza kanallarında içe aktarılan siparişler
    elle girişten önce gelir; mesaj kanallarında DM modülündeki satışlar (mağaza bağlantısıyla ödenmeyenler) elle girişten önce gelir.
    Öncelikli kaynağı olan kanalda çakışan elle girişler sayılmaz ve not edilir."""
    sales = defaultdict(lambda: {"units": 0, "revenue": 0.0, "source": set()})
    leads = defaultdict(int)
    excluded = []
    imported = defaultdict(lambda: {"orders": 0, "units": 0, "units_unknown": 0, "revenue": 0.0})
    by_day = defaultdict(lambda: {"units": 0, "revenue": 0.0})  # (kanal, gün) → öncelikli kaynaklardaki satış (elle girişle kıyas)
    # 2.10.3: farklı para birimindeki gelir toplanmaz (100 TRY + 100 USD "200" oluyordu). Esas para birimi ürününki; ürününki yoksa
    # kayıtlarda en sık görülen. Farklı para birimindeki satış ayrı listelenir, gelir ve maliyet hesabına girmez; kur dönüşümü yapılmaz.
    base = snap.get("currency")
    if not base:
        seen = Counter([o.get("currency") for o in snap.get("sales_orders") or [] if o.get("currency")] +
                       [t.get("currency") for t in (snap.get("dm") or {}).get("threads") or [] if t.get("currency")])
        base = seen.most_common(1)[0][0] if seen else None
    other_cur: dict = defaultdict(lambda: defaultdict(lambda: {"units": 0, "revenue": 0.0}))

    def foreign(ch, cur, units, revenue, day) -> bool:
        if not (base and cur and cur != base):
            return False
        if _in_days(day, days):
            b = other_cur[ch][cur]
            b["units"] += units
            b["revenue"] += revenue
        return True

    for o in snap.get("sales_orders") or []:
        if o["status"] == "paid" and foreign(o["channel"], o.get("currency"), int(o["units"] or 0) + int(o.get("units_unknown") or 0),
                                             float(o["amount"] or 0), o.get("date")):
            continue
        if o["status"] == "paid":
            d = by_day[(o["channel"], o.get("date"))]
            d["units"] += int(o["units"] or 0) + int(o.get("units_unknown") or 0)
            d["revenue"] += float(o["amount"] or 0)
        if not _in_days(o.get("date"), days):
            continue
        if o["status"] == "paid":
            b = imported[o["channel"]]
            b["orders"] += int(o["orders"] or 0)
            b["units"] += int(o["units"] or 0)
            b["units_unknown"] += int(o.get("units_unknown") or 0)
            b["revenue"] += float(o["amount"] or 0)
    for ch, b in imported.items():
        s = sales[ch]
        s["units"] += b["units"] + b["units_unknown"]  # adedi bilinmeyen sipariş en az 1 adet sayılır
        s["revenue"] += b["revenue"]
        s["source"].add("içe aktarma")
    dm = (snap.get("dm") or {}).get("threads") or []
    dm_won = defaultdict(lambda: {"units": 0, "revenue": 0.0})
    for t in dm:
        if t["status"] != "won" or t.get("paid_via") == "store_link":
            continue
        day = t.get("closed_date") or (t.get("closed_at") or "")[:10]  # markanın günü (koçluk kopyası verir)
        ch = DM_TO_SALES.get(t["channel"], "diger")
        if foreign(ch, t.get("currency"), int(t.get("quantity") or 1), float(t.get("won_amount") or 0), day):
            continue
        d = by_day[(ch, day)]
        d["units"] += int(t.get("quantity") or 1)
        d["revenue"] += float(t.get("won_amount") or 0)
        if _in_days(day, days):
            dm_won[ch]["units"] += int(t.get("quantity") or 1)
            dm_won[ch]["revenue"] += float(t.get("won_amount") or 0)
    for ch, b in dm_won.items():
        sales[ch]["units"] += b["units"]
        sales[ch]["revenue"] += b["revenue"]
        sales[ch]["source"].add("DM modülü")
    for r in snap.get("sales_manual") or []:
        if not _overlaps(r, days):
            continue
        ch = r.get("channel") or "belirtilmedi"
        if (r.get("kind") or "sale") == "lead":
            leads[ch] += int(r.get("units") or 1)
            continue
        # Mağaza kanalında dışa aktarım elle girişin dönemini tamamen kapsıyorsa dosya esastır (elle giriş sayılmaz). Kapsamıyorsa ve
        # mesaj kanallarında (DM kaydı eksik tutulabilir) ikisinden büyüğü sayılır: kaynakta olan satış iki kez sayılmaz, kaynağa girmemiş
        # satış kaybolmaz; çakışma rapora yazılır.
        ps, pe = r.get("period_start"), r.get("period_end") or r.get("period_start")
        src_u = sum(v["units"] for (c, d), v in by_day.items() if c == ch and d and ps <= d <= pe)
        src_r = sum(v["revenue"] for (c, d), v in by_day.items() if c == ch and d and ps <= d <= pe)
        mu, mr = int(r.get("units") or 0), float(r.get("revenue") or 0)
        full = any(im.get("channel") == ch and im["from"] <= ps and pe <= im["to"] for im in snap.get("sales_imports") or [])
        add_u, add_r = (0, 0.0) if full else (max(0, mu - src_u), max(0.0, mr - src_r))
        if full or src_u or src_r:
            why = ("mağaza dışa aktarımı bu dönemi kapsıyor; dosya esas alındı, elle giriş sayılmadı" if full else
                   "aynı kanal ve dönem içe aktarılan siparişlerde ya da DM modülünde var; çift sayılmadı" if not (add_u or add_r) else
                   "kaynakta olandan fazlası eklendi (ikisinden büyüğü); kaynak dönemi tam kapsamıyor, kullanıcıyla kontrol edin")
            excluded.append({"channel": ch, "period": [ps, pe], "units": mu, "source_units": src_u, "added_units": add_u, "why": why})
        if add_u or add_r:
            sales[ch]["units"] += add_u
            sales[ch]["revenue"] += add_r
            sales[ch]["source"].add("elle")
    return {"sales": {k: {"units": v["units"], "revenue": round(v["revenue"], 2), "source": sorted(v["source"])}
                      for k, v in sorted(sales.items())},
            "leads": dict(sorted(leads.items())),
            "imported": {k: {**v, "revenue": round(v["revenue"], 2)} for k, v in imported.items()},
            "excluded_manual": excluded,
            "currency": base,
            "other_currency": {ch: {cur: {"units": v["units"], "revenue": round(v["revenue"], 2)} for cur, v in sorted(m.items())}
                               for ch, m in sorted(other_cur.items())},
            "note": ("Farklı para birimindeki satışlar ayrı yazıldı; gelire ve maliyet hesabına eklenmedi. " if other_cur else "") +
                    "Tek satış defteri: reklamın yarattığı satış sayılmaz, kreatiflere dağıtılmaz. DM/WhatsApp/kurumsal Meta'da görünmez; "
                    "mağaza bağlantısıyla ödenen DM satışı mağaza siparişindedir. Kurumsal fırsat yalnızca site satışına bakılarak "
                    "başarısız sayılmaz."}


def ab_section(snap: dict, kpost: dict, structure: str | None) -> dict | None:
    """Meta A/B testi (1.5.0): Meta kitleyi hücrelere rastgele böler; hücre = konsept. Sonuç oranı (sonuç/harcama) için zayıf
    Gamma önseliyle her hücrenin en düşük sonuç maliyetine sahip olma olasılığı; Meta'nın okunan sonucu (snapshot extra.ab_test,
    ads_experiment_abtest_get_test) ayrıca yazılır ve uyuşup uyuşmadığı belirtilir. Hüküm dilinde 'Meta'nın dağıtımı altında' yoktur."""
    if structure != "ab_test":
        return None
    import numpy as np
    ev = (snap.get("cycle") or {}).get("structure_evidence_json") or {}
    if isinstance(ev, str):
        try:
            ev = json.loads(ev)
        except ValueError:
            ev = {}
    study_cells = set(((ev or {}).get("study_read") or {}).get("cells") or [])
    cells = {k: v["totals"] for k, v in kpost.items() if v["totals"].get("spend") and k != UNMAPPED
             and (not study_cells or k in study_cells)}
    out = {"cells": {}, "meta_read": (snap.get("extra") or {}).get("ab_test"),
           "rule": "Her grupta en az 30 sonuç olmalı (kendi kuralımız); daha azsa sonuç yalnızca bir eğilim olarak okunur."}
    if len(cells) < 2:
        out["note"] = "iki hücreden az harcama verisi: karşılaştırma yok"
        return out
    # 2.10.13: bir hücrede sonuç ölçülmemişse (piksel kesintisi, eksik sütun) ya da ölçülen günler harcamanın COST_MIN_COVERAGE'ını
    # kapsamıyorsa sıralama ve olasılık verilmez. Önceden ölçülmeyen sonuç 0 sayılıyor, öteki hücre "%100 en ucuz" çıkıyordu.
    def measured(c: dict) -> tuple[float, float] | None:
        if "results_measured" in c:
            if c["results_measured"] is None or (c.get("results_coverage") or 0) < COST_MIN_COVERAGE:
                return None
            return float(c["results_measured"]), float(c["spend_measured"])
        return (float(c["results"]), float(c["spend"])) if c.get("results") is not None else None
    m = {k: measured(c) for k, c in cells.items()}
    unmeasured = sorted(k for k, v in m.items() if v is None)
    if unmeasured:
        for k, c in cells.items():
            out["cells"][k] = {"spend": round(c["spend"], 2), "results": int(m[k][0]) if m[k] else None,
                               "cost_per_result": round(m[k][1] / m[k][0], 2) if m[k] and m[k][0] else None,
                               "p_lowest_cost": None, "threshold_met": False, "measured": m[k] is not None}
        out["note"] = ("sonuç şu hücrelerde ölçülmedi ya da harcamanın çoğunda ölçülmedi: " + ", ".join(unmeasured)
                       + ". Karşılaştırma yapılmaz, önde olan hücre söylenmez; ölçüm düzelince yeniden bakılır")
        out["gated"] = "measurement_coverage"
        return out
    cells = {k: {**c, "results": m[k][0], "spend": m[k][1]} for k, c in cells.items()}
    total_spend = sum(c["spend"] for c in cells.values())
    total_res = sum(c["results"] or 0 for c in cells.values())
    unit = (total_spend / total_res) if total_res else (total_spend / max(1, len(cells)))
    rng = np.random.default_rng(1729)
    draws = {k: rng.gamma(0.5 + float(c["results"] or 0), 1.0 / (0.5 + c["spend"] / unit), size=20000) for k, c in cells.items()}
    stack = np.vstack(list(draws.values()))
    best = np.argmax(stack, axis=0)  # en yüksek sonuç oranı = en düşük sonuç maliyeti
    for i, (k, c) in enumerate(cells.items()):
        res = float(c["results"] or 0)
        out["cells"][k] = {"spend": round(c["spend"], 2), "results": int(res), "cost_per_result": round(c["spend"] / res, 2) if res else None,
                           "p_lowest_cost": round(float(np.mean(best == i)), 4), "threshold_met": res >= 30}
    if not total_res:
        out["note"] = "hiçbir hücrede sonuç yok: önde olan hücre söylenmez"
        return out
    lead = max(out["cells"], key=lambda k: out["cells"][k]["p_lowest_cost"])
    out["leader"] = lead
    mr = out["meta_read"] or {}
    winner = mr.get("winner_concept")
    if winner:
        out["agrees_with_meta"] = winner == lead
        if winner != lead:
            out["disagreement_note"] = ("Meta'nın kazananı ile bu hesabın önde gördüğü hücre farklı: Meta kendi güven ölçüsünü kullanır; karar "
                                        "Meta'nın sonucu ve hücre başına sonuç sayısı birlikte okunarak verilir.")
    return out


LEAD_COVERAGE_MIN = 0.8  # yerel: büyütme kapısı için aday sonrası kaydın test penceresini kapsama oranı


def lead_section(snap: dict, test_rows: list[dict], days: list | None = None) -> dict | None:
    """Müşteri adayı kampanyası (1.5.0): aday maliyeti Meta'dan (sonuç), aday sonrası huni kullanıcı kaydından. Ucuz aday iyi aday
    değildir: nitelikli aday ve satış başına maliyet, gözlenen dönüş oranı ile varsayılan oran kıyaslanır."""
    if snap["campaign"].get("result_type") != "lead":
        return None
    from admem.s_lead import lead_funnel
    spend, results = _sum(test_rows, "spend"), _sum(test_rows, "results")
    allr = snap.get("lead_outcomes") or []
    if days:  # yalnızca test penceresinin İÇİNDEKİ dönemler (harcama da pencereden): taşan dönem maliyeti küçük gösterirdi
        rows = [r for r in allr if days[0] <= r["period_start"] and r["period_end"] <= days[-1]]
        partial = [r for r in allr if _overlaps(r, days) and r not in rows]
    else:
        rows, partial = list(allr), []
    # kayıtların kapsadığı günler: aday sonrası maliyetler ve Meta ↔ kayıt kıyası yalnızca bu günlerin harcaması/adayıyla
    covered = set()
    for r in rows:
        d0, d1 = dt.date.fromisoformat(r["period_start"]), dt.date.fromisoformat(r["period_end"])
        covered |= {(d0 + dt.timedelta(days=i)).isoformat() for i in range((d1 - d0).days + 1)}
    cov_rows = [x for x in test_rows if x.get("date") in covered]
    cov_spend, cov_leads = _sum(cov_rows, "spend"), _sum(cov_rows, "results")
    window = len(days) if days else len(covered)
    coverage = round(len(covered & set(days or covered)) / window, 3) if window else 0.0
    out = {"method": snap["campaign"].get("lead_method"), "spend": round(spend, 2), "meta_leads": int(results),
           "cost_per_lead": round(spend / results, 2) if results else None, "outcome_coverage": coverage,
           "covered_spend": round(cov_spend, 2), **lead_funnel(rows, cov_leads if rows else None)}
    t = out["totals"]
    for k, label in (("qualified", "cost_per_qualified"), ("won", "cost_per_won")):
        if t.get(k):
            out[label] = round(cov_spend / t[k], 2) if cov_spend else None
    if rows and coverage < LEAD_COVERAGE_MIN:
        out["coverage_note"] = (f"Aday sonrası kayıt test penceresinin %{coverage * 100:.0f}'ini kapsıyor (< %{LEAD_COVERAGE_MIN * 100:.0f}): "
                                "maliyetler yalnızca kapsanan günlerden; büyütme için pencerenin tamamı girilmeli.")
    if t.get("leads", 0) >= 3 and t.get("won") is not None:
        p = B.rate_posterior("ctr_link", t["won"], t["leads"], (1.0, 1.0), None)
        if p:
            out["close_rate_interval"] = {"mean": round(p.mean, 4), "lo": p.lo, "hi": p.hi,
                                          "note": "Beta(1,1) önseliyle %90 aralık; adaylar bağımsız varsayılır"}
    eco = snap.get("economics") or {}
    assumed = eco.get("lead_close_rate")
    if assumed is not None and out.get("close_rate_interval"):
        iv = out["close_rate_interval"]
        if not iv["lo"] <= float(assumed) <= iv["hi"]:
            out["close_rate_check"] = (f"varsayılan dönüş oranı {float(assumed):.0%}, gözlenen %90 aralık {iv['lo']:.0%}–{iv['hi']:.0%}: hedef aday "
                                       "maliyeti yeniden hesaplanmalı (ürün ekonomisinde lead_close_rate)")
    if partial:
        out["partial_periods"] = [[r["period_start"], r["period_end"]] for r in partial]
        out["partial_note"] = ("Test penceresini aşan aday sonrası dönemler maliyet hesabına katılmadı (harcama yalnızca penceredendir): "
                               "kayıtları haftalık ve test haftasıyla aynı günlere girin.")
    if not rows:
        out["note"] = ("Test penceresinde aday sonrası kayıt yok: ucuz aday satış demek değildir; büyütme önerilmez. Haftalık olarak "
                       "adayların kaçına ulaşıldığı, kaçının nitelikli olduğu ve kaçının satışa döndüğü lead_outcome_set ile girilmeli.")
    return out


def dm_section(snap: dict, days: list) -> dict | None:
    """Mesajla satış hunisi test penceresinde (1.4.8). Toplamlar markanın; kampanya bağı yalnızca kanıtlı konuşmalarda."""
    dm = snap.get("dm") or {}
    threads = [t for t in dm.get("threads") or [] if _in_days(t.get("opened_date") or t["opened_at"][:10], days)]
    daily = [d for d in dm.get("daily") or [] if _in_days(d["date"], days)]
    if not threads and not daily:
        return None
    from admem.s_dm import dm_funnel
    out = dm_funnel(threads, daily, snap["campaign"]["id"])
    tot = out["totals"]
    if tot["conversations"] >= 3:
        p = B.rate_posterior("ctr_link", tot["won"], tot["conversations"], (1.0, 1.0), None)
        if p:
            out["won_rate_interval"] = {"mean": round(p.mean, 4), "lo": p.lo, "hi": p.hi,
                                        "note": "Beta(1,1) önseliyle %90 aralık; konuşmalar bağımsız varsayılır"}
    return out


def store_vs_meta(snap: dict, test_rows: list, chan: dict) -> dict | None:
    """Meta'nın reklama atfettiği satın alma ile mağazanın ödenmiş siparişleri (1.4.8). Mağaza toplamı organik ve diğer kaynakları da
    içerir; Meta sayısının mağazadan belirgin fazla olması piksel/olay sorununa işarettir, az olması tek başına sorun değildir."""
    imported = chan.get("imported") or {}
    store_orders = sum(v["orders"] for ch, v in imported.items() if ch in PIXEL_CHANNELS)  # pazaryeri/mağaza pikselde görünmez
    if not store_orders:
        return None
    meta = _sum(test_rows, "purchases")
    if meta > store_orders * 1.1 and meta - store_orders >= 3:
        verdict = "meta_fazla"
        msg = (f"Meta {int(meta)} satın alma sayıyor, mağazada ise {store_orders} ödenmiş sipariş var. Bir satış iki kez sayılıyor olabilir ya da "
               "deneme ve iade siparişleri karışmış olabilir; satışları Meta'ya bildiren bağlantının (piksel) kontrol edilmesi gerekir.")
    elif meta == 0:
        verdict = "meta_gormuyor"
        msg = (f"Mağazada {store_orders} ödenmiş sipariş var ama Meta bunların hiçbirini reklama bağlamıyor. Ya satışları Meta'ya bildiren "
               "bağlantı (piksel) eksik ya da satışlar reklamdan gelmiyor; bağlantıyı birlikte kontrol edelim.")
    else:
        verdict = "uyumlu"
        msg = (f"Meta {int(meta)} satışı reklama bağlıyor, mağazada {store_orders} ödenmiş sipariş var. Bu uyumlu: mağazadaki toplam, reklam "
               "dışından gelen satışları da içerir.")
    return {"verdict": verdict, "meta_purchases": int(meta), "store_paid_orders": store_orders, "msg": msg}

def funnel_diagnosis(kpost: dict, test_rows: list[dict], chan: dict) -> dict:
    """"Reklam mı zayıftı, teklif mi, sayfa mı?" (1.4.7). Konseptler arası göreli karşılaştırma + kampanya düzeyinde tıklama→satış.
    Çıktı hipotezdir, kesin neden değildir; eşik altı veri değerlendirilmez."""
    kpost = {k: v for k, v in kpost.items() if k != UNMAPPED}  # eşlenmemiş reklamlar konsept kıyasına girmez (2.0.0)

    def mean(k, m):
        r = kpost[k]["rates"].get(m)
        return r["mean"] if r and r.get("threshold_met") else None
    hooks = {k: mean(k, "hook_rate") for k in kpost}
    ctrs = {k: mean(k, "ctr_link") for k in kpost}
    hm = statistics.median([v for v in hooks.values() if v is not None]) if any(v is not None for v in hooks.values()) else None
    cm = statistics.median([v for v in ctrs.values() if v is not None]) if any(v is not None for v in ctrs.values()) else None
    per = []
    for k in sorted(kpost):
        notes = []
        if hooks[k] is None:
            notes.append("açılışı yorumlamak için veri yetersiz (1.000 gösterimden az)")
        elif hm and len([v for v in hooks.values() if v is not None]) >= 2 and hooks[k] < hm * WEAK_VS_MEDIAN:
            notes.append("videonun açılışı (ilk 2 saniye) diğer fikirlerden zayıf; sorun büyük olasılıkla reklamın açılışında")
        if ctrs[k] is None:
            notes.append("tıklamayı yorumlamak için veri yetersiz (3.000 gösterimden az)")
        elif cm and len([v for v in ctrs.values() if v is not None]) >= 2 and ctrs[k] < cm * WEAK_VS_MEDIAN:
            notes.append("tıklama oranı diğer fikirlerden düşük; teklife, fiyatın gösterilişine ya da videonun sonundaki çağrıya bakmak gerekir")
        per.append({"concept": k, "notes": notes or ["açılış ve tıklama diğer fikirlerle benzer ya da daha iyi"]})
    clicks = _sum(test_rows, "link_clicks")
    pixel_purchases = _sum(test_rows, "purchases")
    web_units = sum(v["units"] for ch, v in chan["sales"].items() if ch in PIXEL_CHANNELS + ("belirtilmedi",))
    # Mağaza kaydı varsa o esastır (piksel aynı satışları sayar; toplanırsa çift sayılır); yoksa pikselin saydığı.
    sales_seen = web_units if web_units else pixel_purchases
    if clicks >= PAGE_MIN_CLICKS and sales_seen == 0:
        after = {"verdict": "reklam_sonrasi_supheli",
                 "msg": f"Reklamlara {int(clicks)} kez tıklandı ama sitede görünen bir satış yok. Sorun reklamdan sonra olabilir: satış sayfası, "
                        "fiyat, kargo, güven ya da teklif. Bu yüzden bu turdan 'video kötüydü' sonucunu çıkarmıyoruz; önce sayfaya ve teklife bakalım."}
    elif clicks >= PAGE_MIN_CLICKS:
        after = {"verdict": "olculdu", "cvr": round(sales_seen / clicks, 4),
                 "msg": f"Tıklayanların yaklaşık %{sales_seen / clicks * 100:.2f}'i satın aldı ({int(clicks)} tıklamadan {int(sales_seen)} satış; "
                        "elle girdiğin satışlar dahil, bu satışların reklamdan geldiğini varsayıyoruz)."}
    else:
        after = {"verdict": "veri_yetersiz", "msg": f"Satış sayfası ve teklif hakkında yorum yapmak için tıklama az ({int(clicks)} tıklama; en az {PAGE_MIN_CLICKS} gerekir)."}
    return {"per_concept": per, "after_click": after, "leads": chan["leads"],
            "rule": ("Bu karşılaştırma kendi kuralımızdır: bir fikir diğerlerinin ortasındaki değerin %80'inin altındaysa zayıf sayılır; sayfa "
                     "yorumu için en az 100 tıklama gerekir. Bu bir tahmindir, kesin neden değildir.")}


# Tıklamadan sonra adım adım (2.4.0). Adımlar her ürün ve satış yeri için ORTAKTIR (Meta'nın standart olayları); platforma özel aşama
# eklenmez. Platform yalnızca hangi olayın geldiğini belirler: gelmeyen olay "okunamadı" kalır, sıfır sayılmaz. Her adım bir önceki
# adıma bölünür; önceki adım okunamadıysa en yakın okunan adıma bölünür ve geçmişle kıyaslanmaz (tanım farklıdır). 2.10.2: pay ve payda
# yalnızca ikisinin birden ölçüldüğü satırlardan toplanır; olay paydanın yarısından azında ölçüldüyse oran hesaplanmaz (paired_totals).
FUNNEL_STEPS = (
    ("step_landing", "landing_page_views", "link_clicks", "Sayfaya ulaşma",
     "tıklayan sayfaya ulaşmadan çıkıyor: sayfanın açılış hızı, bağlantı/yönlendirme, mobil uyum"),
    ("step_view", "view_content", "landing_page_views", "Ürünü görme",
     "sayfa açıldı ama ürün görüntülenmedi: ilk ekran, reklamdaki ürünün sayfada hemen görünmesi"),
    ("step_cart", "add_to_cart", "view_content", "Sepete ekleme",
     "ürünü gördü, sepete eklemedi: fiyat, ürün görselleri ve çeşitler, ölçü/beden bilgisi, yorumlar, stok"),
    ("step_checkout", "initiate_checkout", "add_to_cart", "Ödemeye geçme",
     "sepete ekledi, ödemeye geçmedi: kargo ücreti/süresi sepette mi ortaya çıkıyor, üyelik zorunluluğu, ek masraf"),
    ("step_purchase", "purchases", "initiate_checkout", "Ödemeyi tamamlama",
     "ödemeyi başlattı, tamamlamadı: ödeme seçenekleri (taksit, kapıda ödeme), güven, ödeme hatası/3D Secure, form uzunluğu"),
)
STEP_LABELS = {"link_clicks": "bağlantı tıklaması", **{num: lbl.lower() for _, num, _, lbl, _ in FUNNEL_STEPS}}


def history_priors(snap: dict) -> dict:
    """Yalnızca geçmişten türetilmiş önseller (Beta(1,1) bir "geçmiş ortalama" değildir; darboğaz kıyası ona yapılmaz)."""
    out = {}
    for p in (snap.get("priors") or {}).get("priors", []) or []:
        if p.get("source") == "history":
            out[p["metric"]] = (float(p["a"]), float(p["b"]))
    return out


def funnel_steps(test_rows: list[dict]) -> dict | None:
    """Kampanya düzeyinde tıklama → sayfa → ürün → sepet → ödeme → satış. Sayım Meta'nın saydığı olaylardır (aynı kaynak, aynı atıf);
    mağaza kaydı "Tıklamadan sonrası" satırında ayrıca okunur. Tıklama yoksa tablo yoktur."""
    clicks = _sum(test_rows, "link_clicks")
    if not clicks:
        return None

    def tot(col):
        vals = [r.get(col) for r in test_rows if r.get(col) is not None]
        return sum(float(v) for v in vals) if vals else None
    counts = {"link_clicks": clicks}
    steps = []
    for metric, num, den, label, cause in FUNNEL_STEPS:
        counts[num] = tot(num)
        base = den if counts.get(den) is not None else next(
            (c for c in reversed(list(counts)[:-1]) if counts[c] is not None), "link_clicks")
        n, d, cov = paired_totals(test_rows, num, base) if counts[num] is not None else (None, counts[base], None)
        st = {"step": metric, "label": label, "event": num, "count": n, "denominator": base, "denominator_count": d,
              "denominator_label": STEP_LABELS[base], "canonical": base == den, "cause": cause, "coverage": cov}
        if n is None:
            st.update(status="okunamadi", msg=f"{label}: olay gelmiyor (piksel bu olayı göndermiyor ya da satış Meta'nın göremediği yerde)")
        elif cov is not None and cov < PAIRED_MIN_COVERAGE:
            st.update(status="veri_yetersiz", msg=f"{label}: bu olay {STEP_LABELS[base]} sayısının yalnızca %{cov * 100:.0f}'inde ölçüldü; "
                                                  "oran hesaplanmaz (olay bazı reklamlarda ya da günlerde gelmiyor)")
        elif n > d:
            st.update(status="ic_ice_degil", msg=f"{label}: {int(n)} > {int(d)} {STEP_LABELS[base]}; adımlar iç içe değil "
                                                 "(atıf penceresi, adım atlayan ödeme akışı ya da olay kurulumu): oran hesaplanmaz")
        elif not d:
            st.update(status="veri_yetersiz", msg=f"{label}: payda ({STEP_LABELS[base]}) sıfır")
        else:
            post = B.rate_posterior(metric, n, d)
            st.update(status="olculdu" if post.threshold_met else "veri_yetersiz", rate=round(n / d, 4), lo=round(post.lo, 4),
                      hi=round(post.hi, 4))
        steps.append(st)
    if all(s["status"] == "okunamadi" for s in steps):
        return {"steps": steps, "bottleneck": None, "all_unread": True,
                "msg": "Meta tıklamadan sonrasını görmüyor (piksel yok ya da satış pazaryerinde/DM'de): sepet ve satış adımları satıcının "
                       "kendi panelinden okunur."}
    return {"steps": steps, "bottleneck": None, "all_unread": False}


def mark_bottleneck(fs: dict | None, hist: dict) -> None:
    """Darboğaz: yeterli paydası olan ve aralığının ÜST ucu bile markanın geçmiş ortalamasının altında kalan adım. Birden çoksa geçmişe
    göre en çok gerileyen. Geçmiş yoksa işaretlenmez: adımların doğal oranları farklıdır (ödeme tamamlama sayfaya ulaşmadan hep düşüktür),
    ham oranlar birbiriyle kıyaslanamaz."""
    if not fs or fs["all_unread"]:
        return
    worst = None
    for s in fs["steps"]:
        pr = hist.get(s["step"])
        if s["status"] != "olculdu" or not s["canonical"] or not pr:
            continue
        mean = pr[0] / (pr[0] + pr[1])
        s["history_mean"] = round(mean, 4)
        if s["hi"] < mean:
            s["weak"] = True
            if worst is None or s["hi"] / mean < worst["hi"] / worst["history_mean"]:
                worst = s
    if worst:
        fs["bottleneck"] = worst["step"]
        fs["msg"] = (f"En çok gerileyen adım: {worst['label']} (%{worst['rate'] * 100:.1f}; geçmiş ortalama %{worst['history_mean'] * 100:.1f}). "
                     f"Olası neden (hipotez): {worst['cause']}.")
    elif any("history_mean" in s for s in fs["steps"]):
        fs["msg"] = "Ölçülen adımların hiçbiri markanın geçmiş ortalamasının belirgin altında değil."
    else:
        fs["msg"] = ("Adımlar listelendi; markanın bu adımlar için geçmişi olmadığından darboğaz işaretlenmedi (ham oranlar adımlar arasında "
                     "kıyaslanmaz).")


def metric_basis(snap: dict, cost: dict, test_rows: list[dict]) -> dict:
    """Hangi metrikle karar verildiği (1.4.7): olasılıklar ve kararlar raporda metrik adıyla yazılır."""
    purchases = _sum(test_rows, "purchases")
    cost_ok = [k for k, v in cost.items() if v.get("threshold_met")]
    if snap["campaign"].get("result_type") == "lead":  # aday kampanyası: sonuç adaydır, satış aday sonrası kayıttan (1.5.0)
        leads = _sum(test_rows, "results")
        return {"superiority": "hook oranı (3 sn izlenme / gösterim): konseptin TÜM konseptlerin en iyisi olma olasılığı; aday değil, dikkat ölçüsü",
                "decision": ("aday maliyeti (≥ 10 aday olan konseptlerde: " + ", ".join(sorted(cost_ok)) + ")") if cost_ok
                            else "üst huni (hook ve bağlantı CTR'si): aday maliyeti için yeterli aday yok",
                "meta_sees_sales": purchases > 0, "meta_leads": int(leads),
                "note": (f"Meta bu turda {int(leads)} aday saydı; satış aday sonrası kayıttan okunur (lead_outcomes)." if leads else
                         "Meta bu turda aday saymadı: aday maliyetine dayalı hüküm verilmez.")}
    return {"superiority": "hook oranı (3 sn izlenme / gösterim): konseptin TÜM konseptlerin en iyisi olma olasılığı; satış değil, dikkat ölçüsü",
            "decision": ("sonuç maliyeti (≥ 10 sonuç olan konseptlerde: " + ", ".join(sorted(cost_ok)) + ")") if cost_ok
                        else "üst huni (hook ve bağlantı CTR'si): sonuç maliyeti için yeterli sonuç yok",
            "meta_sees_sales": purchases > 0,
            "note": ("Meta bu turda satış olayı gördü." if purchases > 0 else
                     "Meta bu turda satış olayı görmedi (piksel/yükleme yok ya da satış yok): satışa dayalı hüküm verilmez.")}


def enhancement_scope(snap: dict, cmap: dict) -> dict:
    """2.3.0: yayında açık kalan Advantage+ kreatif iyileştirmeleri hangi konseptleri etkiliyor (creative_keys yoksa hepsini)."""
    e = (snap.get("cycle") or {}).get("enhancements_json")
    if not isinstance(e, dict):  # 2.3.0 öncesi tur: kayıt yok
        return {"recorded": False, "checked": None, "on": [], "all": False, "concepts": []}
    on = e.get("on") or []
    every = any(not i.get("creative_keys") for i in on)
    concepts = sorted({cmap.get(k) or UNMAPPED for i in on for k in (i.get("creative_keys") or [])})
    return {"recorded": True, "checked": bool(e.get("checked")), "on": on, "all": every, "concepts": concepts}


def decisions(concepts: dict, dist: dict, snap: dict, structure: str | None, cost: dict, enh: dict | None = None) -> list[dict]:
    """tut / büyüt / kapat / yenile — gerekçeli; eşik altı → yön; aç kalan konsept kaybeden sayılmaz; 'kapat' performans gerekçesiyle
    yalnızca eşik geçilmiş ve Meta harcama veriyorsa; büyütme için yeterli sonuç ve doğrulanmış ekonomi gerekir."""
    out = []
    from admem.s_lead import target_for
    # 2.0.0: doğrulanmış ekonomi sonuç türüne göre (satış: hedef CPA, aday: hedef aday maliyeti). Önceden aday kampanyası da satış
    # ekonomisinin durumuna bakıyordu: aday ekonomisi doğrulanmış olsa da büyütme engelleniyor ya da tersine açılıyordu.
    eco_ok = target_for(snap["campaign"].get("result_type"), snap.get("economics"))[1]
    for k, c in concepts.items():
        if k == UNMAPPED:
            out.append({"concept": k, "decision": "tut", "label": "eşlenmemiş", "carry_over": False,
                        "why": "reklamın adı kayıtlarımızla eşleşmedi; hangi fikre ait olduğunu bilmediğimiz için yorum yapmıyoruz (Veri yeterliliği bölümüne bak)"})
            continue
        hook = c["rates"].get("hook_rate")
        ctr = c["rates"].get("ctr_link")
        d = dist.get(k, {})
        co = cost.get(k, {})
        label = B.verdict_language(bool(hook and hook["threshold_met"]), structure,
                                   bool(enh and (enh["all"] or k in enh["concepts"])))
        if d.get("starved") and structure in ("bootstrap", None, "unverified"):
            out.append({"concept": k, "decision": "tut", "label": "yetersiz veri", "carry_over": True,
                        "why": "Meta bu fikre bütçenin %10'undan azını verdi; bu yüzden kaybeden sayılmaz. Bir sonraki denemede öncelikli aday: "
                               "hazır reklam yeni turun adıyla yeniden dosya olarak hazırlanır, yeniden çekim ya da yeni video gerekmez"})
            continue
        if co.get("threshold_met") and co.get("p_below_target", 0) >= 0.9 and eco_ok:
            out.append({"concept": k, "decision": "büyüt", "label": label, "why": f"yeterli sonuç var; bir sonucun hedef maliyetin altında kalma olasılığı %{co['p_below_target'] * 100:.0f}",
                        "ads_manager": "reklam setinin günlük bütçesini en fazla %20 artır; bu fikrin yeni sürümlerini bir sonraki denemeye ekle"})
        elif co.get("threshold_met") and co.get("p_below_target", 1) <= 0.1 and d.get("share", 0) >= 0.1:
            out.append({"concept": k, "decision": "kapat", "label": label, "why": f"yeterli sonuç var; bir sonucun hedef maliyetin altında kalma olasılığı yalnızca %{co['p_below_target'] * 100:.0f} ve Meta bu fikre bütçe veriyor",
                        "ads_manager": "bu fikrin reklamlarını durdur"})
        else:
            out.append({"concept": k, "decision": "tut", "label": label,
                        "why": "veri henüz yetmiyor ya da sonuç belirsiz; kazanan ya da kaybeden diyemeyiz" if not (hook and hook["threshold_met"])
                        else "veri yeterli ama fikirler arasında belirgin bir fark yok"})
    return out


def funnel_stage_guard(dec: list[dict], smap: dict, kpost: dict, priors: dict) -> None:
    """Huni turu (1.9.0): TOFU/MOFU mesajı yalnızca satış maliyetiyle kapatılmaz. Kendi aşama metriği de zayıfsa (aralığın üst ucu
    geçmiş ortalamanın altında) "kapat" korunur; değilse "tut" olur."""
    own = {"tofu": "hook_rate", "mofu": "ctr_link"}
    STAGE_TR = {"tofu": "ürünü ilk kez görenlere", "mofu": "ürünü tanıyanlara"}
    STAGE_METRIC_TR = {"hook_rate": "açılışı izleme oranı", "ctr_link": "bağlantıya tıklama oranı"}
    for d in dec:
        st = smap.get(d["concept"])
        if d["decision"] != "kapat" or st not in own:
            continue
        m = own[st]
        r = (kpost.get(d["concept"], {}).get("rates") or {}).get(m)
        pr = priors.get(m)
        if r and r.get("threshold_met") and pr and r["hi"] < pr[0] / (pr[0] + pr[1]):
            d["why"] += f"; bu fikrin kendi aşamasındaki ölçüsü ({STAGE_METRIC_TR[m]}) de geçmiş ortalamanın altında (en iyimser tahmin %{r['hi'] * 100:.2f})"
            continue
        d.update(decision="tut", label="huni turu", ads_manager=None, gated="funnel_stage",
                 why=d["why"] + f"; ancak bu reklam {STAGE_TR[st]} sesleniyor, yani satın almadan önceki bir ana: yalnızca satış maliyetine "
                                f"bakarak durdurulmaz; kendi ölçüsü ({STAGE_METRIC_TR[m]}) zayıf değil ya da karşılaştıracak geçmiş yok")


APPLIED_PARAMS = {"seed": B.SEED, "draws": B.DRAWS, "interval": B.INTERVAL}


def check_params(snap: dict) -> None:
    """2.10.3: kayda yazılan ayar hesapta gerçekten kullanılandır. Hesap sabit tohum, örnek sayısı ve %90 aralıkla çalışır; anlık
    görüntüde farklı bir değer yazılıysa hesap yapılmaz (önceden yazılan değer görmezden gelinip sabit değerle hesaplanıyordu)."""
    p = snap.get("params") or {}
    bad = [f"{k}={p[k]!r} (hesap {v!r} kullanır)" for k, v in APPLIED_PARAMS.items() if k in p and p[k] != v]
    if bad:
        raise SystemExit("anlık görüntüdeki ayar bu sürümde uygulanmıyor: " + ", ".join(bad)
                         + ". Ayarı değiştirmeden yeni bir decision_input_snapshot alın.")


def analyze(snap_path: str) -> dict:
    snap = read_json(snap_path)
    check_params(snap)
    main_rows, scale_rows = scale_split(snap)
    parts = split_rows(snap, main_rows)
    cmap = concept_of(snap)
    rmap = role_of(snap)
    priors = priors_for(snap)
    cyc = snap["cycle"]
    structure = cyc.get("structure_detected")
    test_rows = parts["test"]
    by_creative = aggregate(test_rows, lambda r: r.get("creative_key") or f"(eşlenmemiş) {r['meta_ad_id']}")
    by_concept = aggregate(test_rows, lambda r: cmap.get(r.get("creative_key")) or UNMAPPED)
    by_role = aggregate(test_rows, lambda r: rmap.get(r.get("creative_key")) or "(rolsüz)")
    cpost = posteriors(by_creative, priors)
    kpost = posteriors(by_concept, priors)
    rpost = posteriors(by_role, priors)
    # eşlenmemiş reklamlar bir konsept değildir: üstünlük karşılaştırmasına ve tahmin kaydına girmez (2.0.0)
    hook_posts = {k: B.RatePosterior(**v["rates"]["hook_rate"]) for k, v in kpost.items() if v["rates"].get("hook_rate") and k != UNMAPPED}
    hist_mean = None
    if "hook_rate" in priors:
        a, b = priors["hook_rate"]
        hist_mean = a / (a + b)
    sup = B.superiority(hook_posts, hist_mean)
    from admem.s_lead import target_for
    target, verified = target_for(snap["campaign"].get("result_type"), snap.get("economics"))
    cost = {k: cost_measured(by_concept[k], target, verified) for k in kpost}

    dist = spend_distribution(by_concept)
    all_rows = snap["rows"]
    rows_main_by_creative = aggregate(main_rows, lambda r: r.get("creative_key") or r["meta_ad_id"])
    fat = fatigue(rows_main_by_creative)
    ret = retention(snap, aggregate(test_rows, lambda r: r.get("creative_key") or r["meta_ad_id"]))
    lim = limit_alerts(snap, all_rows)
    enh = enhancement_scope(snap, cmap)
    dec = decisions(kpost, dist, snap, structure, cost, enh)
    # 2.10.3: test penceresinde farklı ölçüm tanımları (atıf penceresi gibi) varsa fikirler aynı ölçüyle karşılaştırılmaz: hüküm ve
    # üstünlük olasılığı üretilmez. Önceden yalnızca not düşülüp karışık veriden "A önde" deniyordu.
    test_fps = sorted({r.get("measurement_fingerprint") for r in test_rows if r.get("measurement_fingerprint")})
    mixed = len(test_fps) > 1
    if mixed:
        for d in dec:
            if d["decision"] in ("büyüt", "kapat"):
                d.update(decision="tut", ads_manager=None, gated="mixed_definitions",
                         why=d["why"] + "; ancak deneme süresinde Meta'daki ölçüm ayarı değişmiş (ör. atıf penceresi): iki farklı ölçü "
                                        "karıştırıldığı için hüküm verilmez")
        sup = {k: {**v, "p_best": None, "p_above_history": None, "gated": "mixed_definitions"} for k, v in sup.items()}
    stg = stage_section(snap, by_concept)
    if stg and stg["round_mode"] == "funnel":
        funnel_stage_guard(dec, stage_of_concept(snap), kpost, priors)
    leads = lead_section(snap, test_rows, parts["full_days"])
    if leads is not None and (not leads.get("periods") or leads.get("outcome_coverage", 0) < LEAD_COVERAGE_MIN):
        for d in dec:  # aday sonrası kayıt yoksa ya da pencerenin çoğunu kapsamıyorsa büyütme yok (ucuz aday ≠ satış)
            if d["decision"] == "büyüt":
                d.update(decision="tut", why=d["why"] + "; ancak adaylardan sonra ne olduğunun kaydı yok ya da deneme süresinin tamamını "
                         "kapsamıyor: adayların ciddi olup olmadığı ve satışa dönüp dönmediği görülmeden büyütülmez", ads_manager=None, gated="lead_outcomes")
    budget_gate(dec, lim, cmap)
    for d in dec:  # 2.10.8: sonucu yeterince ölçülmemiş fikre maliyet hükmü verilmez; nedeni kullanıcıya söylenir
        if cost.get(d["concept"], {}).get("gated") == "measurement_coverage" and not d.get("gated"):
            d.update(gated="measurement_coverage", label="yetersiz ölçüm",
                     why=d["why"] + "; satış sayısı günlerin bir kısmında ölçülmemiş, bu yüzden maliyet hükmü vermiyoruz")
    if structure == "ab_test":  # A/B testinde yalnızca çalışmanın hücreleri hüküm alır

        ev = (snap.get("cycle") or {}).get("structure_evidence_json") or {}
        if isinstance(ev, str):
            try:
                ev = json.loads(ev)
            except ValueError:
                ev = {}
        cells = set(((ev or {}).get("study_read") or {}).get("cells") or [])
        for d in dec:
            if cells and d["concept"] not in cells:
                d.update(decision="tut", label="çalışma dışı", why="A/B çalışmasının hücresi değil: bu turda hüküm verilmez",
                         ads_manager=None)
    scale = scale_section(snap, scale_rows)
    if scale:
        fat += scale["fatigue"]
    scand = scale_candidates(dec, snap, structure, test_rows, all_rows)
    chan = channel_summary(snap, parts["full_days"])
    diag = funnel_diagnosis(kpost, test_rows, chan)
    diag["steps"] = funnel_steps(test_rows)
    mark_bottleneck(diag["steps"], history_priors(snap))
    dms = dm_section(snap, parts["full_days"])
    abt = ab_section(snap, kpost, structure)
    svm = store_vs_meta(snap, test_rows, chan)
    basis = metric_basis(snap, cost, test_rows)
    quality = []
    days = sorted({r["date"] for r in all_rows})
    if days:
        d0, d1 = dt.date.fromisoformat(days[0]), dt.date.fromisoformat(days[-1])
        missing = [(d0 + dt.timedelta(days=i)).isoformat() for i in range((d1 - d0).days + 1) if (d0 + dt.timedelta(days=i)).isoformat() not in days]
        if missing:
            quality.append({"kind": "missing_days", "days": missing})
    unmapped = sorted({r["meta_ad_id"] for r in all_rows if not r.get("creative_key")})
    if unmapped:
        quality.append({"kind": "unmapped_ads", "ads": unmapped, "msg": "reklam adı ↔ creative_key eşleşmeyen reklam"})
    derived = sum(1 for r in all_rows if r.get("video_3s_derived"))
    if derived:
        quality.append({"kind": "video_3s_derived", "rows": derived, "msg": "3 sn izlenme amount_spent / cost_per_video_view ile türetildi"})
    fps_ = sorted({r["measurement_fingerprint"] for r in all_rows})
    if len(fps_) > 1:
        quality.append({"kind": "mixed_definitions", "fingerprints": fps_, "msg": "farklı ölçüm tanımları aynı havuzda karıştırılmaz"})
    comp = snap.get("competitor_snapshot")
    competitive_context = {"snapshot": comp, "statements": (snap.get("extra") or {}).get("competitor_changes", []),
                           "rule": "Rekabet bağlamı nedensellik iddia etmez; hüküm diline ve karar eşiklerine girmez (6.16)."}
    predictions = []
    for k, s in sup.items():
        if s.get("p_best") is not None:
            predictions.append({"subject": f"concept:{k}", "metric": "hook_rate", "p_win": round(s["p_best"], 4),
                                "interval": {"lo": kpost[k]["rates"]["hook_rate"]["lo"], "hi": kpost[k]["rates"]["hook_rate"]["hi"]}})
    return {"snapshot": {"path": snap_path, "sha256": sha256_file(snap_path)}, "model_version": snap.get("model_version"), "params": snap.get("params"),
            "structure": structure, "verdict_qualifier": B.verdict_language(True, structure, enh["all"]).replace("kanıt", "").strip(" ·"),
            "enhancements": enh,
            "window": {"full_days": parts["full_days"], "excluded_boundary_days": parts["excluded_days"], "test_rows": len(test_rows),
                       "post_rows": len(parts["post"]), "note": "sınır günleri saat oranıyla bölünmez; toplam harcamada tam sayılır"},
            "creatives": cpost, "concepts": kpost, "roles": rpost, "superiority_hook": sup, "cost": cost, "spend_distribution": dist,
            "fatigue": fat, "retention": ret, "limit_alerts": lim, "decisions": dec, "data_quality": quality,
            "scale_layer": scale, "scale_candidates": scand, "channels": chan, "funnel_diagnosis": diag, "stages": stg, "metric_basis": basis, "dm": dms, "store_vs_meta": svm, "lead": leads, "ab_test": abt,
            "competitive_context": competitive_context, "predictions": predictions,
            "portfolio_note": "Rol başına sonuç keşif karşılaştırmasıdır; önceden sabitlenmedikçe playbook adayı olmaz (6.16)."}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--snapshot", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    res = analyze(a.snapshot)
    sha = write_json(a.out, res, overwrite=False)
    emit({"out": a.out, "sha256": sha, "decisions": res["decisions"], "limit_alerts": res["limit_alerts"], "data_quality": res["data_quality"],
          "scale_candidates": res["scale_candidates"]})


if __name__ == "__main__":
    main()
