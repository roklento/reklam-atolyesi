"""Konsept, hook, hipotez, kurgu planı, sahne önbelleği, malzeme, kreatif ve ücretli üretim kayıtları."""
from __future__ import annotations

import csv
import io
import json
import os
import re
import shutil
from pathlib import Path
from typing import Any

from . import editplan, funnel, hashing, naming
from .util import AdMemoryError, atomic_write, jdump, jload, now_iso, parse_iso, sha256_file, utcnow

CONCEPT_SOURCES = ("evidence", "direction", "general", "product", "brand_doc", "competitor")
DECISIONS = ("accepted", "merged", "rejected", "deferred")
ROLES = ("proven", "gap", "counter", "free")
# features içinde eksen olmayan, sunucunun kendisi yazdığı alanlar: verilirse yok sayılır (2.10.21; önceden "bilinmeyen eksen" hatası)
FEATURE_META_KEYS = frozenset({"taxonomy_version", "competitive_role"})


def _known(v: Any) -> set[str]:
    """Sözlük değer(ler)inin bilinen kısmı: boş ve 'unknown' fark sayılmaz (4.7, bölüm 10 ile aynı ilke)."""
    vals = v if isinstance(v, (list, tuple, set)) else [v]
    return {str(x).strip() for x in vals if x is not None and str(x).strip() and str(x).strip() != "unknown"}


def _speaking_person(row: dict) -> bool:
    """Klipte kamerada konuşan kişi var mı (kurgu planı denetimi: bu sahnede yalnızca çekim sesi). 2.10.21: measure.py konuşmayı
    audio.speech_detected, kamerada kişiyi score.person_on_camera alanına yazar; analyze talimatı ayrıca people[].speaking ve kısa
    audio.speech adını kullanır. Önceden yalnızca ikisi birden audio içinde aranıyordu ve sonuç hiç doğru çıkmıyordu."""
    def obj(v):
        return v if isinstance(v, (dict, list)) else jload(v, None)
    audio, score, people = obj(row.get("audio_json")) or {}, obj(row.get("score_json")) or {}, obj(row.get("people_json")) or []
    if any(isinstance(p, dict) and p.get("speaking") for p in people):
        return True
    speech = audio.get("speech_detected", audio.get("speech")) if isinstance(audio, dict) else None
    on_cam = (audio.get("person_on_camera") if isinstance(audio, dict) else None) or (score.get("person_on_camera") if isinstance(score, dict) else None)
    return bool(speech and on_cam)


class CreativeMixin:
    # --- sözlük doğrulaması (4.7) ------------------------------------------------
    def _validate_features(self, profile_id: int, features: dict | None) -> dict:
        if not features:
            return {}
        tax = self._taxonomy()
        fixed = tax["fixed_axes"]
        prof_axes = tax["profile_axes"]
        out = {}
        for axis, val in features.items():
            if axis in FEATURE_META_KEYS:  # 2.10.21: sözlük ekseni değil; sunucu sözlük sürümünü ve konseptin rolünü kendisi yazar
                continue
            vals = val if isinstance(val, list) else [val]
            for v in vals:
                if v == "unknown":
                    continue
                if axis in fixed:
                    if v not in fixed[axis]["values"]:
                        raise AdMemoryError(f"sözlük: {axis}={v!r} sabit eksende yok (değer eklemek sözlük sürümü ister; 4.7)")
                elif axis in prof_axes:
                    if isinstance(v, str) and v.startswith("other:"):
                        continue
                    if not self.q1("SELECT 1 FROM taxonomy_values WHERE profile_id=? AND axis=? AND code=? AND status!='retired'",
                                   (profile_id, axis, v)):
                        raise AdMemoryError(f"sözlük: profil ekseni {axis}={v!r} bu profilde tanımlı değil; önce taxonomy_value_add (kullanıcıyla) ya da 'other:<kısa ad>'")
                else:
                    raise AdMemoryError(f"sözlük: bilinmeyen eksen {axis!r}")
            out[axis] = val
        return out

    # --- konsept ve hook (4.3) ------------------------------------------------------
    def concept_upsert(self, profile_id: int, campaign_id: int, cycle_id: int, code: str, name: str, source: str,
                       angle: str | None = None, decision: str | None = None, user_said: str | None = None,
                       rationale: str | None = None, competitive_role: str | None = None,
                       source_competitor_ad_ids: list[int] | None = None, features: dict | None = None,
                       sound_intent: str | None = None, hypothesis_id: int | None = None,
                       checkpoint: dict | None = None, message: dict | None = None) -> dict:
        """Yeni konsept ya da güncelleme. Güncellemede verilmeyen (None) alanlar korunur; features eksen bazında birleşir (bir ekseni
        boşaltmak için 'unknown'). Ses niyeti ya da hipotez bağı gibi tek alanlı bir güncelleme kararı, alıcıyı ve sözlük özelliklerini
        silmez (1.4.5; S03 kapısı bu alanlara dayanır). message = mesaj kartı (1.9.0): aşama, dayanağı, değişecek düşünce, odak,
        kanıt, beklenen aksiyon; aşama sözlükteki `stage` eksenine de yazılır."""
        c = self._campaign(profile_id, campaign_id)
        cy = self._cycle(profile_id, cycle_id, campaign_id)
        if c["stage"] != "S03":
            raise AdMemoryError(f"konsept kayıtları S03 konsept görüşmesinde yapılır (kampanya: {c['stage']})")
        if source not in CONCEPT_SOURCES:
            raise AdMemoryError(f"kaynak: {', '.join(CONCEPT_SOURCES)}")
        if decision is not None and decision not in DECISIONS:
            raise AdMemoryError(f"karar: {', '.join(DECISIONS)}")
        if decision is not None and not (user_said and user_said.strip()):
            raise AdMemoryError("konsept kararı kullanıcının ifadesiyle kaydedilir (user_said); Claude tek başına 'approved' yazamaz (4.3)")
        if competitive_role is not None and competitive_role not in ROLES:
            raise AdMemoryError(f"portföy rolü: {', '.join(ROLES)}")
        if source_competitor_ad_ids:
            for aid in source_competitor_ad_ids:
                r = self.q1("SELECT profile_id FROM competitor_ads WHERE id=?", (int(aid),))
                if not r or r["profile_id"] != int(profile_id):
                    raise AdMemoryError(f"rakip reklamı {aid} bu profile ait değil")
        feats = self._validate_features(profile_id, features)
        msg = self._validate_message(profile_id, c, message) if message is not None else None
        if msg is not None:
            if feats.get("stage") not in (None, "unknown", msg["stage"]):
                raise AdMemoryError(f"features.stage={feats['stage']!r} mesaj kartındaki aşamayla ({msg['stage']}) çelişiyor")
            feats["stage"] = msg["stage"]
        tv = self._taxonomy()["taxonomy_version"]
        with self.tx():
            ex = self.q1("SELECT * FROM concepts WHERE cycle_id=? AND code=?", (cy["id"], code))
            old = ex or {}

            def keep(new: Any, col: str) -> Any:
                return old.get(col) if new is None else new

            role = keep(competitive_role, "competitive_role")
            src_ids = source_competitor_ad_ids if source_competitor_ad_ids is not None else old.get("source_competitor_ad_ids_json")
            if source == "competitor" and role not in ("proven", "gap", "counter"):
                raise AdMemoryError("rakipten türeyen öneri proven | gap | counter rolü taşır (4.3)")
            if role in ("proven", "counter") and not src_ids:
                raise AdMemoryError("proven/counter konsept kaynak rakip reklam kimliklerini taşır (uzaklık kuralı için)")
            if ex:
                old_feats = old.get("features_json") if isinstance(old.get("features_json"), dict) else {}
                feats = {**old_feats, **feats} if features is not None else dict(old_feats)
                if msg is not None:  # kart aşaması özelliklere de yazılır (yalnız kart güncellemesinde eski özellik ezmesin)
                    feats["stage"] = msg["stage"]
                elif features is not None:  # yalnız özellik güncellemesi kayıtlı mesaj kartının aşamasını bozmaz (1.9.0)
                    old_msg = jload(old.get("message_json"), None) if isinstance(old.get("message_json"), str) else old.get("message_json")
                    ms = old_msg.get("stage") if isinstance(old_msg, dict) else None
                    if ms and feats.get("stage") not in (None, "unknown", ms):
                        raise AdMemoryError(f"features.stage={feats['stage']!r} kayıtlı mesaj kartındaki aşamayla ({ms}) çelişiyor; "
                                            "aşamayı değiştirmek için mesaj kartını (message) yeniden yaz")
                    if ms:
                        feats["stage"] = ms  # kart varken aşama boşaltılamaz: koç aşamayı buradan okur
            dec = keep(decision, "decision")
            status = "selected" if dec in ("accepted", "merged") else ("dropped" if dec == "rejected" else "proposed")
            vals = dict(campaign_id=c["id"], cycle_id=cy["id"], code=code, name=name, angle=keep(angle, "angle"), source=source,
                        decision=dec, status=status, rationale=keep(rationale, "rationale"), competitive_role=role,
                        source_competitor_ad_ids_json=jdump(src_ids) if src_ids else None,
                        features_json=jdump(feats) if feats else None, taxonomy_version=tv,
                        sound_intent=keep(sound_intent, "sound_intent"), hypothesis_id=keep(hypothesis_id, "hypothesis_id"),
                        message_json=jdump(msg) if msg is not None else (jdump(old["message_json"]) if isinstance(old.get("message_json"), (dict, list))
                                                                          else old.get("message_json")),
                        updated_at=now_iso())
            if ex:
                if ex["distance_check_json"] and (features is not None or source_competitor_ad_ids is not None):
                    vals["distance_check_json"] = None  # içerik değişti: uzaklık kontrolü yeniden
                self.ex(f"UPDATE concepts SET {', '.join(f'{k}=?' for k in vals)} WHERE id=?", (*vals.values(), ex["id"]))
                kid = ex["id"]
            else:
                vals["created_at"] = now_iso()
                kid = self.ex(f"INSERT INTO concepts({', '.join(vals)}) VALUES({', '.join('?' * len(vals))})", tuple(vals.values())).lastrowid
            if decision:
                self._decision_insert(profile_id, c["id"], cy["id"], None, None, "S03", None, f"concept:{code}:{decision}",
                                      f"kullanıcı: «{user_said.strip()}»" + (f" — {rationale}" if rationale else ""), "user")
            if checkpoint:
                self._checkpoint_in_tx(profile_id, "S03", checkpoint, c["id"], cy["id"])
        return self.q1("SELECT * FROM concepts WHERE id=?", (kid,))

    def _validate_message(self, profile_id: int, campaign: dict, message: Any) -> dict:
        """Mesaj kartı (1.9.0): biçim + kanıtların kayıtla eşleşmesi. Yorum izinli ve geri çekilmemiş, iddia ürün kartında kanıtlanabilir
        olmalı; BOFU kartı en az bir gerçek kanıt (izinli yorum, kanıtlanabilir iddia ya da okunmuş sayfa bilgisi) taşır."""
        prod = self.q1("SELECT * FROM products WHERE id=?", (campaign["product_id"],)) if campaign.get("product_id") else None
        objections = funnel.validate_objections((prod or {}).get("objections_json"))
        msg = funnel.validate_message(message, objections)
        claims = jload((prod or {}).get("provable_claims_json"), []) or []
        for e in msg["evidence"]:
            if e["kind"] == "review":
                try:
                    rid = int(e["ref"])
                except (TypeError, ValueError) as ex:
                    raise AdMemoryError(f"yorum kanıtı reviews kaydının kimliğiyle verilir (ref={e['ref']!r})") from ex
                r = self.q1("SELECT * FROM reviews WHERE id=? AND brand_id=?", (rid, campaign["brand_id"]))
                if not r or r["withdrawn_at"] or not r["consent_type"]:
                    raise AdMemoryError(f"yorum {rid}: bu markanın izinli ve geri çekilmemiş yorumu değil; uydurma ya da izinsiz yorum kullanılmaz")
            elif e["kind"] == "claim" and not funnel.claim_usable(str(e["ref"]), claims):
                raise AdMemoryError(f"iddia «{e['ref']}» ürün kartında kanıtlanabilir iddia olarak kayıtlı değil (provable_claims_json; belgesi gerekiyorsa doğrulanmış)")
        kinds = (self._taxonomy().get("funnel_round") or {}).get("bofu_evidence_kinds") or ["review", "claim", "page_info"]
        if msg["stage"] == "bofu" and not funnel.bofu_evidence_ok(msg, kinds):
            raise AdMemoryError("BOFU mesajı tereddüdü kanıtla cevaplar: izinli yorum, kanıtlanabilir iddia ya da okunmuş sayfa bilgisi "
                                f"({', '.join(kinds)}) gerekir. Kanıt yoksa BOFU önerilmez; önce yorum izni ya da sayfa bilgisi toplanır")
        if msg["focus"] == "objection":
            ob = next(o for o in objections if o["code"] == msg["objection_code"])
            if msg["stage"] == "bofu" and not ob.get("evidence"):
                raise AdMemoryError(f"engel «{ob['text']}» için ürün kartında cevap kanıtı yok; BOFU bu engeli cevaplayamaz")
        return msg

    def hook_upsert(self, profile_id: int, concept_id: int, code: str, first_frame_type: str, first_frame_desc: str,
                    first_motion: str, first_sound: str, text: str, vo: str | None = None, duration_s: float = 1.5,
                    decision: str | None = None, user_said: str | None = None, reserve: bool | None = None,
                    checkpoint: dict | None = None) -> dict:
        """Hook = dört parça + metin. Güncellemede verilmeyen karar ve yedek (reserve) işareti korunur (1.4.5); yeni hook'ta reserve
        verilmezse test hook'udur."""
        k = self.q1("SELECT * FROM concepts WHERE id=?", (int(concept_id),))
        if not k:
            raise AdMemoryError("konsept yok")
        c = self._campaign(profile_id, k["campaign_id"])
        if c["stage"] != "S03":
            raise AdMemoryError("hook kayıtları S03'te yapılır")
        for name, v in (("first_frame_desc", first_frame_desc), ("first_motion", first_motion), ("first_sound", first_sound)):
            if not v or not str(v).strip():
                raise AdMemoryError(f"hook dört parçadan oluşur; {name} boş olamaz (4.3)")
        if text is None:
            raise AdMemoryError("hook metni (ekran yazısı) alanı belirtilmeli; yoksa boş metin")
        self._validate_features(profile_id, {"first_frame": first_frame_type})
        if not (0.5 <= float(duration_s) <= 3.0):
            raise AdMemoryError("hook ilk 1–2 saniyedir; süre 0,5–3 sn aralığında olmalı")
        if decision is not None and decision not in DECISIONS:
            raise AdMemoryError(f"karar: {', '.join(DECISIONS)}")
        if decision is not None and not (user_said and user_said.strip()):
            raise AdMemoryError("hook kararı kullanıcının ifadesiyle kaydedilir (user_said)")
        with self.tx():
            ex = self.q1("SELECT * FROM hooks WHERE concept_id=? AND code=?", (k["id"], code))
            dec = decision if decision is not None or not ex else ex["decision"]
            res = (1 if reserve else 0) if reserve is not None or not ex else ex["reserve"]
            vals = dict(concept_id=k["id"], code=code, first_frame_type=first_frame_type, first_frame_desc=first_frame_desc,
                        first_motion=first_motion, first_sound=first_sound, text=text, vo=vo, duration_s=float(duration_s),
                        decision=dec, reserve=res)
            if ex:
                self.ex(f"UPDATE hooks SET {', '.join(f'{x}=?' for x in vals)} WHERE id=?", (*vals.values(), ex["id"]))
                hid = ex["id"]
            else:
                vals["created_at"] = now_iso()
                hid = self.ex(f"INSERT INTO hooks({', '.join(vals)}) VALUES({', '.join('?' * len(vals))})", tuple(vals.values())).lastrowid
            if decision:
                self._decision_insert(profile_id, c["id"], k["cycle_id"], None, None, "S03", None, f"hook:{k['code']}/{code}:{decision}",
                                      f"kullanıcı: «{user_said.strip()}»", "user")
            if checkpoint:
                self._checkpoint_in_tx(profile_id, "S03", checkpoint, c["id"], k["cycle_id"])
        h = self.q1("SELECT * FROM hooks WHERE id=?", (hid,))
        sibling = self.qa("SELECT code, first_frame_type, first_motion, first_sound FROM hooks WHERE concept_id=? AND id!=?", (k["id"], hid))
        same = [s["code"] for s in sibling if s["first_frame_type"] == first_frame_type and s["first_motion"] == first_motion
                and s["first_sound"] == first_sound]
        if same:
            h["andromeda_note"] = (f"{', '.join(same)} ile açılış karesi/ilk hareket/ilk ses aynı: yalnızca metin farkı aynı varlık "
                                   "sayılır (4.3); yedek (reserve) işaretlenmesi önerilir")
        return h

    def hooks_export_csv(self, profile_id: int, campaign_id: int, cycle_id: int) -> dict:
        c = self._campaign(profile_id, campaign_id)
        cy = self._cycle(profile_id, cycle_id, campaign_id)
        rows = self.qa("""SELECT k.code AS concept, h.code AS hook, h.duration_s, h.vo, h.first_frame_type, h.first_frame_desc,
                                 h.first_motion, h.first_sound, h.text, h.reserve, h.decision
                          FROM hooks h JOIN concepts k ON k.id=h.concept_id
                          WHERE k.cycle_id=? AND k.decision IN ('accepted','merged') AND h.decision IN ('accepted','merged')
                          ORDER BY k.code, h.code""", (cy["id"],))
        buf = io.StringIO()
        w = csv.writer(buf)
        w.writerow(["konsept", "hook", "sure_s", "format", "vo", "acilis_karesi_turu", "acilis_karesi", "ilk_hareket", "ilk_ses",
                    "metin", "rol"])
        for r in rows:
            for fmt in ("9x16", "4x5"):
                w.writerow([r["concept"], r["hook"], r["duration_s"], fmt, "var" if r["vo"] else "yok", r["first_frame_type"],
                            r["first_frame_desc"], r["first_motion"], r["first_sound"], r["text"], "yedek" if r["reserve"] else "test"])
        path = self.campaign_dir(profile_id, campaign_id) / f"c{cy['cycle']}-hooks.csv"
        body = buf.getvalue()
        previous = None
        if path.exists():
            # 2.10.21: S03'e geri dönülüp hook'lar değişince tablo yeniden üretilebilir. Önceki dosyanın üzerine yazılmaz, sürüm adıyla
            # kenara alınır (c1-hooks-v1.csv, v2…); güncel tablo her zaman aynı adda kalır (sonraki aşamalar onu okur). İçerik aynıysa
            # hiçbir şey değişmez. Önceden ikinci üretim kalıcı hata veriyordu.
            if path.read_bytes() == body.encode("utf-8"):
                return {"path": str(path), "sha256": sha256_file(path), "rows": len(rows), "unchanged": True}
            n = 1
            while (path.parent / f"c{cy['cycle']}-hooks-v{n}.csv").exists():
                n += 1
            previous = path.parent / f"c{cy['cycle']}-hooks-v{n}.csv"
            os.replace(path, previous)
        sha = atomic_write(path, body, overwrite=False)
        return {"path": str(path), "sha256": sha, "rows": len(rows), **({"previous": str(previous)} if previous else {})}

    # --- S03 test portföyü: farklı alıcı, tek açılış (4.3, 4.7; 1.4.5) --------------------------
    def concept_diversity_check(self, profile_id: int, campaign_id: int, cycle_id: int) -> dict:
        """S03 kapısının çeşitlilik denetimi; görüşme sırasında da çağrılır, hiçbir şey yazmaz."""
        self._campaign(profile_id, campaign_id)
        cy = self._cycle(profile_id, cycle_id, campaign_id)
        return self._s03_portfolio_check(cy["id"])

    def _s03_portfolio_check(self, cycle_id: int) -> dict:
        """Keşif konsepti: seçilmiş (accepted|merged), birincil doğrulama hipotezine bağlı olmayan ve en az bir test (yedek olmayan) hook'u
        olan konsept. Her keşif konseptinin tek test hook'u ve tek alıcısı (buyer) olur; keşif konseptleri ikişer ikişer farklı alıcıya
        konuşur ve diversity_axes'ten en az diversity_min_axes kadarında farklıdır. Açılış karesi test hook'undan okunur. Bilinmeyen
        (unknown) ya da boş değer fark sayılmaz. Doğrulama çifti (birincil hipotez) muaftır; tümüyle yedek konsept bu turda test edilmez.
        Huni turunda (S02 budget_plan_json.round_mode='funnel'; 1.9.0) kural değişir: keşif konseptleri AYNI alıcıya konuşur, ikişer ikişer
        farklı aşamadadır (stage) ve her birinin mesaj kartı vardır; sayısı funnel_round sınırları içindedir."""
        tax = self._taxonomy()
        cy = self.q1("SELECT budget_plan_json FROM cycles WHERE id=?", (cycle_id,))
        round_mode = (jload((cy or {}).get("budget_plan_json"), {}) or {}).get("round_mode") or "explore"
        axes = list(tax["diversity_axes"])
        distinct = tax.get("diversity_distinct_axis") or "buyer"
        min_axes = int(tax.get("diversity_min_axes", 2))
        prim = self.q1("SELECT id FROM hypotheses WHERE cycle_id=? AND is_primary=1", (cycle_id,))
        sel = self.qa("SELECT * FROM concepts WHERE cycle_id=? AND decision IN ('accepted','merged') ORDER BY code", (cycle_id,))
        explore: list[dict] = []
        validation, reserve_only, issues = [], [], []
        for k in sel:
            if prim and k["hypothesis_id"] == prim["id"]:
                validation.append(k["code"])
                continue
            tests = self.qa("""SELECT code, first_frame_type FROM hooks WHERE concept_id=? AND decision IN ('accepted','merged')
                               AND reserve=0 ORDER BY code""", (k["id"],))
            if not tests:
                reserve_only.append(k["code"])
                continue
            feats = k["features_json"] if isinstance(k["features_json"], dict) else {}
            vals = {ax: _known(feats.get(ax)) for ax in axes}
            if "first_frame" in vals and len(tests) == 1 and _known(tests[0]["first_frame_type"]):
                vals["first_frame"] = _known(tests[0]["first_frame_type"])
            buyer = _known(feats.get(distinct))
            if len(tests) > 1:
                issues.append(f"konsept {k['code']}: keşifte tek test açılışı olur, {len(tests)} test hook'u var "
                              f"({', '.join(t['code'] for t in tests)}); birini seçin, diğerleri yedek (reserve) kalsın. "
                              "Aynı konseptin açılış karşılaştırması yalnızca birincil doğrulama çiftiyle yapılır (6.6)")
            if not buyer:
                issues.append(f"konsept {k['code']}: kime konuştuğu ({distinct}) kayıtlı değil; görüşmede kullanıcıyla seçilir")
            elif len(buyer) > 1:
                issues.append(f"konsept {k['code']}: tek bir alıcıya konuşur ({distinct}: {', '.join(sorted(buyer))})")
            explore.append({"code": k["code"], "buyer": buyer, "vals": vals, "tests": [t["code"] for t in tests]})
        if round_mode == "funnel":
            return self._funnel_portfolio(tax, sel, explore, validation, reserve_only, issues, distinct)
        pairs = []
        for i, a in enumerate(explore):
            for b in explore[i + 1:]:
                same_buyer = sorted(a["buyer"] & b["buyer"])
                differing = [ax for ax in axes if a["vals"][ax] and b["vals"][ax] and not (a["vals"][ax] & b["vals"][ax])]
                pairs.append({"concepts": [a["code"], b["code"]], "same_buyer": same_buyer, "differing_axes": differing})
                if same_buyer:
                    issues.append(f"konsept {a['code']} ve {b['code']} aynı alıcıya konuşuyor ({distinct}: {', '.join(same_buyer)}); "
                                  "keşifte her konsept farklı bir alıcıya konuşur")
                if len(differing) < min_axes:
                    issues.append(f"konsept {a['code']} ve {b['code']} yalnızca {len(differing)} eksende farklı "
                                  f"({', '.join(differing) or 'hiçbiri'}); {', '.join(axes)} eksenlerinden en az {min_axes} gerekir, "
                                  "bilinmeyen eksen fark sayılmaz")
        warnings = _all_bofu_warning(sel, {e["code"] for e in explore} | set(validation))
        return {"passed": not issues, "issues": issues, "warnings": warnings, "round_mode": "explore",
                "exploration": [{"code": e["code"], "buyer": sorted(e["buyer"]), "test_hooks": e["tests"],
                                 "axes": {ax: sorted(v) for ax, v in e["vals"].items()}} for e in explore],
                "pairs": pairs, "validation": validation, "reserve_only": reserve_only,
                "rule": {"distinct_axis": distinct, "diversity_axes": axes, "min_axes": min_axes, "test_hooks_per_concept": 1}}

    def _funnel_portfolio(self, tax: dict, sel: list[dict], explore: list[dict], validation: list, reserve_only: list,
                          issues: list[str], buyer_axis: str) -> dict:
        """Huni turu (1.9.0): aynı alıcı, farklı aşama. Aşama kitle değildir: aynı geniş sette mesaj farkıdır."""
        fr = tax.get("funnel_round") or {}
        lo, hi = int(fr.get("min_concepts", 2)), int(fr.get("max_concepts", 3))
        stages = {}
        for k in sel:
            if k["code"] in validation or k["code"] in reserve_only:
                continue
            msg = jload(k.get("message_json"), None)
            stages[k["code"]] = msg.get("stage") if isinstance(msg, dict) else None
        if not lo <= len(explore) <= hi:
            issues.append(f"huni turunda {lo}–{hi} keşif konsepti olur (bu turda {len(explore)}); fazlası yedeğe alınır")
        buyers = set().union(*(e["buyer"] for e in explore)) if explore else set()
        if len(buyers) > 1:
            issues.append(f"huni turunda bütün konseptler aynı alıcıya konuşur ({buyer_axis}: {', '.join(sorted(buyers))})")
        for e in explore:
            if not stages.get(e["code"]):
                issues.append(f"konsept {e['code']}: huni turunda mesaj kartı ve aşaması (stage) zorunlu")
        pairs = []
        for i, a in enumerate(explore):
            for b in explore[i + 1:]:
                sa, sb = stages.get(a["code"]), stages.get(b["code"])
                pairs.append({"concepts": [a["code"], b["code"]], "stages": [sa, sb]})
                if sa and sa == sb:
                    issues.append(f"konsept {a['code']} ve {b['code']} aynı aşamada ({sa}); huni turunda her konsept farklı bir karar anına konuşur")
        return {"passed": not issues, "issues": issues, "round_mode": "funnel",
                "exploration": [{"code": e["code"], "buyer": sorted(e["buyer"]), "stage": stages.get(e["code"]), "test_hooks": e["tests"]}
                                for e in explore],
                "pairs": pairs, "validation": validation, "reserve_only": reserve_only,
                "rule": {"round_mode": "funnel", "shared_axis": buyer_axis, "distinct_axis": "stage", "min_concepts": lo, "max_concepts": hi,
                         "test_hooks_per_concept": 1,
                         "note": "aşama mesajın seslendiği karar anıdır, kitle değildir; reklamı kimin gördüğü segment dökümüyle okunur"}}

    # --- hipotezler (4.3, 6.6, 6.14) ---------------------------------------------------
    def hypothesis_add(self, profile_id: int, statement: str, metric: str, campaign_id: int | None = None,
                       cycle_id: int | None = None, feature: str | None = None, concept_id: int | None = None,
                       is_primary: bool = False, pre_registration: dict | None = None, status: str = "open") -> dict:
        self._profile(profile_id)
        if campaign_id is not None:
            self._campaign(profile_id, campaign_id)
        if cycle_id is not None:
            cy = self._cycle(profile_id, cycle_id, campaign_id)
        if status not in ("open", "testing"):
            raise AdMemoryError("yeni hipotez open ya da testing olarak doğar")
        ev: dict[str, Any] = {}
        if is_primary:
            if cycle_id is None:
                raise AdMemoryError("birincil doğrulama hipotezi bir tura bağlı olmalı")
            if self.q1("SELECT 1 FROM hypotheses WHERE cycle_id=? AND is_primary=1", (cycle_id,)):
                raise AdMemoryError("bu turda zaten bir birincil doğrulama hipotezi var (tur başına en fazla bir; 6.6)")
            need = ("arm_a", "arm_b", "metric", "direction")
            if not pre_registration or any(k not in pre_registration for k in need):
                raise AdMemoryError("birincil hipotez test öncesi sabitlenir: pre_registration {arm_a, arm_b, metric, direction, comparison_ids}")
            if cy["test_start"] and parse_iso(cy["test_start"]) <= utcnow():
                raise AdMemoryError("test başladıktan sonra birincil hipotez sabitlenemez (6.6)")
            ev["pre_registration"] = {**pre_registration, "registered_at": now_iso()}
        with self.tx():
            hid = self.ex("""INSERT INTO hypotheses(campaign_id,cycle_id,profile_id,statement,metric,feature,status,is_primary,evidence_json,created_at,updated_at)
                             VALUES(?,?,?,?,?,?,?,?,?,?,?)""",
                          (campaign_id, cycle_id, profile_id, statement, metric, feature, status, 1 if is_primary else 0,
                           jdump(ev), now_iso(), now_iso())).lastrowid
            if concept_id:
                k = self.q1("SELECT * FROM concepts WHERE id=?", (int(concept_id),))
                if not k or k["campaign_id"] != campaign_id:
                    raise AdMemoryError("konsept bu kampanyada değil")
                self.ex("UPDATE concepts SET hypothesis_id=? WHERE id=?", (hid, k["id"]))
        return self.q1("SELECT * FROM hypotheses WHERE id=?", (hid,))

    def hypothesis_update(self, profile_id: int, hypothesis_id: int, status: str | None = None,
                          evidence: dict | None = None, note: str | None = None) -> dict:
        h = self.q1("SELECT * FROM hypotheses WHERE id=?", (int(hypothesis_id),))
        if not h or h["profile_id"] != int(profile_id):
            raise AdMemoryError("hipotez bu profile ait değil")
        if status and status not in ("open", "testing", "supported", "rejected", "inconclusive"):
            raise AdMemoryError("durum: open | testing | supported | rejected | inconclusive")
        ev = jload(h["evidence_json"], {}) if isinstance(h["evidence_json"], str) else (h["evidence_json"] or {})
        if "pre_registration" in (evidence or {}):
            raise AdMemoryError("ön kayıt değiştirilemez (test öncesi sabitlenir)")
        if evidence:
            ev.setdefault("updates", []).append({**evidence, "at": now_iso(), "note": note})
        with self.tx():
            self.ex("UPDATE hypotheses SET status=COALESCE(?, status), evidence_json=?, updated_at=? WHERE id=?",
                    (status, jdump(ev), now_iso(), h["id"]))
        return self.q1("SELECT * FROM hypotheses WHERE id=?", (h["id"],))

    def hypothesis_list(self, profile_id: int, campaign_id: int | None = None, status: str | None = None) -> dict:
        self._profile(profile_id, allow_archived=True)
        sql = "SELECT * FROM hypotheses WHERE profile_id=?"
        args: list[Any] = [profile_id]
        if campaign_id is not None:
            sql += " AND campaign_id=?"
            args.append(campaign_id)
        if status:
            sql += " AND status=?"
            args.append(status)
        return {"hypotheses": self.qa(sql + " ORDER BY id", tuple(args))}

    # --- kurgu planı (5.2) --------------------------------------------------------
    def _plan_context(self, profile_id: int, campaign_id: int, plan: dict) -> tuple[dict | None, dict]:
        style = None
        sp = plan.get("style")
        if sp:
            p = Path(sp)
            if not p.is_absolute():
                cand = [self.campaign_dir(profile_id, campaign_id) / p, self.profile_dir(profile_id) / p, self.data_dir / p]
                p = next((x for x in cand if x.exists()), cand[0])
            if p.exists():
                style = json.loads(p.read_text(encoding="utf-8"))
                style["__path"] = str(p)
                style["__sha256"] = sha256_file(p)
        index: dict[str, dict] = {}
        for s in plan.get("scenes", []):
            for l in s.get("layers", []):
                srcs = [l.get("source") or {}] + [v for _, v in editplan.source_props(l) if isinstance(v, dict)]  # 1.8.0
                for a in [x.get("asset") for x in srcs]:
                    if not a or a in index:
                        continue
                    aid = a[1:] if a.startswith("a") and a[1:].isdigit() else (a if a.isdigit() else None)
                    row = self.q1("SELECT * FROM assets WHERE id=? AND profile_id=?", (int(aid), profile_id)) if aid else \
                        self.q1("SELECT * FROM assets WHERE profile_id=? AND (shot_no=? OR path LIKE ?)", (profile_id, a, f"%{a}%"))
                    if row:
                        index[a] = {"id": row["id"], "kind": row["kind"], "path": row["path"], "speaking_person": _speaking_person(row)}
                    else:
                        index[a] = {"missing": True}
        return style, index

    def _plan_rules_context(self, profile_id: int, campaign_id: int, plan: dict) -> dict:
        """1.8.0 bileşen kuralları için bağlam: konseptin kanıt türü, kampanya ürününün sektörü, kanıtlanabilir iddiaları ve fiyatı."""
        c = self._campaign(profile_id, campaign_id)
        ctx: dict[str, Any] = {"concept_proof": None, "regulated_sector": None, "claims": [], "product_price": None}
        k = self.q1("SELECT features_json FROM concepts WHERE campaign_id=? AND code=? ORDER BY id DESC LIMIT 1", (c["id"], plan.get("concept")))
        if k:
            feats = k["features_json"] if isinstance(k["features_json"], dict) else jload(k["features_json"], {}) or {}
            ctx["concept_proof"] = feats.get("proof")
        if c.get("product_id"):
            pr = self.q1("SELECT * FROM products WHERE id=?", (c["product_id"],))
            if pr:
                sj = pr.get("service_json")
                sj = sj if isinstance(sj, dict) else jload(sj, {}) or {}
                ctx["regulated_sector"] = sj.get("regulated_sector")
                cl = pr.get("provable_claims_json")
                ctx["claims"] = cl if isinstance(cl, list) else jload(cl, []) or []
                ctx["product_price"] = pr.get("price")
        return ctx

    def edit_plan_validate(self, profile_id: int, campaign_id: int, plan: dict | None = None, plan_id: int | None = None,
                           beats: list[float] | None = None) -> dict:
        self._campaign(profile_id, campaign_id)
        if plan is None:
            if plan_id is None:
                raise AdMemoryError("plan ya da plan_id")
            row = self._plan_row(profile_id, plan_id)
            plan = jload(row["plan_json"], {}) if isinstance(row["plan_json"], str) else row["plan_json"]
        style, index = self._plan_context(profile_id, campaign_id, plan)
        rep = editplan.validate(plan, style=style, beats=beats, asset_index=index,
                                context=self._plan_rules_context(profile_id, campaign_id, plan))
        if style is None and plan.get("style"):
            rep["warnings"].append(f"stil dosyası bulunamadı: {plan.get('style')} (efekt bütçesi varsayılanla denetlendi)")
        if plan.get("status") == "ready" and style is not None and plan.get("style_snapshot_sha256") and plan["style_snapshot_sha256"] != style["__sha256"]:
            rep["errors"].append("style_snapshot_sha256 bağlanan stil kopyasının hash'iyle uyuşmuyor (5.6)")
        missing_assets = [k for k, v in index.items() if v.get("missing")]
        if missing_assets and plan.get("status") == "ready":
            rep["errors"].append("kayıtlı olmayan varlıklar: " + ", ".join(missing_assets))
        for s in plan.get("scenes", []):
            for l in s.get("layers", []):
                if l.get("component") == "ReviewCard" and l.get("review_id"):
                    r = self.q1("""SELECT r.* FROM reviews r JOIN profiles p ON p.brand_id=r.brand_id WHERE r.id=? AND p.id=?""",
                                (int(l["review_id"]), profile_id))
                    if not r:
                        rep["errors"].append(f"ReviewCard yorumu {l['review_id']} bu profilde yok")
                    elif r["withdrawn_at"] or not r["consent_evidence_path"]:
                        rep["errors"].append(f"ReviewCard yorumu {l['review_id']}: izin kanıtı yok ya da geri çekilmiş (bölüm 10)")
                    else:
                        rep["errors"] += self._review_props_errors(s.get("id"), l, r)
        rep["errors"] += self._plan_people_errors(profile_id, index)
        rep["valid"] = not rep["errors"]
        return rep

    def _review_props(self, r: dict) -> dict:
        """2.10.9: kartta çizilecek değerler yalnızca kayıttan gelir: birebir metin, kayıtlı puan, ad gösterim kuralına göre ad."""
        return {"reviewId": int(r["id"]), "quote": r["text"], "rating": r["rating"], "displayName": self._display_name(r)}

    def _review_props_errors(self, scene_id, layer: dict, r: dict) -> list[str]:
        want = self._review_props(r)
        got = layer.get("props") or {}
        labels = {"reviewId": "yorum kimliği", "quote": "metin", "rating": "puan", "displayName": "gösterilen ad"}
        out = []
        for k, v in want.items():
            if k not in got:
                continue  # kaydederken kayıttan doldurulur
            g = got[k]
            same = (g == v) if not isinstance(v, str) else (str(g or "").strip() == v.strip())
            if k == "rating" and g is not None and v is not None:
                same = abs(float(g) - float(v)) < 1e-9
            if k == "displayName" and not v and not g:
                same = True
            if not same:
                out.append(f"sahne {scene_id}: ReviewCard {labels[k]} yorum kaydıyla ({r['id']}) aynı değil; kart yalnızca kayıttaki "
                           "değerle çizilir (bölüm 10)")
        return out

    def _plan_people_errors(self, profile_id: int, index: dict) -> list[str]:
        """2.10.9: planın kullandığı varlıklarda izni olmayan ya da geri çekilmiş kişi varsa hata (bölüm 10)."""
        used = {v["id"] for v in index.values() if v.get("id")}
        if not used:
            return []
        bad = [u for u in self.consent_query(profile_id)["assets_without_valid_consent"] if u["asset_id"] in used]
        return [f"varlık {u['asset_id']} ({Path(u['path']).name}): kişi «{u['person'] or '?'}» için geçerli izin yok ya da geri "
                "çekilmiş; bu klip kullanılamaz (bölüm 10)" for u in bad]

    def _plan_consent_errors(self, profile_id: int, plan_id: int) -> list[str]:
        """2.10.9: render sonrası kayıt ve son QC anında planın yorum ve kişi izinleri yeniden denetlenir (geri çekilme sonradan olabilir)."""
        row = self._plan_row(profile_id, plan_id)
        plan = jload(row["plan_json"], {}) if isinstance(row["plan_json"], str) else row["plan_json"]
        _, index = self._plan_context(profile_id, row["campaign_id"], plan)
        errs = self._plan_people_errors(profile_id, index)
        for s in plan.get("scenes", []):
            for l in s.get("layers", []):
                if l.get("component") == "ReviewCard" and l.get("review_id"):
                    r = self.q1("""SELECT r.* FROM reviews r JOIN profiles p ON p.brand_id=r.brand_id WHERE r.id=? AND p.id=?""",
                                (int(l["review_id"]), profile_id))
                    if not r or r["withdrawn_at"] or not r["consent_evidence_path"]:
                        errs.append(f"ReviewCard yorumu {l['review_id']}: izin kanıtı yok ya da geri çekilmiş (bölüm 10)")
                    else:
                        errs += self._review_props_errors(s.get("id"), l, r)
        return errs

    def _fill_review_props(self, profile_id: int, plan: dict) -> dict:
        """Kayıt anında ReviewCard katmanlarının metin/puan/ad alanları yorum kaydından yazılır."""
        plan = json.loads(json.dumps(plan))
        for s in plan.get("scenes", []):
            for l in s.get("layers", []):
                if l.get("component") == "ReviewCard" and l.get("review_id"):
                    r = self.q1("""SELECT r.* FROM reviews r JOIN profiles p ON p.brand_id=r.brand_id WHERE r.id=? AND p.id=?""",
                                (int(l["review_id"]), profile_id))
                    if r:
                        l["props"] = {**(l.get("props") or {}), **self._review_props(r)}
        return plan

    def _plan_row(self, profile_id: int, plan_id: int) -> dict:
        row = self.q1("SELECT * FROM edit_plans WHERE id=?", (int(plan_id),))
        if not row:
            raise AdMemoryError(f"kurgu planı yok: {plan_id}")
        self._campaign(profile_id, row["campaign_id"])
        return row

    def edit_plan_save(self, profile_id: int, campaign_id: int, cycle_id: int, plan: dict, parent_id: int | None = None) -> dict:
        c = self._campaign(profile_id, campaign_id)
        cy = self._cycle(profile_id, cycle_id, campaign_id)
        rep = self.edit_plan_validate(profile_id, campaign_id, plan=plan)
        schema_errors = [e for e in rep["errors"] if e.startswith("şema:")]
        if schema_errors or (plan.get("status") == "ready" and rep["errors"]):
            raise AdMemoryError("kurgu planı doğrulanamadı: " + " | ".join(rep["errors"][:12]))
        plan = self._fill_review_props(profile_id, plan)
        concept = self.q1("SELECT id FROM concepts WHERE cycle_id=? AND code=?", (cy["id"], plan.get("concept")))
        hook = self.q1("SELECT id FROM hooks WHERE concept_id=? AND code=?", (concept["id"], plan.get("hook"))) if concept else None
        if plan.get("purpose") == "production" and not concept:
            raise AdMemoryError(f"plan konsepti ({plan.get('concept')}) bu turda yok")
        ver = int(plan["version"])
        prev = self.q1("""SELECT MAX(version) AS v FROM edit_plans WHERE cycle_id=? AND COALESCE(concept_id,0)=? AND COALESCE(hook_id,0)=?
                          AND format=? AND purpose=?""", (cy["id"], concept["id"] if concept else 0, hook["id"] if hook else 0,
                                                          plan["format"], plan["purpose"]))
        if prev and prev["v"] and ver <= prev["v"]:
            ver = prev["v"] + 1
            plan = {**plan, "version": ver}
        if rep["computed"].get("ai_share") is not None:
            plan.setdefault("provenance", {})
            plan["provenance"]["ai_share"] = rep["computed"]["ai_share"]
            plan["provenance"]["ai_layers"] = rep["computed"]["ai_layers"]
        def part(v) -> str:  # 2.0.0: plandaki serbest metin dosya adına yol (../) olarak giremez
            return re.sub(r"[^0-9A-Za-z_-]", "_", str(v))[:40] or "_"
        name = f"c{cy['cycle']}_{part(plan.get('concept'))}_{part(plan.get('hook'))}_{part(plan['format'])}_{part(plan['purpose'])}_v{ver}.json"
        path = self.campaign_dir(profile_id, campaign_id) / "edit_plans" / name
        text = json.dumps(plan, ensure_ascii=False, indent=1)
        sha = atomic_write(path, text, overwrite=False)
        with self.tx():
            pid = self.ex("""INSERT INTO edit_plans(campaign_id,cycle_id,concept_id,hook_id,format,purpose,status,version,plan_json,sha256,parent_id,path,created_at)
                             VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                          (c["id"], cy["id"], concept["id"] if concept else None, hook["id"] if hook else None, plan["format"],
                           plan["purpose"], plan["status"], ver, text, sha, parent_id, str(path), now_iso())).lastrowid
        return {"plan_id": pid, "path": str(path), "sha256": sha, "version": ver, "validation": rep}

    def edit_plan_get(self, profile_id: int, plan_id: int) -> dict:
        row = self._plan_row(profile_id, plan_id)
        row["plan"] = jload(row.pop("plan_json"), {})
        return row

    def edit_plan_patch(self, profile_id: int, plan_id: int, ops: list[dict]) -> dict:
        row = self._plan_row(profile_id, plan_id)
        plan = jload(row["plan_json"], {})
        try:
            new = editplan.apply_patch(plan, ops)
        except (KeyError, IndexError, ValueError) as e:
            raise AdMemoryError(f"yama uygulanamadı: {e}")
        new["variant_of"] = row["id"]
        return self.edit_plan_save(profile_id, row["campaign_id"], row["cycle_id"], new, parent_id=row["id"])

    # --- sahne önbelleği (5.21) ---------------------------------------------------
    def scene_cache_get(self, profile_id: int, key: str) -> dict:
        self._profile(profile_id)
        r = self.q1("SELECT * FROM scene_cache WHERE key=? AND profile_id=?", (key, profile_id))
        if not r:
            return {"hit": False}
        p = Path(r["path"])
        if not p.exists() or sha256_file(p) != r["sha256"]:
            with self.tx():
                self.ex("DELETE FROM scene_cache WHERE key=? AND profile_id=?", (key, profile_id))
            return {"hit": False, "note": "önbellek dosyası yok ya da hash uyuşmuyor; kısmi dosya kullanılmaz"}
        return {"hit": True, "path": r["path"], "sha256": r["sha256"], "meta": r["meta_json"]}

    def scene_cache_put(self, profile_id: int, key: str, path: str, campaign_id: int | None = None, meta: dict | None = None) -> dict:
        self._profile(profile_id)
        if campaign_id is not None:
            self._campaign(profile_id, campaign_id)
        p = Path(path)
        if not p.is_absolute():
            p = self.data_dir / p
        if not p.exists() or p.stat().st_size == 0:
            raise AdMemoryError("yalnızca bitmiş ve doğrulanmış dosya önbelleğe alınır")
        try:  # 2.10.3: başka profilin dosyası bu profilin önbelleğine yazılmaz (profil yalıtımı, 2.3)
            p.resolve().relative_to(self.profile_dir(profile_id).resolve())
        except ValueError:
            raise AdMemoryError(f"önbellek dosyası bu profilin klasöründe değil: {p}") from None
        sha = sha256_file(p)
        with self.tx():
            # anahtar profil kapsamında tekildir (migration 010): aynı anahtarı yazan başka profil bu kaydı değiştirmez
            self.ex("""INSERT INTO scene_cache(key,profile_id,campaign_id,path,sha256,meta_json,created_at) VALUES(?,?,?,?,?,?,?)
                       ON CONFLICT(profile_id, key) DO UPDATE SET campaign_id=excluded.campaign_id, path=excluded.path, sha256=excluded.sha256,
                       meta_json=excluded.meta_json, created_at=excluded.created_at""",
                    (key, profile_id, campaign_id, str(p), sha, jdump(meta), now_iso()))
        return {"key": key, "sha256": sha}

    # --- malzeme ve çekim kütüphanesi (5.4, 5.5) ------------------------------------
    def asset_register(self, profile_id: int, kind: str, path: str, campaign_id: int | None = None,
                       product_id: int | None = None, source: str | None = None, shot_no: str | None = None,
                       score: dict | None = None, best_ranges: list | None = None, tags: list[str] | None = None,
                       audio: dict | None = None, people: list | None = None, meta: dict | None = None,
                       notes: str | None = None) -> dict:
        self._profile(profile_id)
        if campaign_id is not None:
            self._campaign(profile_id, campaign_id)
        if product_id is not None:
            self._product(profile_id, product_id)
        p = Path(path)
        if not p.is_absolute():
            p = self.data_dir / p
        if not p.exists():
            raise AdMemoryError(f"varlık dosyası yok: {p}")
        p = self._asset_home(profile_id, p)
        sha = sha256_file(p)
        with self.tx():
            ex = self.q1("SELECT * FROM assets WHERE profile_id=? AND sha256=?", (profile_id, sha))
            vals = {"kind": kind, "path": str(p), "source": source, "shot_no": shot_no, "score_json": jdump(score),
                    "best_ranges_json": jdump(best_ranges), "tags": ",".join(tags) if tags else None, "audio_json": jdump(audio),
                    "people_json": jdump(people), "meta_json": jdump(meta), "notes": notes,
                    "campaign_id": campaign_id, "product_id": product_id}
            if ex:
                upd = {k: v for k, v in vals.items() if v is not None}
                if upd:
                    self.ex(f"UPDATE assets SET {', '.join(f'{k}=?' for k in upd)} WHERE id=?", (*upd.values(), ex["id"]))
                aid = ex["id"]
            else:
                cols = ["profile_id", "sha256", "created_at", *vals.keys()]
                aid = self.ex(f"INSERT INTO assets({', '.join(cols)}) VALUES({', '.join('?' * len(cols))})",
                              (profile_id, sha, now_iso(), *vals.values())).lastrowid
        return self.q1("SELECT * FROM assets WHERE id=?", (aid,))

    def _asset_home(self, profile_id: int, p: Path) -> Path:
        """2.10.9 (profil yalıtımı, 2.3): başka bir profilin klasöründeki dosya bu profile kaydedilmez. Profil klasörlerinin dışından
        (ör. kullanıcının seçtiği ham dosya) gelen dosya bu profilin giriş klasörüne (inbox/) kopyalanır ve kopya kaydedilir; böylece
        kayıt hiçbir zaman başka bir müşterinin dosyasını göstermez."""
        rp = p.resolve()
        own = self.profile_dir(profile_id).resolve()
        if rp == own or own in rp.parents:
            return p
        root = (self.data_dir / "profiles").resolve()
        if root in rp.parents:
            raise AdMemoryError(f"dosya başka bir profilin klasöründe: {p}. Bu profile ait dosyayı ver ya da kullanıcıdan dosyayı bu "
                                "marka için yeniden seçmesini iste")
        inbox = own / "inbox"
        inbox.mkdir(parents=True, exist_ok=True)
        sha = sha256_file(rp)
        dest = inbox / f"{sha[:12]}-{rp.name}"
        if not dest.exists() or sha256_file(dest) != sha:
            tmp = dest.with_name(dest.name + ".part")
            shutil.copy2(rp, tmp)
            os.replace(tmp, dest)
        return dest

    def asset_query(self, profile_id: int, scope: str = "campaign", campaign_id: int | None = None, kind: str | None = None,
                    tag: str | None = None, shot_no: str | None = None, min_score: float | None = None, limit: int = 200) -> dict:
        self._profile(profile_id, allow_archived=True)
        if scope not in ("campaign", "profile"):
            raise AdMemoryError("scope: campaign | profile (profile = çekim kütüphanesi, 5.5)")
        sql = "SELECT * FROM assets WHERE profile_id=?"
        args: list[Any] = [profile_id]
        if scope == "campaign":
            if campaign_id is None:
                raise AdMemoryError("scope=campaign için campaign_id")
            self._campaign(profile_id, campaign_id)
            sql += " AND campaign_id=?"
            args.append(campaign_id)
        if kind:
            sql += " AND kind=?"
            args.append(kind)
        if tag:
            sql += " AND (','||tags||',') LIKE ?"
            args.append(f"%,{tag},%")
        if shot_no:
            sql += " AND shot_no=?"
            args.append(shot_no)
        rows = self.qa(sql + " ORDER BY id LIMIT ?", (*args, int(limit)))
        if min_score is not None:
            rows = [r for r in rows if (r["score_json"] or {}).get("overall", 0) >= min_score]
        for r in rows:
            used = r["used_in_json"] or []
            r["used_as_opening"] = [u for u in used if u.get("role") == "opening"]
        return {"assets": rows, "count": len(rows)}

    def asset_mark_used(self, profile_id: int, asset_id: int, creative_key: str, role: str = "body") -> dict:
        a = self.q1("SELECT * FROM assets WHERE id=? AND profile_id=?", (int(asset_id), profile_id))
        if not a:
            raise AdMemoryError("varlık bu profile ait değil")
        used = a["used_in_json"] or []
        if not any(u.get("creative_key") == creative_key and u.get("role") == role for u in used):
            used.append({"creative_key": creative_key, "role": role, "at": now_iso()})
        with self.tx():
            self.ex("UPDATE assets SET used_in_json=? WHERE id=?", (jdump(used), a["id"]))
        return {"asset_id": a["id"], "used_in": used}

    # --- kreatifler (5.16, 5.18) ------------------------------------------------------
    def creative_register(self, profile_id: int, campaign_id: int, cycle_id: int, file_path: str, delivery_role: str,
                          edit_plan_id: int | None = None, style_direction: str | None = None, music_bpm: float | None = None,
                          ai_share: float = 0.0, features: dict | None = None, duration_s: float | None = None) -> dict:
        c = self._campaign(profile_id, campaign_id)
        cy = self._cycle(profile_id, cycle_id, campaign_id)
        p = Path(file_path)
        if not p.is_absolute():
            p = self.data_dir / p
        if not p.exists():
            raise AdMemoryError(f"dosya yok: {p}")
        self._assert_not_other_profile(profile_id, p, "kreatif dosyası")  # 2.10.20
        if edit_plan_id is not None:
            errs = self._plan_consent_errors(profile_id, edit_plan_id)
            if errs:
                raise AdMemoryError("kreatif kaydedilmedi: " + " | ".join(errs[:6]))
        parsed = naming.parse_file_name(p.name)
        if not parsed:
            raise AdMemoryError(f"dosya adı adlandırma kuralına uymuyor (5.18): {p.name}")
        if parsed["cycle"] != f"c{cy['cycle']}":
            raise AdMemoryError(f"dosya adı turu ({parsed['cycle']}) bu tur (c{cy['cycle']}) değil")
        if delivery_role not in ("test", "reserve"):
            raise AdMemoryError("delivery_role: test | reserve")
        concept = self.q1("SELECT * FROM concepts WHERE cycle_id=? AND code=?", (cy["id"], parsed["concept"]))
        hook = self.q1("SELECT * FROM hooks WHERE concept_id=? AND code=?", (concept["id"], parsed["hook"])) if concept else None
        feats = self._validate_features(profile_id, features)
        if concept and concept["competitive_role"]:
            feats = {**feats, "competitive_role": concept["competitive_role"]}
        sha = sha256_file(p)
        key = parsed["creative_key"]
        with self.tx():
            ex = self.q1("SELECT * FROM creatives WHERE campaign_id=? AND creative_key=? AND format=? AND card_index=?",
                         (c["id"], key, parsed["format"], parsed["card_index"]))
            if ex:
                if ex["sha256"] != sha:
                    raise AdMemoryError(f"{key}/{parsed['format']} farklı içerikle zaten kayıtlı; üzerine yazılmaz, yeni revizyon (r{int(parsed['rev'][1:]) + 1}) açın (5.18)")
                return {**ex, "idempotent": True}
            if delivery_role == "test":
                if hook and hook["reserve"]:
                    raise AdMemoryError(f"hook {parsed['concept']}/{parsed['hook']} S03'te yedek seçildi: keşifte konsept başına tek test "
                                        "açılışı olur (4.3); bu çıktı 'reserve' olarak kaydedilmeli ya da hook rolü S03'te değiştirilmeli")
                keys = {r["creative_key"] for r in self.qa("SELECT DISTINCT creative_key FROM creatives WHERE cycle_id=? AND delivery_role='test'", (cy["id"],))}
                keys.add(key)
                bp = jload(cy["budget_plan_json"], {}) or {}
                cap = bp.get("allowed_test_ads")
                if cap is not None and len(keys) > int(cap):
                    raise AdMemoryError(f"test reklamı tavanı aşılıyor ({len(keys)} > {cap}); bu çıktı 'reserve' olarak kaydedilmeli (5.16, 6.3)")
            cid = self.ex("""INSERT INTO creatives(campaign_id,cycle_id,concept_id,hook_id,edit_plan_id,creative_key,file_path,file_name,sha256,
                             media_type,source_variant,card_index,delivery_role,duration_s,format,style_direction,music_bpm,has_vo,ai_share,
                             features_json,taxonomy_version,revision,created_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                          (c["id"], cy["id"], concept["id"] if concept else None, hook["id"] if hook else None, edit_plan_id, key,
                           str(p), p.name, sha, parsed["media"], parsed["source"], parsed["card_index"], delivery_role,
                           duration_s if duration_s is not None else (None if parsed["duration"] == "na" else float(parsed["duration"])),
                           parsed["format"], style_direction, music_bpm, 1 if parsed["vo"] == "vo" else 0, float(ai_share),
                           jdump(feats), self._taxonomy()["taxonomy_version"], int(parsed["rev"][1:]), now_iso())).lastrowid
        return self.q1("SELECT * FROM creatives WHERE id=?", (cid,))

    def creative_list(self, profile_id: int, campaign_id: int, cycle_id: int | None = None) -> dict:
        self._campaign(profile_id, campaign_id)
        sql = "SELECT * FROM creatives WHERE campaign_id=?"
        args: list[Any] = [campaign_id]
        if cycle_id is not None:
            sql += " AND cycle_id=?"
            args.append(cycle_id)
        return {"creatives": self.qa(sql + " ORDER BY creative_key, format, card_index", tuple(args))}

    def creative_set_qc(self, profile_id: int, campaign_id: int, creative_ids: list[int], status: str, report_path: str | None = None) -> dict:
        self._campaign(profile_id, campaign_id)
        if status not in ("passed", "failed", "pending"):
            raise AdMemoryError("status: passed | failed | pending")
        if status == "passed" and not report_path:
            raise AdMemoryError("QC 'passed' kaydı QC raporu yolunu ister")
        if status == "passed":  # 2.10.9: son pakete girmeden izinler yeniden denetlenir
            for cid in creative_ids:
                cr = self.q1("SELECT id, edit_plan_id FROM creatives WHERE id=? AND campaign_id=?", (int(cid), campaign_id))
                errs = self._plan_consent_errors(profile_id, cr["edit_plan_id"]) if cr and cr["edit_plan_id"] else []
                if errs:
                    raise AdMemoryError(f"kreatif {cid} QC'den geçirilemez: " + " | ".join(errs[:6]))
        with self.tx():
            n = 0
            for cid in creative_ids:
                n += self.ex("UPDATE creatives SET qc_status=? WHERE id=? AND campaign_id=?", (status, int(cid), campaign_id)).rowcount
        return {"updated": n, "status": status, "report": report_path}

    def creative_to_reserve(self, profile_id: int, campaign_id: int, cycle_id: int, creative_key: str, reason: str,
                            approval_text: str = "", session_id: str | None = None) -> dict:
        """2.10.21: son kontrolde düzeltilemeyen bir test reklamını (bütün formatlarıyla) yedeğe alır; kalan hazır reklamlarla S13 kapısı
        geçilebilir. Önceden son kontrol mesajı "hazır olanlarla devam edelim mi?" diye soruyor ama sunucu tek kalan reklamda kapıyı
        kilitliyordu ve rolü değiştiren bir araç yoktu. Onay kullanıcının kendi mesajından alınır; S13 kapısıyla aynı "evet" geçer
        (aynı grup). Yayından sonra ya da turda başka test reklamı kalmayacaksa yapılmaz."""
        c = self._campaign(profile_id, campaign_id)
        cy = self._cycle(profile_id, cycle_id, campaign_id)
        if cy["launched_at"]:
            raise AdMemoryError("tur yayına alındı; yayından sonra reklamın rolü değişmez")
        if not (reason and reason.strip()):
            raise AdMemoryError("yedeğe alma nedeni (reason) yazılmalı (ör. son kontrolde düzeltilemeyen sorun)")
        rows = self.qa("SELECT id FROM creatives WHERE cycle_id=? AND creative_key=? AND delivery_role='test'", (cy["id"], creative_key))
        if not rows:
            raise AdMemoryError(f"bu turda {creative_key} anahtarlı test reklamı yok")
        left = self.q1("SELECT COUNT(DISTINCT creative_key) AS n FROM creatives WHERE cycle_id=? AND delivery_role='test' AND creative_key!=?",
                       (cy["id"], creative_key))["n"]
        if not left:
            raise AdMemoryError("turda başka test reklamı kalmıyor; bu reklam düzeltilmeli ya da tur yeniden planlanmalı")
        if not session_id and not (approval_text and approval_text.strip()):
            raise AdMemoryError("yedeğe alma kullanıcının açık onayını ister")
        run = self.q1("SELECT finished_at FROM stage_runs WHERE cycle_id=? AND stage='S13' AND status='done' ORDER BY output_version DESC LIMIT 1",
                      (cy["id"],))
        approval_text = self._user_approval(session_id, approval_text, run["finished_at"] if run else None, profile_id=profile_id,
                                            group=f"qc:{cy['id']}")
        with self.tx():
            for r in rows:
                self.ex("UPDATE creatives SET delivery_role='reserve' WHERE id=?", (r["id"],))
            self._decision_insert(profile_id, c["id"], cy["id"], None, None, "S13", "rol", f"reserve:{creative_key}",
                                  f"{reason.strip()} — kullanıcı: «{approval_text.strip()}»", "user")
        return {"creative_key": creative_key, "moved": len(rows), "test_left": left,
                "note": "Yedeğe alınan reklam bu turda yayınlanmaz; sonraki turda düzeltilip denenebilir. Birincil hipotezin karşılaştırma "
                        "çiftindeyse bu turda o karşılaştırma yapılamaz: kullanıcıya söyle."}

    # --- ücretli üretim (9.1) --------------------------------------------------------
    def generation_hash(self, tool_name: str, params: dict, input_file_hashes: dict | None = None) -> dict:
        return {"params_hash": hashing.params_hash(tool_name, params, None, input_file_hashes),
                "canonical": hashing.canonical_params(tool_name, params, None, input_file_hashes),
                "count": hashing.generation_count(tool_name, params)}

    def generation_log(self, profile_id: int, campaign_id: int, cycle_id: int | None, tool_name: str, params: dict,
                       estimate_credits: float | None, provider: str = "elevenlabs", model: str | None = None,
                       kind: str | None = None, input_file_hashes: dict | None = None, new_take: bool = False,
                       flow_snapshot_sha256: str | None = None) -> dict:
        self._campaign(profile_id, campaign_id)
        if cycle_id is not None:
            self._cycle(profile_id, cycle_id, campaign_id)
        classes = hashing.load_tool_classes()
        bare = hashing.bare_tool_name(tool_name)
        if bare not in classes["paid"]:
            raise AdMemoryError(f"{bare} ücretli araç listesinde değil; generations kaydı ücretli çağrılar içindir")
        if estimate_credits is None:
            raise AdMemoryError("önce estimate_only ile fiyat alınır; tahmin olmadan kayıt açılmaz (9.1)")
        if bare == "creative_run_flow_nodes" and not flow_snapshot_sha256:
            raise AdMemoryError("flow düğümü çalıştırma için creative_get_flow ile alınan flow görüntüsünün hash'i (flow_snapshot_sha256) gerekir")
        h = hashing.params_hash(tool_name, params, classes, input_file_hashes)
        with self.tx():
            rows = self.qa("SELECT * FROM generations WHERE campaign_id=? AND params_hash=? ORDER BY request_no", (campaign_id, h))
            open_rows = [r for r in rows if r["status"] in ("running", "unknown")]
            if open_rows:
                return {**open_rows[-1], "blocked": True,
                        "note": "aynı talep sürüyor ya da sonucu belirsiz; otomatik yeniden çağrı yok, önce uzlaştırma (9.1)"}
            last = rows[-1] if rows else None
            if last and last["status"] == "estimated":
                self.ex("UPDATE generations SET estimate_credits=?, estimate_approved=0, approved_at=NULL, updated_at=? WHERE id=?",
                        (float(estimate_credits), now_iso(), last["id"]))
                return {**self.q1("SELECT * FROM generations WHERE id=?", (last["id"],)), "note": "tahmin güncellendi; önceki onay geçersiz"}
            if last and last["status"] == "completed" and not new_take:
                return {**last, "blocked": True, "note": "bu talep tamamlanmış; dosya yeniden indirilebilir. Gerçekten yeni alım için new_take=true, yeni tahmin ve yeni onay"}
            req = (last["request_no"] + 1) if last else 1
            params_store = dict(params)
            if flow_snapshot_sha256:
                params_store["__flow_snapshot_sha256"] = flow_snapshot_sha256
            call_h = hashing.params_hash(tool_name, params, classes)  # hook'un gördüğü gerçek çağrı (dosya hash'leri hariç)
            gid = self.ex("""INSERT INTO generations(profile_id,campaign_id,cycle_id,provider,model,kind,tool_name,prompt,params_json,params_hash,
                             call_hash,input_files_json,request_no,estimate_credits,status,updated_at,created_at)
                             VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?, 'estimated', ?, ?)""",
                          (profile_id, campaign_id, cycle_id, provider, model or params.get("model_id"), kind or classes["paid"][bare]["kind"],
                           bare, params.get("prompt"), jdump(params_store), h, call_h, jdump(input_file_hashes) if input_file_hashes else None,
                           req, float(estimate_credits), now_iso(), now_iso())).lastrowid
        return self.q1("SELECT * FROM generations WHERE id=?", (gid,))

    def generation_approve(self, profile_id: int, generation_id: int, approved_max_credits: float, count: int,
                           approval_text: str, approval_scope: dict, session_id: str | None = None) -> dict:
        g = self.q1("SELECT * FROM generations WHERE id=?", (int(generation_id),))
        if not g or g["profile_id"] != int(profile_id):
            raise AdMemoryError("üretim kaydı bu profile ait değil")
        if g["status"] != "estimated":
            raise AdMemoryError(f"yalnızca tahmin aşamasındaki kayıt onaylanır (durum: {g['status']})")
        if not session_id and (not approval_text or not approval_text.strip()):
            raise AdMemoryError("maliyet onayı kullanıcının açık ifadesini ister")
        params = jload(g["params_json"], {}) if isinstance(g["params_json"], str) else g["params_json"]
        n = hashing.generation_count(g["tool_name"], {k: v for k, v in params.items() if not k.startswith("__")})
        if int(count) != n:
            raise AdMemoryError(f"onaylanan adet ({count}) çağrının adediyle ({n}) aynı olmalı")
        if float(approved_max_credits) < float(g["estimate_credits"] or 0):
            raise AdMemoryError("onaylanan azami kredi tahminin altında")
        lic = (approval_scope or {}).get("license") or {}
        if not (lic.get("source") and lic.get("checked_at") and lic.get("scope")):
            raise AdMemoryError("ticari kullanım hakkı kontrolü (kaynak, tarih, kapsam) onay kapsamına yazılmalı (bölüm 10)")
        if (approval_scope or {}).get("contains_personal_data") and not (approval_scope or {}).get("processing_permission_ref"):
            raise AdMemoryError("kişisel veri içeren girdi için işleme/aktarım dayanağı referansı gerekir (yükleme öncesi izin kapısı, bölüm 10)")
        # 2.10.7: onay kullanıcının tahmin gösterildikten sonra yazdığı mesajından alınır; mesajda sayı varsa azami krediyle aynı olmalı
        approval_text = self._user_approval(session_id, approval_text, g["updated_at"], number=float(approved_max_credits),
                                           profile_id=profile_id)
        scope = {**approval_scope, "approved_max_credits": float(approved_max_credits), "count": int(count),
                 "approval_text": approval_text, "params_hash": g["params_hash"], "request_no": g["request_no"],
                 "estimate_credits": float(g["estimate_credits"] or 0)}
        with self.tx():
            # 2.10.7: onay okunan tahmine bağlıdır. Bu arada başka bir oturum fiyatı değiştirdiyse (updated_at/estimate_credits farklı)
            # onay yazılmaz; önceden yeni fiyatın üstüne eski tavanla onay yazılabiliyordu.
            cur = self.ex("""UPDATE generations SET estimate_approved=1, approved_at=?, approval_scope_json=?, updated_at=?
                             WHERE id=? AND status='estimated' AND estimate_credits IS ? AND updated_at IS ?""",
                          (now_iso(), jdump(scope), now_iso(), g["id"], g["estimate_credits"], g["updated_at"]))
            if cur.rowcount != 1:
                raise AdMemoryError("tahmin bu arada değişti (başka bir oturum yeni fiyat yazmış olabilir); yeni fiyatı kullanıcıya göster "
                                    "ve yeniden onay al")
        return {**self.q1("SELECT * FROM generations WHERE id=?", (g["id"],)),
                "note": "Onay tek kullanımlıktır; gerçek çağrıdan hemen önce cost_guard rezervasyonu alır."}

    def generation_reserve(self, campaign_id: int, call_hash: str, tool_use_id: str | None) -> dict:
        """cost_guard'ın kullandığı tek yazma: estimated → running, onay tüketilir (7.4 istisnası). MCP aracı değildir.
        Eşleşme gerçek çağrının kanonik hash'iyle (call_hash; girdi dosyası hash'leri hook'ta bilinemez)."""
        with self.tx():
            rows = self.qa("SELECT * FROM generations WHERE campaign_id=? AND COALESCE(call_hash, params_hash)=? ORDER BY id DESC",
                           (int(campaign_id), call_hash))
            if not rows:
                return {"ok": False, "reason": "bu çağrı için tahmin/onay kaydı yok (estimate_only → generation_log → onay)"}
            g = rows[0]
            if g["status"] in ("running", "unknown"):
                return {"ok": False, "reason": f"aynı talep {g['status']}: otomatik tekrar yok, önce uzlaştırma"}
            if g["status"] == "completed":
                return {"ok": False, "reason": "aynı talep tamamlanmış; yeni alım için yeni tahmin ve onay"}
            if g["status"] != "estimated" or not g["estimate_approved"]:
                return {"ok": False, "reason": "onay yok ya da tüketilmiş"}
            # 2.10.7: onay fiyata, süreye ve tek bir tahmine bağlıdır
            scope = jload(g["approval_scope_json"], {}) if isinstance(g["approval_scope_json"], str) else (g["approval_scope_json"] or {})
            cap = scope.get("approved_max_credits")
            if cap is None or float(g["estimate_credits"] or 0) > float(cap):
                return {"ok": False, "reason": f"güncel tahmin ({g['estimate_credits']}) onaylanan üst sınırı ({cap}) aşıyor: yeni onay gerekir"}
            from .approval import APPROVAL_TTL_MIN
            at, now = parse_iso(g["approved_at"]), parse_iso(now_iso())
            if at is None or (now - at).total_seconds() > APPROVAL_TTL_MIN * 60:
                return {"ok": False, "reason": f"onayın süresi doldu ({APPROVAL_TTL_MIN} dakika): fiyat yeniden alınıp kullanıcıya sorulmalı"}
            others = [r for r in rows[1:] if r["status"] == "estimated"]
            if others:
                return {"ok": False, "reason": "bu çağrı için birden çok açık fiyat kaydı var; hangisinin geçerli olduğu belli değil. Eski kayıtları "
                                               "generation_update(status='failed') ile kapatıp tek tahminle yeniden onay alın"}

            cur = self.ex("UPDATE generations SET status='running', estimate_approved=0, tool_use_id=?, updated_at=? WHERE id=? AND status='estimated' AND estimate_approved=1",
                          (tool_use_id, now_iso(), g["id"]))
            if cur.rowcount != 1:
                return {"ok": False, "reason": "eşzamanlı çağrı rezervasyonu aldı"}
        return {"ok": True, "generation_id": g["id"]}

    TRANSITIONS = {"estimated": {"failed"}, "running": {"completed", "failed", "unknown"}, "unknown": {"completed", "failed"},
                   "completed": set(), "failed": set()}

    def generation_update(self, profile_id: int, generation_id: int, status: str | None = None,
                          provider_request_id: str | None = None, flow_id: str | None = None, session_ids: list | None = None,
                          cost_credits: float | None = None, output_path: str | None = None, error: dict | None = None,
                          accepted: bool | None = None, evidence: str | None = None) -> dict:
        g = self.q1("SELECT * FROM generations WHERE id=?", (int(generation_id),))
        if not g or g["profile_id"] != int(profile_id):
            raise AdMemoryError("üretim kaydı bu profile ait değil")
        if status and status != g["status"]:
            if status not in self.TRANSITIONS.get(g["status"], set()):
                raise AdMemoryError(f"geçersiz durum geçişi {g['status']} → {status}")
            if g["status"] == "unknown" and not evidence:
                raise AdMemoryError("belirsiz kaydın çözümü sağlayıcı kaydına dayalı kanıt ister (9.1)")
            if status == "failed" and g["status"] == "running" and (error or {}).get("kind") in ("timeout", "disconnect", "session_closed"):
                raise AdMemoryError("bağlantı kesilmesi/zaman aşımı sağlayıcının işi kabul etmediğini kanıtlamaz: kayıt 'unknown' olur (9.1)")
        if output_path:
            op = Path(output_path)
            if not op.is_absolute():
                op = self.data_dir / op
            if not op.exists():
                raise AdMemoryError(f"çıktı dosyası yok: {op}")
            self._assert_not_other_profile(profile_id, op, "üretim çıktısı")  # 2.10.20
            output_path = str(op)
        sets = {"status": status, "provider_request_id": provider_request_id, "flow_id": flow_id,
                "session_ids_json": jdump(session_ids) if session_ids is not None else None, "cost_credits": cost_credits,
                "output_path": output_path, "error_json": jdump({**(error or {}), "evidence": evidence}) if (error or evidence) else None,
                "accepted": (1 if accepted else 0) if accepted is not None else None}
        sets = {k: v for k, v in sets.items() if v is not None}
        if not sets:
            return g
        sets["updated_at"] = now_iso()
        with self.tx():
            self.ex(f"UPDATE generations SET {', '.join(f'{k}=?' for k in sets)} WHERE id=?", (*sets.values(), g["id"]))
        return self.q1("SELECT * FROM generations WHERE id=?", (g["id"],))

    def generation_find(self, profile_id: int, campaign_id: int | None = None, params_hash: str | None = None,
                        status: str | None = None, kind: str | None = None) -> dict:
        self._profile(profile_id, allow_archived=True)
        sql = "SELECT * FROM generations WHERE profile_id=?"
        args: list[Any] = [profile_id]
        for col, v in (("campaign_id", campaign_id), ("params_hash", params_hash), ("status", status), ("kind", kind)):
            if v is not None:
                sql += f" AND {col}=?"
                args.append(v)
        return {"generations": self.qa(sql + " ORDER BY id DESC LIMIT 200", tuple(args))}

    def generations_reconcile_due(self, profile_id: int, older_than_min: int = 30) -> dict:
        rows = self.qa("SELECT * FROM generations WHERE profile_id=? AND status IN ('running','unknown') ORDER BY id", (profile_id,))
        due = []
        for r in rows:
            age = (utcnow() - parse_iso(r["updated_at"])).total_seconds() / 60
            if r["status"] == "unknown" or age >= older_than_min:
                due.append({**r, "age_min": round(age, 1),
                            "how": "creative_get_flow_run_status / creative_get_flow ile salt okuma; tamamlanmışsa dosyayı bağla, sürüyorsa bekle, "
                                   "sağlayıcı kabul etmediyse 'failed' + kanıt; işlem kimliği yoksa kullanıcı sağlayıcı panelinden kontrol eder"})
        return {"due": due}

    def cost_summary(self, profile_id: int, campaign_id: int | None = None, cycle_id: int | None = None) -> dict:
        self._profile(profile_id, allow_archived=True)
        sql = """SELECT kind, model, status, COUNT(*) AS n, SUM(estimate_credits) AS est, SUM(cost_credits) AS cost
                 FROM generations WHERE profile_id=?"""
        args: list[Any] = [profile_id]
        if campaign_id is not None:
            sql += " AND campaign_id=?"
            args.append(campaign_id)
        if cycle_id is not None:
            sql += " AND cycle_id=?"
            args.append(cycle_id)
        rows = self.qa(sql + " GROUP BY kind, model, status ORDER BY kind", tuple(args))
        spent = sum((r["cost"] or 0) for r in rows if r["status"] == "completed")
        return {"rows": rows, "spent_credits": spent,
                "note": "Yerel render ve kod efektleri sağlayıcı kredisi harcamaz; tahmin ile gerçekleşen sapması üretim hafızasına yazılır (8.5)."}


def _all_bofu_warning(sel: list[dict], test_codes: set) -> list[str]:
    """Huni uyarısı (2.10.24): normal turda bütün test fikirleri "almaya yakın" (bofu) kişiye konuşuyorsa söylenir; engel değildir.
    Aşama kimin göreceğini belirlemez (tek geniş sette Meta seçer); reklamı görenlerin çoğu ürünü ilk kez görüyorsa hepsinin "hemen al"
    demesi mesajda boşluk bırakır. Ucuz, düşünmeden alınan ürünlerde ya da tekrar alımda bilerek seçilebilir: kullanıcı devam edebilir.
    Mesaj kartı olmayan ya da aşaması yazılmamış fikir varsa hesap yapılmaz (eksik kart zaten S03 engelidir)."""
    stages = []
    for k in sel:
        if k["code"] not in test_codes:
            continue
        msg = k.get("message_json")
        msg = msg if isinstance(msg, dict) else jload(msg, None)
        stages.append(msg.get("stage") if isinstance(msg, dict) else None)
    if len(stages) < 2 or any(st is None for st in stages) or any(st != "bofu" for st in stages):
        return []
    return ["Bu turdaki bütün reklamlar satın almaya yakın kişiye konuşuyor. Reklamı görenlerin çoğu ürünü ilk kez görüyor olabilir; "
            "birinin ürünü tanıtmasını ya da ne işe yaradığını göstermesini öneririm. Ürün ucuzsa, düşünmeden alınıyorsa ya da "
            "alıcılar seni zaten tanıyorsa böyle devam edebilirsin."]
