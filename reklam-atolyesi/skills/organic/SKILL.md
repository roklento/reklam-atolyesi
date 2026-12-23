---
name: organic
description: "reklam-atolyesi organik destek — reklam için çekilip kullanılmamış iyi kliplerden, kazanan reklamlardan ve konuşma çekimlerinden organik paylaşım adayları, ürün türüne göre ayrı organik içerik fikirleri (yapılış, çalışma yeri, sık gelen soru), haftalık takvim, açıklama taslakları ve yorum cevap taslakları. Paylaşım ve gönderim yapılmaz; reklam kararlarına girmez."
---

# organic — Organik destek (1.5.0)

## Amaç
Reklamın getirdiği kişi profilde canlı, güven veren bir hesap görmeli. Her çekimde reklama girmeyen iyi anlar kalır; bunlar az emekle
organik paylaşıma dönüşür. Modül adayları seçer, sıralar, takvime koyar; paylaşımı kullanıcı yapar.

**Sınırlar:** Instagram'a paylaşım yapılmaz, zamanlanmaz. Organik sonuçlar (beğeni/yorum) reklam hükümlerine, önsellere ve
playbook'a girmez (farklı dağıtım, erişim bu bağlantıda yok). Kişili klip izinsizse aday olmaz.

**Yapılmaz (2.10.24, değişmez):** takipçi satın alma ya da satın almayı önerme; takip et/bırak, otomatik yorum, otomatik beğeni ya da
otomatik mesaj kuran araç veya yöntem; başka hesaplara toplu yorum. "Takip et, kazan" çekilişi varsayılan yöntem olarak önerilmez;
kullanıcı kendisi isterse Instagram'ın tanıtım kuralları hatırlatılır ve ölçüt yine takipçi değil gelen mesaj ve satıştır. Organik
işin ölçütü takipçi sayısı değildir: profilden, gönderiden, yorumdan ya da hikâyeden gelen konuşma ve satıştır (`dm-sales`
`source="organic"` + `source_detail`; `dm_summary` → `by_source`).

## Ön koşul
Aktif profil; çekim kütüphanesinde analiz edilmiş klipler (S07) ya da koçluk analizi. Profil kontrolü önerilir (`profile-check`).

## Girdiler ve bağlam paketi
`asset_query(profile_id, scope="profile", kind="footage")`, son koçluk analizi JSON'u (varsa), `analysis/speech/*.transcript.json`
(varsa), marka sesi, ürün kartı (kanıtlanabilir iddialar), `profile-check` sonucu (sıklık önerisi için).

## Kullanılan hazır skill'ler ve OVERRIDES
Yok.

## Adımlar
1. **Adaylar:** `asset_query` sonucu `analysis/organic/assets.json` olarak yazılır →
   `PY PR/scripts/organic/candidates.py --assets analysis/organic/assets.json [--analysis reports/c<n>-analysis-v<k>.json]
   [--speech-dir analysis/speech] --consent analysis/organic/consent.json --per-week <2–4> --start <tarih>
   [--product-type physical|handmade|digital|service] [--seasonal] --out analysis/organic/organik.json`
   (`consent.json` = `consent_query(profile_id)` sonucu: izni olmayan ya da **geri çekilmiş** kişili klipler aday olmaz).
   Sıra: kazanan reklam (koçlukta "büyüt/tut" + kanıt) → konuşma çekimi (en az 12 sözcük) → kullanılmamış klip (puan ≥ 0,6, aralık
   ≥ 3 sn). Elenenler gerekçesiyle sayılır (reklamda kullanıldı, düşük puan, izinsiz kişi, kısa).
1a. **Ayrı organik fikirler (2.10.25):** reklam kliplerinden kendiliğinden çıkmayan, güven veren içerikler. Ürün türü kayıttan güvenle
   ayrılmaz: ürün hizmetse (`products.kind="service"`) `service`; değilse kullanıcıya bir kez sorulur: "Ürünün el yapımı mı, hazır
   (fabrika) ürünü mü, yoksa dijital mi?" Cevap profile hafızasına yazılır, tekrar sorulmaz. Sezonluk ürün için `--seasonal`. Betik
   türe göre fikir listesi verir (`ideas`: el yapımında yapılış ve çalışma yeri, hazır üründe yakın plan ayrıntı ve kullanım anı,
   dijitalde ekran kaydı ve kullanım ipucu, hizmette işin yapılışı ve ekip; hepsinde sık gelen soru ve kamera arkası). Fikirler yeni
   çekim ister: mevcut klipler takvimi doldurmuyorsa boş günlere girer (`needs_shoot`). Her fikir kullanıcıya üç bilgiyle söylenir:
   ne çekilir, neden güven verir, kaç saniye. Kişi görünüyorsa izin alınır; iddia yalnızca ürün kartından; atölyesi olmayan işe atölye
   önerilmez (betik türe göre seçer). Bir sonraki reklam çekiminde aynı günde çekilebilecek 2–3 fikir, çekim rehberinin "Organik için
   kısa çekimler" bölümüne de girer (`shoot-guide`).
2. **Biçim:** kullanılmamış klip → 7–15 sn dikey kısa video (`compose` hızlı yolu, efekt bütçesi düşük, altyazı `keyword`); konuşma →
   `asr_local.py cuts` ile temizlenmiş kısa anlatım; kazanan reklam → gönderi zaten profildeyse yeniden paylaşılmaz.
3. **Açıklama taslakları:** her aday için 1 taslak: ilk cümle ne gösterdiği, tek yönlendirme (profildeki bağlantı / DM / randevu), 3–5
   etiket; yalnızca ürün kartındaki kanıtlanabilir iddialar; düzenlenen sektörde (`service_json.regulated_sector`) ref-legal-tr-meta
   kuralları. Taslaklar `PY PR/scripts/organic/caption_check.py --json analysis/organic/taslaklar.json [--keywords "…"]` ile
   denetlenir (2.2.0): akışta görünen ilk 125 karakter kutu olarak gösterilir (organik için resmi sayı yok, yerel varsayım), ilk satır
   bu sınırda bitmeli ve görünen kısımda somut bir şey (sayı, fiyat, süre) olmalı; en fazla 5 etiket; tek yönlendirme kanalı
   (bağlantı / DM / WhatsApp / randevu); görünmez karakterler temizlenir. Uyarılar düzeltilip taslaklar sohbette verilir, kaydedilmez.
4. **Takvim:** haftada 2–4 paylaşım (profil kontrolündeki sıklığa göre); tarih listesi kullanıcıya. Paylaşılan aday
   `asset_mark_used(profile_id, asset_id, creative_key="organic:<tarih>", role="organic")` ile işaretlenir (bir klip iki kez önerilmez).
4a. **Yorum cevap taslakları (2.10.25):** plugin yorum okumaz ve yorum yazmaz; bağlantı yalnızca yorum sayısını verir. Kullanıcı
   yorumları yapıştırır ya da ekran görüntüsünü verir. Yorum metinleri ve kullanıcı adları kaydedilmez, dosyaya yazılmaz; taslaklar
   yalnızca sohbette verilir, gönderimi kullanıcı yapar. Her yorum önce bir türe ayrılır, sonra türüne göre taslak yazılır:
   - **Satın almaya yakın soru** (fiyat, teslim süresi, kargo, stok, beden ya da ölçü, kişiselleştirme, toplu sipariş): kısa ve kibar
     açık cevap, bilinen gerçekle (fiyat satış sayfasıyla aynı, teslim ve stok ürün kartından; bilinmeyen `{{teslim süresi}}` gibi yer
     tutucuyla). Kişisel bilgi gereken her şey için mesaja davet: "Detayları mesajla yazabilir misin?" Bu yorumlar listenin başında
     gösterilir. Kişi mesaja geçerse konuşma `dm_thread_open(..., source="organic", source_detail="comment")` ile açılır (reklamın
     altındaki yorumdan geldiyse `source="ad"` ve kanıtı).
   - **Övgü ya da teşekkür:** kısa, samimi teşekkür; her övgüye aynı cümle yazılmaz.
   - **Şikâyet ya da sorun:** önce özür ya da anlayış, savunma ve tartışma yok, çözüm için mesaja davet; sipariş ayrıntısı ve kişisel
     bilgi açıkta istenmez. Ürün hakkında doğruluğu bilinmeyen bir iddiaya karşı iddia yazılmaz.
   - **Genel soru ya da sohbet:** kısa cevap; uygunsa profildeki bağlantıya yönlendirme.
   - **Reklam, spam ya da hakaret:** cevap yazılmaz; gizleme ya da silme kararı kullanıcınındır.
   Taslaklar marka sesiyle, tek bir sonraki adımla biter; sahte aciliyet, kanıtsız iddia, rakibi kötüleme yok (`ref-legal-tr-meta`).
   Düzenlenen sektörde (`service_json.regulated_sector`) sağlık ya da sonuç vaadi yazılmaz. Otomatik cevap ya da toplu cevap kurulmaz.
5. **İzleme:** sonraki profil kontrolünde organik paylaşımların beğeni/yorum ortancası türlere göre okunur; yalnızca organik planı
   ayarlamak için kullanılır.

## Çıktılar
`analysis/organic/organik.json` (adaylar, ayrı organik fikirler, elenenler, takvim), sohbette açıklama ve yorum cevap taslakları,
kullanılan kliplerin işareti.

## Kontroller
- Paylaşım yapılmadı; organik veri reklam kararlarına girmedi.
- İzinsiz kişili klip aday olmadı; iddialar ürün kartındakilerle sınırlı.
- Reklamda kullanılmış klip "kullanılmamış" diye önerilmedi.
- Organik fikirler ürün türüne uygun; tür bilinmiyorsa soruldu, tahmin edilmedi.
- Yorum metni ve kullanıcı adı kaydedilmedi; yorum taslaklarında bilinmeyen bilgi yer tutucuyla bırakıldı; gönderim kullanıcıda.

## Kapı mesajı
"Reklam dışındaki normal paylaşımların için N fikir çıkardım: K tanesi iyi sonuç veren reklamlardan, T tanesi müşteri
konuşmalarından, U tanesi henüz kullanılmamış videolardan. Ayrıca F fikir var; bunlar için kısa bir çekim gerekiyor. Bu hafta
için 3 paylaşım tarihi ve metin taslakları hazır. Hangilerini hazırlayayım? Gelen yorumlara cevap yazmamı istersen yorumları buraya
yapıştırabilirsin."
