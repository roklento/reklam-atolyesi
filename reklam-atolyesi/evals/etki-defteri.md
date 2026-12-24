# Etki defteri

Her sürümde neyi değiştirdiğimizi ve bunun ne işe yaradığını tek yerde tutar. Sonraki revizeye başlarken ilk okunan dosya budur:
daha önce bozduğu görülen bir değişiklik tekrar denenmez, işe yaradığı görülen bir biçim yeniden kullanılır.

**Kapalı vakalar (2.10.0):** `evals/kapali/` altındaki vakalar düzeltme yazarken açılmaz. Bir düzeltmenin gördüğümüz vakaların
dışında da işe yaradığını yalnızca onlar gösterir; açıp onlara göre düzeltme yapılırsa bu bilgi kaybolur. Ayrıntı:
`evals/README.md` "Kapalı vakalar".

## Nasıl yazılır

Her sürüm bir bölümdür. Bölümde üç şey olur:

1. **Değişiklikler:** değişen her bileşen için bir satır.
   - *Bileşen:* skill, kural (KURALLAR.md), hook, betik, ajan ya da sunucu aracı.
   - *Tür:* işleyiş (kapı, hook, araç, bütçe hesabı gibi nasıl çalıştığı) ya da uzman bilgisi (Meta kuralı, sektör, yasal liste,
     kreatif gibi ne bildiği).
   - *Etkilenen vaka ya da senaryo hücresi:* evals/vakalar/ adı ya da ürün × kullanıcı (ör. P4.U1).
   - *Gerekçe (2.10.0):* değişikliği ne istedi: bir saha imzası, bir vaka ya da bir revize. Gerekçe bir vaka adıysa, düzeltmenin o
     vakanın dışında hangi ürün × kullanıcı hücrelerine de uyduğu aynı hücrede yazılır. Yalnızca o vakaya uyan bir düzeltme genel
     kural değildir, yeniden yazılır.
   - *Gözlenen fark:* eval puanı (`kor_kiyas.py puan` sonucu: iyileşti / geriledi / fark yok), kör karşılaştırma sonucu ya da sahadaki
     gösterge; nereden görüldüğüyle. Puan "fark yok" diyorsa karar "yardım etti" yazılmaz.
   - *Harcama farkı (2.10.0):* `kor_kiyas.py puan` raporundaki harcama değişimi (ör. "+%12") ya da "ölçülmedi".
   - *Karar:* **yardım etti**, **bozdu**, **etkisiz** ya da **karışık**. Aynı sürümde birden çok bileşen birlikte değiştiyse ve hiçbir
     vaka birini tek başına ayırmıyorsa karar "karışık"tır. Uydurulmuş bir neden-sonuç, sonraki sürümleri yanlış yönlendirir.
   - Silinen bir bileşen için de satır yazılır ve karar sütununa **silindi** yazılır.
2. **Sahada:** `python evals/defter_oku.py <defterler>` raporunun 1. tablosundaki bu sürümün satırı. İlk müşteri defterleri gelene
   kadar boş kalır; geldikçe doldurulur.
3. **Ders (en fazla bir):** yalnızca değişiklik satırları destekliyorsa. *Ne zaman:* derslerin geçerli olduğu durumun biçimi (bu
   sürümün ayrıntısı değil). *Ne yap:* hangi bileşende ne yapılacağı. *Dayanak:* hangi satır(lar). *Güven:* yüksek, orta ya da düşük.
   Destek yoksa "ders yok" yazılır.

## Silmeye aday parçalar (2.10.0)

Revizeye başlarken `python evals/etki_ozeti.py` çalıştırılır. Betik bu dosyadaki tablolardan iki liste çıkarır:

- **Silmeye aday:** en az iki sürümde "etkisiz" diye yazılmış ve hiç "yardım etti" almamış bileşenler.
- **Ölçülmemiş:** üç ya da daha çok sürümde "ölçülecek" diye kalmış bileşenler. Bunlar ya ölçülür ya da etkisiz sayılır.

Betik hiçbir şeyi silmez. Silme kararı admin'indir. Silinen parça bu dosyaya "silindi" diye yazılır ve kör karşılaştırmayla bir şeyi
bozmadığı gösterilir.

## Yeni metin nereye konur

Bir revize yeni bir talimat getirdiğinde önce bu sıra denenir: **skill** (tetikleyicisi belli bir durum için) → **betik** (hep aynı
yapılan, kodla doğrulanabilen iş) → **ajan** (girdisi büyük, cevabı küçük ayrı bir iş) → **hook** (modelin atlayamaması gereken
kontrol) → **her zaman bağlamda duran metin** (KURALLAR.md özeti, en son ve yalnızca her oturum için geçerli kısa bir kural). Her
zaman duran metne bir satır eklenirse başka bir satır kısaltılır; CI özetin boyutunu denetler (`scripts/setup/ci_check.py`).

---

## 2.8.0 (2026-11-03): hata defteri ve geliştirme döngüsü

**Değişiklikler**

| Bileşen | Tür | Etkilenen vaka / hücre | Gerekçe | Gözlenen fark | Harcama farkı | Karar |
|---|---|---|---|---|---|---|
| `hooks/error_notify.py` | işleyiş | hata-sonrasi-defter-sorusu (P4.U1) | — (2.10.0 öncesi) | Müşteriye "sağlayıcınıza gönderin" yerine tek ve sade soru; oturumda bir kez soruluyor (`tests/test_customer_update.py`) | ölçülmedi | ölçülecek (vaka yeni) |
| `admem/s_feedback.py`, `admem/feedback.py` | işleyiş | geri-bildirim-paketi | — (2.10.0 öncesi) | Defter imza taşıyor (adım · ne oldu · kod · ürün × kullanıcı); anonimlik denetimi aynen geçiyor (`tests/test_v280_feedback_loop.py`) | ölçülmedi | yardım etti (test) |
| `skills/ref-system-map`, `hooks/menu.json`, KURALLAR K15 | uzman bilgisi | geri-bildirim-paketi | — (2.10.0 öncesi) | Müşteriye "paket/önizleme/dışa aktarma" yerine "hata defteri" | ölçülmedi | ölçülecek |
| `evals/defter_oku.py`, `evals/kor_kiyas.py` | işleyiş (admin) | — | — (2.10.0 öncesi) | Müşteri akışına girmez | ölçülmedi | — |

**Sahada:** ilk defterler gelince doldurulacak.

**Ders:** yok (ilk sürüm; henüz karşılaştırılacak bir önceki defter yok).

---

## 2.9.0 (2026-11-04): sade ve net dil

**Değişiklikler**

| Bileşen | Tür | Etkilenen vaka / hücre | Gerekçe | Gözlenen fark | Harcama farkı | Karar |
|---|---|---|---|---|---|---|
| KURALLAR K16 + `skills/ref-sade-dil` | uzman bilgisi | s02-strateji-yeni-baslayan (P1.U1), s13-son-kontrol-sade (P3.U1), hata-sonrasi-defter-sorusu | — (2.10.0 öncesi) | Her oturumda bağlama giren tek kural; sözlük ve örnekler skill'de | ölçülmedi | ölçülecek (vakalar yeni) |
| 25 skill'in kapı mesajı | uzman bilgisi | bütün hücreler | — (2.10.0 öncesi) | Kalıp mesajlarda iç ad ve terim kalmadı (`tests/test_v290_plain_language.py::test_gate_messages_are_plain`) | ölçülmedi | yardım etti (test) |
| `admem/stages.py`, `hooks/menu.py`, `hooks/menu.json`, `hooks/error_notify.py`, `admem/feedback.py`, `scripts/audio/tts_local.py` | işleyiş | bütün hücreler | — (2.10.0 öncesi) | Koddan gelen metinler taramadan bulgusuz geçiyor; menü numaraları aynı (`tests/test_hooks.py`) | ölçülmedi | yardım etti (test) |
| `templates/reports/*.md`, `scripts/analytics/report.py`, `scripts/analytics/coach.py` | uzman bilgisi | s02-*, s14-*, koçluk | — (2.10.0 öncesi) | Taslak denetimi başlık ve satır adlarını aynen buluyor (`tests/test_v250_drafts.py`); rapor taramadan geçiyor | ölçülmedi | yardım etti (test) |
| `musteri-paketi/*`, `scripts/setup/windows/kurulum.ps1` | işleyiş | U1, U5 | — (2.10.0 öncesi) | Kurulum ve güncelleme mesajları sade; Windows güncelleyici testi yeni ifadeyi arıyor | ölçülmedi | ölçülecek (Windows'ta) |

**Sahada:** ilk defterler gelince doldurulacak. 2.8.0 defterleriyle karşılaştırırken bakılacak gösterge: "kullanıcı taslakta değişiklik
istedi" imzasının sıklığı (anlaşılmayan mesaj çoğu zaman düzeltme isteği olarak döner).

**Ders:** yok (değişiklikler aynı sürümde birlikte yapıldı; tek tek etkisini ayıran vaka henüz koşulmadı).

---

## 2.10.0 (2026-11-04): ezber önlemleri

**Değişiklikler**

| Bileşen | Tür | Etkilenen vaka / hücre | Gerekçe | Gözlenen fark | Harcama farkı | Karar |
|---|---|---|---|---|---|---|
| `evals/ezber_denetimi.py`, `.github/workflows/ci.yml` | işleyiş (admin) | — | Revize: RRSI "eleştirmen" fikri; sahadan gelen düzeltmelerin vakayı ezberlemesini önlemek | 2.9.0 farkında 7 eşleşme bulundu, hepsi plugin cümlesini bilerek alıntılayan iki vakadan; bu vakalar işaretlendi (`tests/test_v2100_overfit.py`) | yok (müşteriye girmez) | yardım etti (test) |
| `evals/kapali/` (3 vaka), `senaryo-matrisi.json` → `kapali_cases` | işleyiş (admin) | P7.U8, P3.U3, P5.U5 | Revize: RRSI ayrık test grubu; K04, K12 ve U8 ilk kez model cevabıyla sınanıyor | Biçim doğrulandı (ücretsiz koşu); puanlar ilk yayın testinde | yayın testi yaklaşık +%23 | ölçülecek (vakalar yeni) |
| `evals/kor_kiyas.py puan` | işleyiş (admin) | bütün vakalar | Revize: RRSI oynama payı, HarnessPro maliyet | Sahte JSON'larla sınandı; gerçek JSON'daki koşu puanı alan adı ilk yayın testinde doğrulanacak | yok | ölçülecek |
| `evals/etki_ozeti.py`, etki defteri sütunları | işleyiş (admin) | — | Revize: RRSI budama | Bugünkü defterde silmeye aday yok | yok | — |
| `CLAUDE.md` (depo kökü) | işleyiş (admin) | — | Kapalı vaka kuralının sonraki oturumlara geçmesi | Müşteri paketine girmez | yok | — |

**Sahada:** müşteri akışı değişmedi; gösterge beklenmez.

**Ders:** yok (yalnızca admin tarafı ölçüm araçları).

---

## 2.10.1 (2026-11-05): karşılaştırma eksik sonucu reddeder

**Değişiklikler**

| Bileşen | Tür | Etkilenen vaka / hücre | Gerekçe | Gözlenen fark | Harcama farkı | Karar |
|---|---|---|---|---|---|---|
| `evals/kor_kiyas.py` (`puan`, `hazirla`, yeni `kayit`) | işleyiş (admin) | bütün vakalar | Dış inceleme: yarım, hatalı ya da eksik eval sonucu başarılı sayılıyordu; 2.9.0 sonucu kapalı vakaları içermiyordu | Sahte JSON'larla her olumsuz durum sınandı (`tests/test_v2101_eval_gate.py`); gerçek koşu yapılmadı | yok | ölçülecek (alan yolları gerçek koşuyla) |
| `evals/ezber_denetimi.py`, `senaryo-matrisi.json` → `alinti` | işleyiş (admin) | hata-sonrasi-defter-sorusu, s02-strateji-yeni-baslayan | Toptan izin, aynı vakadan gelen gerçek bir kopyayı da gizleyebiliyordu | Bugünkü 8 eşleşmenin hepsi listelenen cümlelerin içinde | yok | — |

**Sahada:** müşteri akışı değişmedi; gösterge beklenmez.

**Ders:** karşılaştırma aracı da bir yayın kapısıdır; "hiç sonuç yoksa dur" yetmez, "sonucun bir kısmı eksikse de dur" gerekir.

---

## 2.10.2 (2026-11-05): ölçülmeyen değer sonuç sayılmaz

**Değişiklikler**

| Bileşen | Tür | Etkilenen vaka / hücre | Gerekçe | Gözlenen fark | Harcama farkı | Karar |
|---|---|---|---|---|---|---|
| `scripts/analytics/coach.py` (huni adımları, aşama oranları), `scripts/analytics/report.py`, `admem/s_meta.py` (önsel) | işleyiş | bütün ürünler; olayın bazı reklamlarda gelmediği her kullanıcı | Dış sürüm denetimi: pay ve payda farklı satırlardan toplanıyordu | Yarım ölçülen olayda oran doğru, kapsama yazılıyor (`tests/test_v2102_kanit_kapilari.py`) | yok | yardım etti (test) |
| `admem/s_draft.py`, `admem/s_stage.py` (taslak kapısı) | işleyiş | metin aşaması olan bütün hücreler | Dış sürüm denetimi: eski denetim kayıt değişince ve başka adla geçerli kalıyordu | Bütçe değişince ve ad değişince aşama durur; normal akış aynı | yok | yardım etti (test) |
| `scripts/audio/tts_worker.py` (okunuş sözlüğü) | işleyiş | seslendirme kullanan bütün hücreler | Dış sürüm denetimi: Türkçe büyük İ seslendirmeyi durduruyordu | İ, I, ı, i ve İngilizce büyük yazım sınandı | yok | yardım etti (test) |
| `scripts/qc/sfx_review.py` | işleyiş | ses efekti kullanan hücreler | Dış sürüm denetimi: ölçülmeyen eksen "geçti"ye karışıyordu | Efekt izi yokken sonuç "ölçülemedi" | yok | yardım etti (test) |
| `admem/s_coach.py` (`playbook_propose`) | işleyiş | 2. tur ve sonrası (U3) | Dış sürüm denetimi: çağıranın beyanına güveniliyordu | Kontrolsüz, sapmış ya da iyileştirmesi açık turda aday yok | yok | yardım etti (test) |
| `evals/defter_oku.py`, `evals/etki_ozeti.py` | işleyiş (admin) | — | Dış sürüm denetimi: farklı gözlem süreleri kıyaslanıyordu; aynı hücre kapsama sayılıyordu; "ölçülmemiş yok" yanıltıcıydı | Sentetik defterlerle sınandı | yok | yardım etti (test) |

**Sahada:** henüz defter yok. Beklenen: huni adımlarında "veri yetersiz" satırı biraz artabilir (önceden yanlış bir oran gösteriliyordu).

**Ders:** *Ne zaman:* iki toplamın oranı hesaplanırken satırların bir kısmında değerlerden biri yoksa. *Ne yap:* pay ve paydayı aynı
satırlardan topla, kapsamayı yaz, kapsama yetmezse hüküm verme. *Dayanak:* bu sürümün huni satırı. *Güven:* yüksek.

## 2.10.3 (2026-11-06): sahiplik, onay ve silme

**Değişiklikler**

| Bileşen | Tür | Etkilenen vaka / hücre | Gerekçe | Gözlenen fark | Harcama farkı | Karar |
|---|---|---|---|---|---|---|
| `admem/s_coach.py` (`action_items_set`, `action_items_verify`) | işleyiş | koçluk turu olan bütün hücreler (U2, U3 en çok) | Dış kod denetimi: onaylı adım değişince onay taşınıyordu; tek alan okununca "uygulandı" deniyordu | Değişen adım yeniden öneri olur; okunmayan alan yazılır (`tests/test_v2103_sahiplik_onay.py`) | yok | yardım etti (test) |
| `admem/s_stage.py` (`gate_approve`, `checkpoint_close`, `cycle_set`) | işleyiş | kapılı aşaması olan bütün hücreler; çok profilli U4 | Dış kod denetimi: değişmiş belge onaylanabiliyordu; başka profilin notu kapanabiliyordu; tur durumu geri alınıp önsel değişiyordu | Üç durum da duruyor; normal akış aynı | yok | yardım etti (test) |
| `admem/s_creative.py` (sahne önbelleği), migration 010 | işleyiş | U4 (aynı kurulumda birden çok marka) | Dış kod denetimi: iki profil aynı anahtarı yazınca dosya karışıyordu | Her profil kendi dosyasını alıyor; eski kayıtlar taşınıyor | yok | yardım etti (test) |
| `admem/s_memory.py` (`memory_forget`) | işleyiş | hafıza kullanan bütün hücreler | Dış kod denetimi: `%` joker sayılıp ilgisiz kayıtlar siliniyordu | Düz metin eşleşmesi; kısa içerik yalnız kendi başına geçerse | yok | yardım etti (test) |
| `hooks/hooks.json`, `scripts/setup/gen_config.py` (`onFailure`) | işleyiş | Meta ve ElevenLabs kullanan bütün hücreler | Dış kod denetimi + Claude Code hook belgesi: koruma çalışamazsa çağrı izin akışına düşüyordu | Üretici ve dosya aynı; gerçek host'ta eksik yorumlayıcı denemesi yapılmadı | yok | ölçülecek (host denemesi) |
| `hooks/cost_guard.py`, `admem/s_legal.py` (yükleme izni), `skills/materials`, `skills/brand-onboarding` | işleyiş | kişi ya da ses içeren malzemeyle çalışan hücreler | Dış kod denetimi: izin profil ve sağlayıcıya bağlıydı, dosyaya değil | Başka dosya ve geri çekilmiş izin reddediliyor; ElevenLabs aracının gerçek alan adlarıyla denenmedi | yok | ölçülecek (canlı şema) |
| `scripts/setup/db_restore.py` | işleyiş | yedekten dönen her kurulum | Dış kod denetimi: kopya yarıda kalırsa veritabanı kayboluyordu | Bozuk kopyada mevcut veritabanı yerinde | yok | yardım etti (test) |

**Sahada:** henüz defter yok. Beklenen: onaylanmış bir bütçe önerisi değiştiğinde kullanıcıya yeniden soru sorulur.

**Ders:** *Ne zaman:* bir onay ya da izin, sonradan değişebilen bir kayda (tutar, dosya, tur) bağlıysa. *Ne yap:* onayı verildiği anki
içeriğe (özet, alanlar, dosya) bağla; içerik değişince onayı düşür ve yeniden sor. *Dayanak:* bu sürümün onay, kapı ve yükleme
satırları. *Güven:* orta (birim testi; saha verisi yok).

## 2.10.4 (2026-11-06): karar verisi

**Değişiklikler**

| Bileşen | Tür | Etkilenen vaka / hücre | Gerekçe | Gözlenen fark | Harcama farkı | Karar |
|---|---|---|---|---|---|---|
| `scripts/analytics/coach.py` (`analyze`, ölçüm tanımı ve ayarlar), `admem/s_coach.py` (anlık görüntü ayarları) | işleyiş | koçluk raporu alan bütün hücreler; U3 | Dış kod denetimi: karışık ölçüm tanımından üstünlük olasılığı üretiliyordu; kayda yazılan aralık uygulanmıyordu | Karışık tanımda hüküm ve tahmin yok; uygulanmayan ayar reddediliyor (`tests/test_v2104_karar_verisi.py`) | yok | yardım etti (test) |
| `scripts/analytics/coach.py` (`channel_summary`), `scripts/analytics/report.py` | işleyiş | U6 (USD hesap) ve birden çok para birimiyle satan hücreler | Dış kod denetimi: TRY ve USD aynı gelire toplanıyordu | Farklı para birimi ayrı yazılıyor, tek para biriminde sonuç aynı | yok | yardım etti (test) |
| `admem/s_conn.py` (`sales_import_csv`) | işleyiş | mağaza dışa aktarımı kullanan hücreler | Dış kod denetimi: yalnız adet düzeltmesi aktarılmıyordu | Adet ve para birimi düzeltmesi güncelleme sayılıyor | yok | yardım etti (test) |
| `admem/s_base.py` (`economics`), `scripts/analytics/budget.py` (`plan`) | işleyiş | P6, P7 (katkısı bilinmeyen/aralık), U8 (toplam sınır) | Dış kod denetimi: "NaN" katkı kesin ekonomi, eksi bütçe sığan plan üretiyordu | Geçersiz değer bilinmiyor sayılıyor; eksi/sonsuz bütçe reddediliyor | yok | yardım etti (test) |

**Sahada:** henüz defter yok.

**Ders:** *Ne zaman:* bir hesap farklı kaynaklardan gelen sayıları topluyorsa (birim, para birimi, ölçüm tanımı). *Ne yap:* toplamadan
önce birimin aynı olduğunu denetle; değilse ayrı göster ve hüküm verme. *Dayanak:* bu sürümün ölçüm tanımı ve para birimi satırları.
*Güven:* orta (birim testi).

## 2.10.5 (2026-11-06): video ve görsel denetimi

**Değişiklikler**

| Bileşen | Tür | Etkilenen vaka / hücre | Gerekçe | Gözlenen fark | Harcama farkı | Karar |
|---|---|---|---|---|---|---|
| `scripts/qc/checks.py` (`black_freeze`), `scripts/render/self_review.py` | işleyiş | video üreten bütün hücreler | Dış kod denetimi: olmayan dosya "temiz", sonuna kadar donma görünmüyordu | Okunamayan dosya ölçülemedi; sondaki donma sayılıyor (`tests/test_v2105_medya_denetimi.py`) | yok | ölçülecek (gerçek render'da kapanış karesi) |
| `scripts/render/render.py` (`stage_public`) | işleyiş | ara dosya kullanan bütün hücreler | Dış kod denetimi: boyut karşılaştırması ve ad çakışması | İçerik özetli ad; aynı boyutta değişen dosya yenileniyor | yok | yardım etti (test) |
| `scripts/compose/scene_cache.py` (`scene_key`) | işleyiş | bileşen ayarında dosya kullanan hücreler | Dış kod denetimi: ayardaki dosya anahtara girmiyordu | Ayar dosyası değişince anahtar değişiyor; başka sahnenin dosyası etkilemiyor | yok | yardım etti (test) |
| `scripts/ingest/convert.py` (`process_photo`, `detect_shake`) | işleyiş | fotoğraf ve telefon çekimi kullanan hücreler | Dış kod denetimi: aynı adlı fotoğraflar çakışıyordu; titreme yönü sayılmıyordu | Ayrı çıktı adları; titreme ölçülüyor | yok | ölçülecek (sarsıntı eşiği gerçek çekimle) |

**Sahada:** henüz defter yok. Beklenen: sabitlenen klip sayısı biraz artabilir.

**Ders:** *Ne zaman:* bir denetim dış bir aracın çıktısını okuyorsa. *Ne yap:* araç başarısız olursa ya da beklenen satır gelmezse
sonucu "temiz" değil "ölçülemedi" say. *Dayanak:* bu sürümün siyah kare/donma ve sarsıntı satırları. *Güven:* orta.

## 2.10.32 (2026-12-24): canlı kabul adımları yazılı, sonuçları zorunlu

**Değişiklikler**

| Bileşen | Tür | Etkilenen vaka / hücre | Gerekçe | Gözlenen fark | Harcama farkı | Karar |
|---|---|---|---|---|---|---|
| `scripts/setup/manifest.py` (`ACCEPTANCE_STEPS`), `admem/s_base.py` (`_acceptance_evidence`), `commands/kurulum-kontrol.md` | kurulum | ilk kurulumun canlı kabul denemesi | Komut var olmayan bir listeye gönderiyordu; model adımları kendi seçip "geçti" yazabiliyordu | Eksik, geçmeyen ya da kanıtsız adımda kayıt reddediliyor; sekiz adım testte gerçek Store üzerinde geçiyor | yok | yardım etti (test) |
| `commands/kurulum-kontrol.md`, `skills/materials/SKILL.md` | maliyet | fiyat sorgusu | Çalışma kimliği verilmeyen her sorgu hesapta yeni, boş bir çalışma açıyordu | Metin kuralı; canlı hesapta henüz görülmedi | yok | izlenecek |

**Sahada:** 2.10.30 ilk kurulumu Windows'ta tamamlandı. 2.10.32 henüz sahada denenmedi.

**Ders:** *Ne zaman:* bir talimat başka bir listeye ya da belgeye gönderiyorsa. *Ne yap:* listeyi pakete koy ve sonucu kodla iste.
*Dayanak:* bu sürümün ilk satırı. *Güven:* yüksek.

## 2.10.31 (2026-12-24): yarıda kalan ilk kurulumda geçen adımlar tekrar edilmez

**Değişiklikler**

| Bileşen | Tür | Etkilenen vaka / hücre | Gerekçe | Gözlenen fark | Harcama farkı | Karar |
|---|---|---|---|---|---|---|
| `scripts/setup/kurulum_dogrula.py` (`GecenAdimlar`, `setup_fingerprint`), `scripts/setup/windows/kurulum.ps1` | kurulum | yavaş bilgisayarda yarıda kalan ilk kurulum | Sahada son kontrol yaklaşık 34 dakika sürdü; yalnızca son adım düştüğünde de her şey baştan başlıyordu | Aynı sürümde ikinci denemede yalnızca kalan adımlar çalışıyor; sürüm, araç ya da dosya değişince hepsi baştan çalışıyor | yok | yardım etti (test) |

**Sahada:** henüz yok.

**Ders:** *Ne zaman:* uzun bir denetimin sonucu yeniden kullanılacaksa. *Ne yap:* sonucu etkileyen her şeyin parmak izine bağla, kuşkuda
baştan çalıştır, son denetimi hiç atlama. *Dayanak:* bu sürümün satırı. *Güven:* orta.

## 2.10.30 (2026-12-24): depo testleri kurulu eklentide atlanır

**Değişiklikler**

| Bileşen | Tür | Etkilenen vaka / hücre | Gerekçe | Gözlenen fark | Harcama farkı | Karar |
|---|---|---|---|---|---|---|
| `tests/conftest.py` (`depo_testi`) ve onu kullanan 10 test | kurulum | her ilk kurulum | Sahada (2.10.29 özeti): 10 test deponun kökündeki dosyaları arayıp düştü; kurulu eklentide o dosyalar yok | Kurulu düzende düşen test kalmadı; depoda hepsi çalışıyor | yok | yardım etti (test) |
| `.github/workflows/ci.yml` (`kurulu-duzen`) | denetim | her sürüm | CI yalnızca depo düzenini sınıyordu | Aynı testler kurulu düzende de çalışıyor | yok | yardım etti (test) |

**Sahada:** henüz yok; aynı bilgisayardaki kurulumun sonucu beklenecek.

**Ders:** *Ne zaman:* bir test eklenti klasörünün dışındaki bir dosyayı okuyorsa. *Ne yap:* `depo_testi` ile işaretle; kurulumun son
kontrolü testleri müşterinin bilgisayarında çalıştırır. *Dayanak:* bu sürümün ilk satırı. *Güven:* yüksek.

## 2.10.29 (2026-12-24): son kontrolün baştan sona denenmesiyle çıkan iki hata

**Değişiklikler**

| Bileşen | Tür | Etkilenen vaka / hücre | Gerekçe | Gözlenen fark | Harcama farkı | Karar |
|---|---|---|---|---|---|---|
| `scripts/qc/checks.py` (`still_endcards`, `black_freeze`, `tech`), `scripts/render/self_review.py`, `skills/qc` | kalite kontrol | kapanış kartı kullanan her video | 2.10.5'te sona kadar süren donma yakalanınca bilerek sabit duran kapanış kartı da hata sayıldı | Sabit kart geçiyor; kapanıştan önceki ve videodaki donma hâlâ hata | yok | yardım etti (test) |
| `hooks/upload_guard.py` (yorum), `scripts/setup/doctor.py` (`hooks_with_fixed_paths`) | kurulum | her ilk kurulum | Yorumdaki örnek yol doctor'ın gömülü yol maddesini kırmızı yapıyordu | Madde geçiyor ve her test koşusunda denetleniyor | yok | yardım etti (test) |

**Sahada:** Windows dizüstünde duman testi, Türkçe video ve galeri geçti (galeri yaklaşık 13 dakika). Son denetim başka bir nedenle düştü (2.10.30).

**Ders:** *Ne zaman:* kurulum adımlarına dokunan bir sürüm çıkıyorsa. *Ne yap:* yayından önce son kontrolü bir makinede baştan sona
çalıştır; tek tek testlerin geçmesi yetmez. *Dayanak:* bu sürümün iki satırı. *Güven:* yüksek.

## 2.10.28 (2026-12-24): kurulum duman testinin onay cümlesi

**Değişiklikler**

| Bileşen | Tür | Etkilenen vaka / hücre | Gerekçe | Gözlenen fark | Harcama farkı | Karar |
|---|---|---|---|---|---|---|
| `scripts/selftest/smoke.py` (`_active_profile`) | kurulum | her ürün × her kullanıcı (ilk kurulum) | Sahada (2.10.26 özeti): duman testinin 1, 3, 4, 5. adımları bir saniyede düştü; sentetik onay cümlesi 2.10.19'daki onay kuralına takılıyordu | Duman testi geçiyor; hızlı adımları her test koşusunda (`tests/test_v21028_duman_testi.py`) | yok | yardım etti (test) |
| `scripts/render/render.py` (`run_node`), `scripts/render/render.mjs`, `scripts/setup/kurulum_dogrula.py` | kurulum | yavaş bilgisayar | Galeri kaydı boş kaldığı için çalışan galeri takıldı sanıldı | Render ilerlemesi ve iş sayısı adım kaydında | yok | ölçülecek (sahada galeri süresi) |
| `scripts/render/render.py` (`gallery`), `render.mjs` (`shareBrowser`) | kurulum | yavaş bilgisayar | Bileşen başına 60 kare hazırlanıp 4'ü kullanılıyordu | 4 bileşen 68 sn'den 32 sn'ye; 42 bileşen referansla tutuyor (42,8 dB) | yok | yardım etti (ölçüm) |

**Sahada:** galeri bir Windows dizüstünde işlemciyi %100 kullanarak 15 dakikayı aştı; süre özetten öğrenilecek.

**Ders:** *Ne zaman:* bir kural sıkılaştırılıyorsa. *Ne yap:* kuralı kullanan bütün çağıranları, otomatik testlerde olmayan kurulum
betikleri dahil, ara ve çalıştır. *Dayanak:* bu sürümün duman testi satırı. *Güven:* yüksek.

## 2.10.27 (2026-12-24): yarım ilk kurulumda güncelleyici kilidi

**Değişiklikler**

| Bileşen | Tür | Etkilenen vaka / hücre | Gerekçe | Gözlenen fark | Harcama farkı | Karar |
|---|---|---|---|---|---|---|
| `scripts/setup/windows/kurulum.ps1` (`$Allowed`), `scripts/setup/doctor.py` (`DATA_ALLOWED`) | kurulum | her ürün × her kullanıcı (Windows, yarım ilk kurulum) | Sahada: ilk kurulum bitmeden güncelleyici çalıştırıldı; kalan kilit dosyası `kur.cmd`'yi "veri klasörü boş değil" diye durdurdu | Güncelleyicinin dosyaları kabul ediliyor; iki liste aynı (`tests/test_v21027_yarim_kurulum_kilidi.py`) | yok | yardım etti (test) |
| `musteri-paketi/guncelle.ps1` | müşteri paketi | yarım ilk kurulum | Güncelleyici yarım kurulumda çalışıp veri klasörüne kilit bırakıyordu | Son kontrol işareti yoksa bir şey yazmadan `kur.cmd`'ye yönlendiriyor (Windows testi `half-install`) | yok | yardım etti (test) |

**Sahada:** henüz yok.

**Ders:** *Ne zaman:* bir klasörü "yabancı dosya var mı" diye denetliyorsan. *Ne yap:* aynı ürünün öteki betiklerinin yazdığı dosyaları
da listeye al; listeyi tek yerde tut ya da testle eşitle. *Dayanak:* bu sürümün kurulum satırı. *Güven:* orta.

## 2.10.26 (2026-12-24): Windows kurulumunda son kontrolün süre aşımı

**Değişiklikler**

| Bileşen | Tür | Etkilenen vaka / hücre | Gerekçe | Gözlenen fark | Harcama farkı | Karar |
|---|---|---|---|---|---|---|
| `scripts/setup/kurulum_dogrula.py` (`run_py`, `proc_info`, `takilan_testler`, `main`), `scripts/lib/common.py` (`run_logged`, `kill_tree`) | kurulum | her ürün × her kullanıcı (Windows ilk kurulum) | Sahada: bir Windows kurulumunda testler süre aşımına düştü; program özet yazmadan kapandı, pencere var olmayan dosyayı istedi | Süre aşımı ve beklenmeyen hata özete yazılıyor; adım çıktıları `logs` altında (`tests/test_v21026_son_kontrol_sure.py`) | yok | yardım etti (test) |
| `tests/conftest.py` (`REKLAM_TEST_SURE_SINIRI`), `scripts/setup/doctor.py` (`_run`, `check_tests`), `scripts/selftest/smoke.py` (`_pytest`) | kurulum, test ortamı | Windows ilk kurulum | Takılan tek bir test bütün kontrolü bir saat bekletiyordu ve adı görünmüyordu | Takılan test 300 sn'de adı ve yığınıyla duruyor; doctor süre aşımında çökmüyor | yok | yardım etti (test) |
| `scripts/setup/windows/kurulum.ps1` (son kontrol mesajı) | müşteri metni | Windows ilk kurulum | Pencere, oluşmamış özet dosyasını gönderin diyordu | Dosya varsa yolu, yoksa ekran görüntüsü ve kayıt klasörü isteniyor | yok | yardım etti (test) |

**Sahada:** takılan testin adı henüz bilinmiyor; düzeltmeden sonraki ilk Windows kurulumunun özeti bunu gösterecek.

**Ders:** *Ne zaman:* kurulumda uzun süren bir alt adım çalışıyorsa. *Ne yap:* çıktıyı dosyaya yaz, süre aşımını yakala ve özete
yaz; kullanıcıya yalnızca gerçekten var olan dosyayı göster. *Dayanak:* bu sürümün kurulum satırları. *Güven:* orta.

## 2.10.25 (2026-12-23): yorum cevap taslakları ve ürün türüne göre organik içerik fikirleri

**Değişiklikler**

| Bileşen | Tür | Etkilenen vaka / hücre | Gerekçe | Gözlenen fark | Harcama farkı | Karar |
|---|---|---|---|---|---|---|
| `scripts/organic/candidates.py` (`ideas`), `skills/organic` 1a, `skills/shoot-guide` 7a | uzman bilgisi (organik) | el yapımı, hazır ürün, dijital, hizmet × organik paylaşım yapan kullanıcı | Admin revizesi madde 10: güven veren içerik (yapılış, çalışma yeri, kamera arkası) reklam kliplerinden kendiliğinden çıkmıyordu; öneri ürün türüne göre değişmeli | Türe göre farklı fikirler; tür bilinmiyorsa fikir yok, soru var; boş takvim günleri fikirle doluyor (test) | yok | ölçülecek (sahada fikirden çıkan paylaşımın getirdiği konuşma) |
| `skills/organic` 4a (yorum cevapları) | işleyiş (taslak) | yorum alan her hesap × her kullanıcı | Admin revizesi madde 10: yorumda fiyat ya da teslim soran kişi satın almaya yakın; DM taslağıyla aynı sınırlar | Türe göre taslak kuralları; yorum ve kullanıcı adı kaydedilmiyor; mesaja geçen kişi "yorumdan geldi" diye kaydediliyor | yok | ölçülecek |

**Sahada:** henüz yok.

**Ders:** ders yok.

## 2.10.24 (2026-12-23): teklif takibi, huni uyarısı, test sonrası talimatı ve organik "yapılmaz" kuralı

**Değişiklikler**

| Bileşen | Tür | Etkilenen vaka / hücre | Gerekçe | Gözlenen fark | Harcama farkı | Karar |
|---|---|---|---|---|---|---|
| `admem/s_dm.py` (`_ts` future), migration 011 | işleyiş (mesajla satış) | mesajla satan her ürün × her kullanıcı | Admin revizesi (madde 6) değerlendirilirken görüldü: ileri tarihli takip zamanı "gelecekte olamaz" diye reddediliyordu; takip tarihi alanı var ama kullanılamıyordu | İleri tarih kabul, bir yıldan uzak ret, olay zamanı yine geleceğe yazılamıyor | yok | yardım etti (test) |
| `admem/s_dm.py` (`valid_until`, `suggested_follow_up`, `dm_follow_ups` grupları) | işleyiş (takip) | kurumsal/toplu satış, hizmet, yüksek fiyatlı ürün × her kullanıcı | Admin revizesi madde 6: unutulan kurumsal teklif kayıp satış; liste açılış sırasına göreydi, büyük teklif altta kalıyordu | Gecikmiş / bugün / bu hafta; teklif ve büyük tutar önce; ileri takipli konuşma "sessiz" sayılmıyor; son gününe yakın teklif öne çıkıyor | yok | ölçülecek (sahada takip edilen teklif oranı) |
| `admem/s_dm.py` (`source_detail`, `by_source`) | işleyiş (ölçüm) | organik paylaşım yapan her kullanıcı | Admin revizesi madde 10: organik işin ölçütü takipçi değil profilden ve yorumdan gelen konuşma ve satış; "organik" tek değerdi | Kaynak ayrıntısı yalnızca organikte; özet kaynağa göre konuşma ve satış veriyor | yok | ölçülecek |
| `admem/s_creative.py` (`_all_bofu_warning`), `skills/concepts` | uzman bilgisi (huni) | yeni hesap, düşünülerek alınan ürün × ilk kez reklam veren | Admin revizesi madde 9: aşama alanı 1.9.0'dan beri vardı; eksik olan, bütün fikirler "almaya yakın" iken uyarıydı | Uyarı çıkıyor, kapı engellenmiyor; kartsız ya da karışık turda sessiz | yok | ölçülecek |
| `skills/launch-pack`, `templates/reports/yayin-paketi.md`, `skills/coach`, `ref-legal-tr-meta` §7 | uzman bilgisi (Meta kuralı) | 2. ve sonraki turlar × her kullanıcı | Admin revizesi madde 8; Meta yardım sayfası 2026-12-23'te okundu: test reklamları test bitince kendiliğinden durmaz, kazanana bütçe kaymaz | Paket test sonrası adımları yazıyor; koçluk test sonrası harcamayı listeliyor, kapatma kararı kullanıcıda | yok | ölçülecek |
| `skills/organic` ("Yapılmaz") | kural | organik destek isteyen her kullanıcı | Admin revizesi madde 10: plugin bunları zaten yapmıyordu ama yazılı kural yoktu | Kural metinde (test) | yok | nötr |

**Sahada:** henüz yok.

**Ders:** *Ne zaman:* bir revize "alan eksik" dediğinde. *Ne yap:* önce alanın var olup olmadığına, sonra gerçekten kullanılabilir olup
olmadığına bak (doğrulama kuralı alanı işlemez bırakmış olabilir). *Dayanak:* takip tarihi alanı vardı ama ileri tarih reddediliyordu.
*Güven:* orta.

## 2.10.23 (2026-12-03): yazı tipi ve sahne önbelleği

**Değişiklikler**

| Bileşen | Tür | Etkilenen vaka / hücre | Gerekçe | Gözlenen fark | Harcama farkı | Karar |
|---|---|---|---|---|---|---|
| `scripts/compose/scene_cache.py` (`lock_versions`) | işleyiş (önbellek) | marka yazı tipi kullanan kampanyalar × yeniden render | 2.10.22 sonrası doğrulama: yazı tipi paketinin sürümü anahtarda yoktu; paket güncellenince eski sahne kullanılabiliyordu | Sürüm farkı anahtarı değiştiriyor; aynı sürüm aynı anahtar | yok (bir kez yeniden çizim süresi) | yardım etti (test) |
| `musteri-paketi/guncelle.ps1` | işleyiş (güncelleme) | marka yazı tipi kurulmuş müşteri × şablon paket değişimi | Aynı doğrulamada görüldü: `npm ci` şablon listesinde olmayan `@fontsource/<ad>` paketlerini siliyordu | Paketler okunup aynı sürümle yeniden kuruluyor (Windows sahte akış testi) | yok | yardım etti (test) |

**Sahada:** henüz yok.

**Ders:** *Ne zaman:* bir önbellek anahtarı "neyin çizimi değiştirdiği" listesine dayanıyorsa. *Ne yap:* çizime giren her dış paketi
listede ara; yalnızca çekirdek kütüphaneler yetmez. *Dayanak:* yazı tipi paketi hem anahtarda yoktu hem güncellemede siliniyordu.
*Güven:* orta.

## 2.10.22 (2026-12-03): kurgu, izin geri çekme, yardımcı betikler ve kurulum

**Değişiklikler**

| Bileşen | Tür | Etkilenen vaka / hücre | Gerekçe | Gözlenen fark | Harcama farkı | Karar |
|---|---|---|---|---|---|---|
| `templates/remotion/src/Master.tsx` (`SceneSlot`), `admem/editplan.py` (`validate`), `skills/compose` | işleyiş (kurgu, yasal not) | geçişli her video; açıklama metni gereken reklamlar | 2.10.18 dış denetimi Y-02: geçişten önce gelen sahne çizilmiyordu (dondurma ölü koddu); açıklama metni hiçbir yerde çizilmiyordu | Geçiş karesinde gelen sahne görünüyor (kare 44 karşılaştırması); metni yazı katmanında olmayan hazır plan geçmiyor | yok | yardım etti (test, kare) |
| `admem/s_legal.py` (`consent_withdraw`, `_withdraw_impact`) | işleyiş (bölüm 10) | kişi görüntüsü kullanan ürünler × izin geri çekme | Aynı denetim Y-03: bileşen kaynakları taranmıyordu; yayındaki kreatif eskimiyordu; durdurma maddesinin hedef değeri yoktu | Önce/sonra ve köşe video planları bulunuyor; yayındaki kreatif eskiyor; madde PAUSED hedefli | yok | yardım etti (test) |
| `scripts/organic/candidates.py` | işleyiş (bölüm 10) | organik öneri × konuşan kişi | Aynı denetim O-02: konuşma dökümleri izin denetiminden geçmiyordu | İzinsiz kişinin dökümü aday değil; kaydı bulunamayan döküm notlu | yok | yardım etti (test) |
| `hooks/error_notify.py` | işleyiş (görünürlük) | bozuk kurulum × plugin dışı araç | Aynı denetim O-03: hook kendi hatasında plugin modu kapalıyken de konuşuyordu | Plugin dışı araçta sessiz, kendi aracımızda mesaj aynı | yok | yardım etti (test) |
| `scripts/ingest/scenes.py`, `scripts/analyze/sfx_moments.py` | işleyiş (önbellek, Windows) | hızlı önizleme sonrası final; Türkçe karakterli yol | Aynı denetim O-04: hızlı önizleme dosyası final adını alıyordu; OpenCV Türkçe yola sessizce yazamıyordu | Final ayrı dosya üretiyor; kare yazımı yazma hatasından etkilenmiyor | yok | yardım etti (test) |
| `admem/s_base.py` (`job_finish`), `skills/analyze`, `skills/track`, `commands/bakim.md` | işleyiş (zamanlanmış iş, 4.4) | iki oturumda aynı iş; gece üretimi | Aynı denetim O-06: uzlaştırma canlı işin kilidini süreye bakmadan siliyordu; soru sormama kuralı alt talimatlarda yoktu; bakım kampanyanın kanıtı olan önizlemeyi silebiliyordu | Canlı kilit korunuyor, 180 dakikadan eskisi uzlaştırılıyor | yok | yardım etti (test) |
| `scripts/lib/plugin_scan.py` (`fold`), `scripts/setup/kurulum_dogrula.py` (`handle_plugins`) | işleyiş (kurulum) | Türkçe açıklamalı öteki plugin'ler; kapatılamayan plugin | Aynı denetim O-07: "VİDEO" desene takılmıyordu; kapatılamayan plugin kullanıcı kabulü diye yazılıyordu | Türkçe büyük harfli açıklama yakalanıyor; başarısız kapatma kayıt açmıyor, kurumun zorunlu tuttuğu plugin sapma olarak kalıyor | yok | yardım etti (test) |
| `musteri-paketi/kur.ps1`, `guncelle.ps1` | işleyiş (kurulum) | Windows'ta güncelleyen kullanıcı | Aynı denetim Y-07: kurulum 2.1.285'e izin veriyordu, hook'ların onFailure ayarı 2.1.295 ister; güncelleyici sürüme bakmıyordu; boş damga dosyası hata veriyordu | İki betik 2.1.295 istiyor; damga tek güvenli okuyucudan geçiyor | yok | ölçülecek (Windows'ta canlı güncelleme) |
| `skills/product-onboarding`, `brief`, `strategy`, `launch-pack` (kapı mesajı) | dil (K16) | dolar ya da avro hesaplı kullanıcı | Aynı denetim D-02: örnek mesajlarda para birimi sabit TL'ydi | Mesajlar hesabın para birimiyle | yok | yardım etti (test) |
| `server.py` (`session_menu_set` kaldırıldı) | sadeleştirme | hiçbir talimat | Aynı plan: aracın açıklaması "kullanılmaz" diyordu; hiçbir talimat, hook ya da betik çağırmıyordu | 152 araç | yok | nötr |

**Sahada:** henüz yok.

**Ders:** *Ne zaman:* bir çizim ya da kural "kodda var" diye güvence sayılıyorsa. *Ne yap:* çıktının kendisine bak (kare, dosya,
kayıt); çağrılmayan ya da hiç çalışmayan dal güvence değildir. *Dayanak:* bu sürümdeki dondurma dalı ve açıklama metni alanı birçok sürüm
yazılı duruyordu ama videoya hiç girmedi. *Güven:* yüksek.

## 2.10.21 (2026-12-03): talimat ile sunucu uyumu

**Değişiklikler**

| Bileşen | Tür | Etkilenen vaka / hücre | Gerekçe | Gözlenen fark | Harcama farkı | Karar |
|---|---|---|---|---|---|---|
| `admem/s_legal.py` (`normalize_permissions`), `s_base.py` (`brand_upsert`), `skills/brand-onboarding` | işleyiş (talimat ↔ sunucu) | her profil × S00a, kişisel veri gönderimi | 2.10.18 dış denetimi Y-01: talimattaki düz sağlayıcı listesi izin denetimini çökertiyordu | Düz liste sözlüğe çevriliyor; eski kayıt okunuyor; listede olmayan sağlayıcı ret | yok | yardım etti (test) |
| `admem/s_comp.py` (`competitive_insights_save`), `s_creative.py` (`_validate_features`, `hooks_export_csv`, `_speaking_person`), `skills/analyze`, `compose`, `variants`, `product-onboarding` | işleyiş | her kampanya × S00c, S01b, S03, S06, S10, S12 | Aynı denetim Y-01: iddia anahtarı, sözlük üst bilgisi, ikinci hook tablosu, konuşan kişi alanları ve vuruş listesi talimatta farklı yazılıydı | Talimattaki biçimlerle araçlar hatasız; hook tablosu yeniden üretiliyor, önceki tablo duruyor; konuşan kişi measure.py alanlarıyla tanınıyor | yok | yardım etti (test) |
| 11 skill (`gate_approve` örneği), `tests/test_v21021_talimat_sunucu.py` (sözleşme testi) | işleyiş (geri gelme önlemi) | bütün kapılar | Aynı denetim: 11 talimatta onay çağrısında session_id yazılmamıştı; benzer kaymayı yakalayan bir denetim yoktu | 100'den çok örnek çağrı sunucu parametreleriyle karşılaştırılıyor; eski metinlerde 17 sorun buldu, şimdi 0 | yok | yardım etti (test) |
| `admem/s_draft.py` (`draft_check`, `_draft_evaluate`) | işleyiş (K10) | iki belgeli aşamalar (S03, S17), S14 | Aynı denetim O-01: ikinci belgenin ilk denetimi son tur sayılıyordu; Meta metin taraması yüklenemeyince uyarı eklenmiyordu | İkinci belge 1. tur; tarama yüklenemezse uyarı var | yok | yardım etti (test) |
| `admem/s_creative.py` (`creative_to_reserve`), `s_stage.py` (S13 onay grubu), `server.py`, `skills/qc`, `agents/qc-reviewer.md`, `workflows/qc-review.js`, `render-variants.js` | işleyiş (S13) | birden çok reklam deneyen herkes | Aynı denetim O-05: kapı mesajı "hazır olanlarla devam" önerirken tek kalan reklam kapıyı kilitliyordu; rol değiştiren araç yoktu; düzeltme listesi biçimi iki yerde farklıydı | Kalan reklam yedeğe alınınca aynı "evet" kapıyı geçiyor; ret ve son test reklamı reddediliyor | yok | ölçülecek (S13'te kilitlenen tur sayısı) |

**Sahada:** henüz yok.

**Ders:** *Ne zaman:* bir talimat bir araç çağrısını örnekliyorsa. *Ne yap:* örneği sunucunun gerçek imzasıyla otomatik karşılaştır;
elle eşleme zamanla kayar. *Dayanak:* bu sürümün sözleşme testi (eski metinlerde 17 sorun). *Güven:* yüksek.

## 2.10.20 (2026-12-03): veri içe aktarma ve markalar arası sınır

**Değişiklikler**

| Bileşen | Tür | Etkilenen vaka / hücre | Gerekçe | Gözlenen fark | Harcama farkı | Karar |
|---|---|---|---|---|---|---|
| `admem/s_meta.py` (`_currency_in_header`, `metrics_import_csv`) | işleyiş (içe aktarma) | İngilizce arayüzlü kullanıcı × CSV yolu | 2.10.18 dış denetimi K-01: "CTR (all)" ALL para birimi okunup her İngilizce döküm reddediliyordu | Sentetik İngilizce döküm okunuyor; USD/TRY uyuşmazlığı yine ret | yok | yardım etti (test) |
| `admem/util.py` (`decode_import`), `s_conn.py`, `s_meta.py`, `scripts/meta/meta_tools.py` | işleyiş | Excel'de kaydedilmiş Türkçe dosya × sipariş ve Meta dökümü | Aynı denetim K-02: işaretsiz dosya UTF-16 deneniyor, bayt sayısı çift cp1254 dosya bozuk okunuyordu; iki ayrı okuyucu vardı | Çift uzunlukta cp1254 dosya doğru okunuyor; BOM'lu UTF-16 değişmedi | yok | yardım etti (test) |
| `admem/s_meta.py` (`detect_decimal`), `s_conn.py`, `skills/meta-history` | işleyiş (sayı biçimi) | yalnızca belirsiz tutar taşıyan dosyalar | Aynı denetim K-03: "0.045" ve "12.50 USD" 1000/100 kat büyüyordu; emin değilken tahmin ediliyordu | 11 biçim doğru; belirsiz dosyada satır yazılmadan soruluyor; virgüllü/noktalı virgüllü dosyada önceki sonuç aynı | yok | ölçülecek (sorulan ayırıcı sayısı) |
| `admem/s_base.py` (`_assert_not_other_profile`), `s_conn`, `s_comp`, `s_creative`, `s_legal` | işleyiş (profil yalıtımı, 2.3) | ajans × birden çok marka | Aynı denetim Y-04: klasör denetimi yalnızca Meta dökümündeydi | Strateji belgesi, sipariş, kreatif, üretim çıktısı ve izin dosyası başka markadan reddediliyor | yok | yardım etti (test) |
| `admem/s_legal.py` (`data_kinds`), `hooks/upload_guard.py` (`is_script_call`), `server.py`, `skills/materials` | işleyiş (kişisel veri, bölüm 10) | kişi görüntüsü ya da sesi kullanan ürünler | Aynı denetim K-06: data_kinds kullanılmıyordu; betik adı yorumda geçse yükleme koruması geçiyordu | Yüz/ses kişi izinsiz reddediliyor; 4 hileli komut reddediliyor, Windows ve Linux betik çağrısı geçiyor | yok | yardım etti (test) |
| `admem/s_memory.py` (`_forget_sessions`, `_forget_resume`) | işleyiş (unutma, 8.8) | bozuk oturum dosyası olan kurulum | Aynı denetim Y-06: açılamayan oturum dosyası kalan yerlere yazılmıyordu | Bozuk dosya siliniyor; silinemezse kalan yer kaydediliyor ve yeniden çağrıda tamamlanıyor | yok | yardım etti (test) |
| `scripts/analytics/coach.py` (`stage_section`), `report.py` | uzman bilgisi (ölçüm) | durağan görsel reklam × huni teşhisi | Aynı denetim Y-08: ölçülmeyen 3 sn izlenme %0 yazılıyordu (2.10.8 kuralı bu bölüme uygulanmamıştı) | Ölçülmeyen oran okunamadı listesinde; ölçülen sıfır sıfır | yok | yardım etti (test) |
| `scripts/analytics/pano.py` | işleyiş (görünürlük) | 30'dan çok üretimli kampanya | Aynı denetim D-01: toplam son 30 üretimden hesaplanıyordu | 35 üretimde toplam doğru, liste 30 | yok | yardım etti (test) |

**Sahada:** henüz yok.

**Ders:** *Ne zaman:* bir yalıtım ya da biçim denetimi tek bir araca eklenmişse. *Ne yap:* aynı riski taşıyan bütün girişleri listeleyip
denetimi ortak bir yardımcıya taşı. *Dayanak:* bu sürümün profil klasörü ve CSV okuyucu satırları. *Güven:* yüksek.

## 2.10.19 (2026-12-03): onay ve yayın kaydı

**Değişiklikler**

| Bileşen | Tür | Etkilenen vaka / hücre | Gerekçe | Gözlenen fark | Harcama farkı | Karar |
|---|---|---|---|---|---|---|
| `servers/ad_memory/admem/s_stage.py` (`launch_confirm`), `server.py`, `admem/approval.py` (`LAUNCH_CORE`), `skills/launch-pack` 12 | işleyiş (geri alınamaz adım) | yayın kaydı × her profil | 2.10.18 dış denetimi K-04: teyit modelin yazdığı metindi ve yalnızca boş olmaması denetleniyordu; ret cümlesi turu S15'e kilitliyordu (K04 geri dönüş yok) | Sentetik turda 4 ret/soru/belirsiz cevap S14'te kalıyor; model "yayına aldım" yazsa da kullanıcının son mesajı esas; paket onayı mesajı yeniden kullanılamıyor; kimlik hatası mesajı harcamıyor | yok | yardım etti (test) |
| `admem/approval.py` (`FILLER`, `_number`) | işleyiş (onay biçimi) | her kapı × günlük Türkçe konuşan kullanıcı | Aynı denetim K-05: "evet, devam edelim" reddediliyor, "1.250" 1,25 okunuyordu | 8 günlük onay kabul, 8 şartlı/olumsuz/soru cevabı ret; binlik ve ondalık doğru, karışık biçim eşleşmiyor | yok | ölçülecek (yeniden sorulan onay sayısı) |
| `admem/s_base.py` (`_user_approval` `group`), `s_stage.py` (`gate_approve`), `s_coach.py` (`action_item_set_status`, `playbook_activate`), `skills/coach` 12, `skills/learn` | işleyiş | S16 koçluk ve S17 öğrenme kapıları | Aynı denetim K-05: kapı ve maddeler tek mesajda gösteriliyor ama her biri ayrı "evet" istiyordu | Aynı gruptaki ikinci onay geçiyor; başka tur, grupsuz onay ve 30 dakika sınırı ret | yok | yardım etti (test) |
| `s_coach.py` (`playbook_propose`, `playbook_activate`) | işleyiş (öğrenme) | kalıcı kural adayı olan profiller | Aynı denetim Y-05: yapısı hiç kaydedilmemiş tur kural doğuruyordu; kural gösterilmeden yazılmış "evet" kuralı açıyordu | Yapısız tur reddediliyor; önerilmeden önceki mesaj reddediliyor | yok | yardım etti (test) |

**Sahada:** henüz yok.

**Ders:** *Ne zaman:* geri alınamaz bir kayıt kullanıcı teyidi istiyorsa. *Ne yap:* teyidi modelin aktardığı metinden değil kullanıcının
kendi mesajından al ve diğer denetimleri mesajı tüketmeden önce yap. *Dayanak:* bu sürümün yayın kaydı satırı. *Güven:* yüksek.

## 2.10.18 (2026-11-27): okuma süresi, AI klipte değişmezler, canlı ilerleme panosu

**Değişiklikler**

| Bileşen | Tür | Etkilenen vaka / hücre | Gerekçe | Gözlenen fark | Harcama farkı | Karar |
|---|---|---|---|---|---|---|
| `servers/ad_memory/admem/editplan.py` (`reading_seconds`, `layer_text`), `scripts/qc/checks.py` (`safe_zone`), `skills/qc`, `skills/ref-legal-tr-meta` | uzman bilgisi (okunurluk) + işleyiş (denetim) | fiyat, kargo ya da koşul yazısı taşıyan her video × her profil | Revize: dış video aracı karşılaştırması. Sabit 1,5 sn alt sınır uzun yazıyı geçiriyordu; kurgu planı ve QC aynı kuralı kullanmıyordu | Sentetik planda 41 harflik yazı 2 sn'de uyarı, 4 sn'de uyarısız; 4 harflik yazıda alt sınır 1,5 sn değişmedi; mevcut örnek planlardan yalnızca bir test planı (2 sn'de 27 harf) yakalandı | yok | ölçülecek (QC'de okuma uyarısı sayısı, eval puanı) |
| `servers/ad_memory/admem/editplan.py` (`source.invariants`, `first_frame`, `last_frame`), `skills/materials` §6, `skills/ref-production-recipes` | uzman bilgisi (AI üretim) + işleyiş (plan denetimi) | AI klip/görsel kullanan profiller × fiziksel ürün (ambalajlı, etiketli) | Aynı revize: AI klipte ürünün biçim, renk ya da etiket kayması kabul kontrolünde ölçütsüzdü; elde olmayan görünüşün uydurulması yasak değildi | Hazır planda listesiz AI kaynağı ve ilk karesi sabitlenmemiş AI klip uyarı verir; taslakta vermez; boş madde şemaya aykırı | yok (ücretli çağrı sayısı değişmez; reddedilen klip azalırsa düşer) | ölçülecek (AI klip kabul oranı) |
| `scripts/analytics/pano.py` (yeni), `skills/navigator` §9, `commands/durum.md`, `skills/ref-production-recipes`, `scripts/setup/manifest.py` | işleyiş (görünürlük) | yeni başlayan kullanıcı × uzun üretim; ajansta birden çok kampanya | Aynı revize: kullanıcı nerede olduğunu ancak sohbette sorarak öğreniyordu | Sentetik veritabanında aşamalar, sahneler, üretim ve harcama doğru; çalıştırma öncesi ve sonrası veritabanı dosyası bayt bayt aynı | yok | ölçülecek (öneriyi kabul eden kullanıcı oranı) |

**Sahada:** henüz yok.

**Ders:** ders yok.

## 2.10.17 (2026-11-27): yerel ürün ayırma ve görseli hareketlendiren skill'ler

**Değişiklikler**

| Bileşen | Tür | Etkilenen vaka / hücre | Gerekçe | Gözlenen fark | Harcama farkı | Karar |
|---|---|---|---|---|---|---|
| `scripts/compose/cutout.py`, `cutout_worker.py` (yeni), `skills/ref-production-recipes`, `skills/ref-remotion-components`, `scripts/setup/doctor.py` (`DATA_ALLOWED`), `scripts/setup/manifest.py` | işleyiş (üretim aracı) | elinde yalnızca ürün fotoğrafı olan profiller (yeni başlayan, tek kişilik marka, düşük bütçe) × fiziksel ürün; ajansta marka başına maliyet | Revize: beş dış video skill'i değerlendirmesi. Ürünü ayırmak yalnızca ücretli servisle mümkündü, arkadaki boşluk doldurulmuyordu (`Parallax25D` ürünü iki kez gösterebiliyordu) | Sentetik fotoğrafta gerçek modelle ürün alanı 1,0, arka plan 0,0; ürünün yeri çevre rengiyle doldu; 4 çekirdekte ≈ 13 sn; 1 ve 4 iş parçacığında maske bayt bayt aynı | ücretli arka plan kaldırma çağrısı yerine 0 kredi | ölçülecek (S09/S10'da ücretli arka plan kaldırma sayısı, kullanıcı kabulü) |
| `scripts/lib/plugin_scan.py` (`_frontmatter`, `trigger_text`), `scripts/setup/doctor.py` (`global_skill_clash`), `hooks/plugin_clash.json` | işleyiş (kurulum) | başka skill'ler de kuran her profil × her ürün | Aynı revize: görseli döngü videoya çeviren bir skill ne adında ne kısa açıklamasında "video" taşıyordu, tetik metni okunmuyordu | Değerlendirilen beş skill'in 14 SKILL.md'sinden video yapan hepsi yakalanır; bu makinedeki 49 skill'den yalnız GIF kaydı yapan biri yeni desende yanlış pozitifti, GIF deseni bu yüzden alınmadı | yok | ölçülecek (kurulum kayıtlarında yanlış pozitif) |

**Sahada:** henüz yok.

**Ders:** ders yok.

## 2.10.16 (2026-11-27): video skill çakışması ve "önce kütüphanede ara"

**Değişiklikler**

| Bileşen | Tür | Etkilenen vaka / hücre | Gerekçe | Gözlenen fark | Harcama farkı | Karar |
|---|---|---|---|---|---|---|
| `scripts/setup/doctor.py` (`global_skill_clash`, `accepted_global_skills`), `scripts/setup/kurulum_dogrula.py` (`handle_global_skills`) | işleyiş (kurulum) | başka video araçları da kullanan her profil (ajans, deneyimli kullanıcı) × her ürün | Revize: dış bir HTML→video aracının değerlendirmesi; tek tek skill olarak kurulan video araçları plugin taramasına görünmüyordu, "dokunma" kararı yeni kurulanları da kapsıyordu | Adı ya da açıklaması video/kurgu olan genel skill gösterilir; kabul ad bazında | yok | ölçülecek (ilk kurulum kayıtlarında) |
| `skills/compose` (adım 7), `skills/ref-remotion-components` ("İhtiyaca göre mevcut bileşen") | uzman bilgisi (kurgu) | S10 kurgu, bütün ürün × kullanıcı hücreleri | Aynı revize: araç hazır blok kataloğuna bakmadan efekt yazdırmıyor; bizde bu adım yazılı değildi | Yeni bileşenden önce kütüphane ve profil bileşenleri denenir, gerekçe yazılır | yok | ölçülecek (yeni bileşen sayısı ve S11 düzeltme turları) |

**Sahada:** henüz yok.

**Ders:** ders yok.

## 2.10.15 (2026-11-06): kapalı vaka doğrulayıcısı

**Değişiklikler**

| Bileşen | Tür | Etkilenen vaka / hücre | Gerekçe | Gözlenen fark | Harcama farkı | Karar |
|---|---|---|---|---|---|---|
| `evals/kapali_dogrula.py`, `evals/kor_kiyas.py` (`kabul`), `scripts/setup/manifest.py` (evals özeti `kapali/` saymaz) | admin aracı | kapalı vakalar | Revize: eski üç kapalı vaka depo geçmişinde açık kaldı; yenilerini bu projede düzeltme yazmayan biri yazacak, yönetici içeriği görmeden biçimi denetlemeli | Biçim ve çalışırlık içerik yazdırılmadan denetlenir; bozuk setle kabul kaydı yazılmaz | yok | yardım etti (test) |

**Sahada:** henüz yok.

**Ders:** ders yok.

## 2.10.14 (2026-11-06): bakım ve yayın araçları

**Değişiklikler**

| Bileşen | Tür | Etkilenen vaka / hücre | Gerekçe | Gözlenen fark | Harcama farkı | Karar |
|---|---|---|---|---|---|---|
| `scripts/setup/bagimlilik_denetimi.py`, CI adımı | yayın denetimi | yok | B9: npm hata yanıtı "0 açık" sayılıyordu, bulgu çıkış kodunu değiştirmiyordu | Hata yanıtı "denetlenemedi"; yüksek bulguda çıkış 1 | yok | ölçülmedi |
| `evals/kor_kiyas.py` (`cmd_hakem`) | admin aracı | kör kıyas | B13: başarısız hakem boş karar yazıyor, tekrar denemede atlanıyordu | Yalnız okunabilir karar kaydedilir; başarısızlık çıkış 1 | yok | ölçülmedi |
| `admem/s_base.py` (`profile_create`), salt okunur DB açılışları | işleyiş (kurulum) | teknik olmayan, güncelleyen kullanıcı | B14: klasör hatasında profil satırı kalıyordu; "#" içeren yolda DB açılmıyordu | Geri alma; `as_uri` her yerde | yok | ölçülmedi |
| `musteri-paketi/guncelle.ps1` | müşteri paketi | güncelleyen kullanıcı | B15: hata mesajı yedek olmasa da "yedeklendi" diyordu | Yalnız alınan yedek, yeriyle söylenir | yok | ölçülmedi |
| kök `kur.ps1`, `kur.cmd` | dağıtım | eski kök betiği kullanan | B19: iki kopya ayrışmıştı | Kök betik paketteki betiğe iletir | yok | ölçülmedi |
| `vendor-skills/ai-product-video/assets/audio/` (silindi), `sfx_library.py`, ses skill/ajan metni | lisans | efekt kullanan bütün hücreler | B18: lisans yeniden dağıtıma izin vermiyordu | Efektler CC0 ve Earshot bankalarından | yok | ölçülmedi |
| `evals/kapali/` (proje dosyalarına), `senaryo-matrisi.json`, `ezber_denetimi.py`, `kor_kiyas.py`, CLAUDE.md | işleyiş (admin) | kapalı vakalar | B17: kapalı vakalar plugin'le müşteriye gidiyordu | Klon yoksa puan karşılaştırması durur; eski üç vaka yenilenecek | yok | ölçülmedi |
| `evals/kor_kiyas.py kabul`, `evals/kabul/` | admin aracı | bütün sürümler | B16: sürüm için kayıtlı gerçek model sonucu yoktu | Tek biçimde kabul kaydı | yok | ölçülmedi |

**Sahada:** henüz yok.

**Ders:** *Ne zaman:* bir araç dış bir komutun çıktısını ya da kendi başarısını kaydediyorsa. *Ne yap:* başarısız ya da okunamayan
çıktıyı kaydetme, "denetlenemedi" de; kullanıcıya bir şeyin yapıldığını yalnız yapıldığı görüldüyse söyle. *Dayanak:* bu sürümün
tarama, hakem ve güncelleyici satırları. *Güven:* orta.

## 2.10.13 (2026-11-06): video ve ölçüm doğruluğu

**Değişiklikler**

| Bileşen | Tür | Etkilenen vaka / hücre | Gerekçe | Gözlenen fark | Harcama farkı | Karar |
|---|---|---|---|---|---|---|
| `scripts/compose/scene_cache.py` (`scene_key`, `captions_in_range`), `scripts/render/render.py` | işleyiş (render) | altyazılı, fiyat ya da indirim söyleyen her reklam | 2.10.10 bağımsız denetimi B10: altyazı metni anahtarda yoktu, final eski metni teslim ediyordu | Değişen altyazının sahnesi yeniden çiziliyor, diğerleri yeniden kullanılıyor (`tests/test_v21013_video_olcum.py`) | yok | yardım etti (test) |
| `scripts/audio/mix.py`, `skills/sound/SKILL.md` | işleyiş (ses) | kendi sesini ya da üretilmiş anlatıcıyı kullanan marka | B20: eksik ses dosyasıyla anlatıcısız miks "uygun" çıkıyordu | Eksik ya da sessiz konuşmada miks duruyor | yok | yardım etti (test) |
| `admem/s_meta.py` (`_count`, `metrics_import_csv`) | işleyiş (ölçüm) | İngilizce dökümle çalışan marka | B7: "1,250" gösterim 1'e düşüyordu | Sayım sütunları ayrıştırıcıdan bağımsız; kesirli sayım reddediliyor | yok | yardım etti (test) |
| `scripts/analytics/coach.py` (`posteriors`, `ab_section`, `cost_measured`), `report.py` | işleyiş (koç) | A/B testi yapan, ölçümü kesilen hesap | B8: ölçülmeyen sonuç sıfır sayılıyor, öteki hücre kesin kazanan çıkıyordu | Ölçülmeyen hücrede kazanan ve olasılık yok | yok | yardım etti (test) |

**Sahada:** henüz yok. Altyazılı sahneler ilk renderda bir kez yeniden çizilir.

**Ders:** *Ne zaman:* bir önbellek ya da ortak ayrıştırıcı, çıktıyı etkileyen bir girdiyi dolaylı görüyorsa. *Ne yap:* çizime giren her
girdiyi anahtara koy; sayıyı türüne göre (sayım / para) ayrı oku; "ölçülmedi"yi her hesapta aynı yardımcıyla taşı. *Dayanak:* bu sürümün
altyazı ve sayım satırları. *Güven:* orta.

## 2.10.12 (2026-11-06): dosya izni ve araç sınırı

**Değişiklikler**

| Bileşen | Tür | Etkilenen vaka / hücre | Gerekçe | Gözlenen fark | Harcama farkı | Karar |
|---|---|---|---|---|---|---|
| `hooks/upload_guard.py` (yeni), `hooks/cost_guard.py` (`_finalize_decision`), `scripts/ingest/izinli_yukleme.py` (yeni), `skills/materials/SKILL.md` | hook, betik, skill | kişi sesi ya da görüntüsü yükleyen marka | 2.10.10 bağımsız denetimi B3: aynı ad ve boyuttaki başka dosya ve ilgisiz yükleme kimliği geçiyordu | Baytlar izin kaydındaki dosyadan; tamamlama kimlik ve betikle gönderim istiyor; doğrudan gönderim reddediliyor (`tests/test_v21012_dosya_arac_siniri.py`) | yok | yardım etti (test) |
| `scripts/setup/gen_config.py`, `hooks/hooks.json` | yapılandırma | Meta bağlı her kullanıcı | B12a: `ads_` ile başlamayan Meta aracı korumaya girmiyordu (canlı sunucuda böyle bir araç var) | Kendi Meta sunucusunun bütün araçları eşleşiyor, listede olmayan reddediliyor | yok | yardım etti (test) |
| `admem/s_base.py` (`runtime_record`), `hooks/cost_guard.py`, `commands/kurulum-kontrol.md` | işleyiş, hook | ücretli üretim | B12b: kanıtsız "geçti" kaydı tahmin çağrısını açıyordu | Şema kanıtı ve araç sınıfı özeti isteniyor; eski kayıt kapalı | yok | yardım etti (test) |
| `workflows/analyze-competitors.js`, `analyze-footage.js`, `qc-review.js`, `agents/competitor-analyst.md` | iş akışı, ajan | rakip analizi, klip ve kalite denetimi | B11: rakip adındaki satır sonu görev metnine ayrı yönerge satırı ekliyordu; ajanda yazma araçları açıktı | Alanlar tek satır ve tırnaklı; rakip analistinde Write/Edit kapalı | ölçülmedi | yardım etti (test) |

**Sahada:** henüz yok. İlk ücretli üretimden önce ElevenLabs şema kaydı yeniden yapılır.

**Ders:** *Ne zaman:* bir izin araç çağrısının taşımadığı bir şeye (bayt, dosya içeriği) bağlıysa. *Ne yap:* o şeyi plugin'in kendi
betiğine taşı ve sonraki adımı betiğin kaydına bağla; araç adının kalıbına değil sunucunun kendisine göre eşleştir; "geçti" kaydını
kanıtsız kabul etme. *Dayanak:* bu sürümün yükleme ve eşleşme satırları. *Güven:* orta.

## 2.10.11 (2026-11-06): onay ve silme

**Değişiklikler**

| Bileşen | Tür | Etkilenen vaka / hücre | Gerekçe | Gözlenen fark | Harcama farkı | Karar |
|---|---|---|---|---|---|---|
| `servers/ad_memory/server.py` (`approval_call`), `admem/s_base.py` (`_user_approval`), `hooks/navigator.py` (`record_prompt`) | işleyiş (onay) | ücretli üretim, kapı ve silme onayı; çok markalı ajans | 2.10.10 bağımsız denetimi B1: boş oturumla modelin metni, başka markanın oturumundaki "evet" onay sayılıyordu | Boş oturum araçta reddediliyor; başka markaya bağlı oturumdaki mesaj geçmiyor (`tests/test_v21011_onay_silme.py`) | yok | yardım etti (test) |
| `admem/approval.py` (`check`) | işleyiş (onay biçimi) | bütün onaylar | B2: komut öneki, emoji, başka alfabe ve kesik kayıt reddi ya da şartı gizliyordu | Komut tam eşleşiyor ve ekleri denetleniyor; işaret, uzunluk ve kesik kayıt reddediliyor; başka dil yönlendiriliyor | yok | yardım etti (test) |
| `admem/s_memory.py` (`memory_forget`), `skills/memory/SKILL.md` | işleyiş (silme), skill | hafıza silme isteği | B4–B5: ret cümlesi siliyordu; günlük ayrıntısı ve oturum kopyası kalıyordu; yarım silme sürdürülemiyordu | Onay kullanıcının cevabından; ayrıntı ve oturum temizleniyor; kalan yerler içeriksiz kaydedilip yeniden deneniyor | yok | yardım etti (test) |
| `admem/s_meta.py` (`metrics_import_csv`) | işleyiş (profil ayrımı) | çok markalı ajans | B6: başka markanın klasöründeki döküm içe alınıyordu | Reddediliyor, sıfır satır yazılıyor | yok | yardım etti (test) |
| `commands/onayla.md` | komut | onay komutu | B2 | Komutun arkasına şart yazılmayacağı söyleniyor | ölçülmedi | ölçülmedi |

**Sahada:** henüz yok.

**Ders:** *Ne zaman:* bir onay serbest metinle ya da birden çok bağlamdan gelebiliyorsa. *Ne yap:* onayı kullanıcının kendi mesajına ve
mesajın yazıldığı bağlama bağla; komut biçimini önekle değil tam eşleşmeyle tanı; ret ve şart için izin listesi dışındaki her işareti
yeniden sorma nedeni say. *Dayanak:* bu sürümün onay satırları. *Güven:* orta.

## 2.10.10 (2026-11-06): bağımlılık güncellemesi

**Değişiklikler**

| Bileşen | Tür | Etkilenen vaka / hücre | Gerekçe | Gözlenen fark | Harcama farkı | Karar |
|---|---|---|---|---|---|---|
| `servers/ad_memory/uv.lock` (Pillow 13, certifi) | bağımlılık | fotoğraf yükleyen her kullanıcı | Dış ürün denetimi B9: Pillow 12.3.0'da 39, certifi'de 2 güvenlik bildirimi | pip-audit temiz; fotoğraf ve HEIC testleri geçiyor (`tests/test_v21010_bagimliliklar.py`) | yok | yardım etti (test) |
| `templates/remotion/package.json`, `package-lock.json` (Remotion 4.0.540, zod 4.6.7) | bağımlılık | render eden her kullanıcı | Dış ürün denetimi B9: npm audit 10 yüksek, 1 orta | npm audit temiz; tür denetimi geçti, örnek render alındı | yok | yardım etti |
| `scripts/setup/bagimlilik_denetimi.py`, CI adımı | yayın denetimi | yok | B9: bildirimler yayından önce görülmüyordu | Her CI koşusunda rapor, yüksek bildirimde uyarı | yok | ölçülmedi |

**Sahada:** henüz yok. Müşteri güncellemesi değişen Python ve npm bağımlılıklarını indirir.

**Ders:** *Ne zaman:* kilitli bağımlılık uzun süre değişmiyorsa. *Ne yap:* güvenlik raporunu her CI koşusunda üret, büyük sürüm
yükseltmesini ayrı sürümde ve gerçek dosya yollarıyla dene. *Dayanak:* bu sürümün Pillow ve Remotion satırları. *Güven:* orta.

## 2.10.9 (2026-11-06): kişisel içerik, silme ve profil ayrımı

**Değişiklikler**

| Bileşen | Tür | Etkilenen vaka / hücre | Gerekçe | Gözlenen fark | Harcama farkı | Karar |
|---|---|---|---|---|---|---|
| `servers/ad_memory/admem/s_creative.py` (`edit_plan_validate`, `edit_plan_save`, `creative_register`, `creative_set_qc`) | işleyiş (kapı) | yorum ya da kişili çekim kullanan marka | Dış ürün denetimi B4: kart metni, puanı ve adı plandan geliyordu; izinsiz kişili klip kaydediliyordu | Kart kayıttan; izinsiz kişi ve geri çekilme kayıt ve QC'de duruyor (`tests/test_v2109_kisisel_icerik.py`) | yok | yardım etti (test) |
| `admem/util.py` (`backup_inventory`), `s_memory.py` (`memory_forget`), `s_base.py` (`backup`), `scripts/setup/db_restore.py` | işleyiş (silme) | güncelleme yapmış her müşteri | Dış ürün denetimi B7: güncelleme yedeği unutmadan ve kurtarma listesinden kaçıyordu | Tek envanter; açılamayan kopya "tamamlandı" demiyor | yok | yardım etti (test) |
| `s_creative.py` (`asset_register`), `hooks/meta_guard.py` (`account_mismatch`) | işleyiş, hook | çok markalı ajans | Dış ürün denetimi B8: başka profilin dosyası ve hesabı karışabiliyordu | Başka profil klasörü reddediliyor, dış dosya kopyalanıyor, hesap karşılaştırılıyor | yok | yardım etti (test) |
| `admem/util.py` (`file_lock`), `hooks/plugin_mode.py`, `hooks/navigator.py`, `hooks/stop_check.py` | hook, işleyiş | paralel araç çağrısı | Dış ürün denetimi B12: kilit alınamazsa kilitsiz yazılıyordu; navigator kilitsiz yazıyordu | Kilit yoksa yazılmıyor; hook'lar yalnızca değişen alanı yazıyor | yok | yardım etti (test) |
| `.claude-plugin/plugin.json` (`language`), `s_base.py` | yapılandırma | yok | Dış ürün denetimi B11: İngilizce seçeneği hiçbir yerde uygulanmıyordu | Seçenek kaldırıldı | yok | yardım etti |
| `skills/memory/SKILL.md` | skill | unutma isteği | B7 | Açılamayan kopya kullanıcıya söyleniyor | ölçülmedi | ölçülmedi |

**Sahada:** henüz yok.

**Ders:** *Ne zaman:* bir izin ya da silme birden çok kopyaya dokunuyorsa. *Ne yap:* kopyaları tek envanterden say ve izni kullanım anında
yeniden denetle; okunamayan kopyayı "tamamlandı"ya katma. *Dayanak:* bu sürümün yorum kartı ve unutma satırları. *Güven:* orta.

## 2.10.8 (2026-11-06): koç ve rapor doğruluğu

**Değişiklikler**

| Bileşen | Tür | Etkilenen vaka / hücre | Gerekçe | Gözlenen fark | Harcama farkı | Karar |
|---|---|---|---|---|---|---|
| `scripts/analytics/coach.py` (`cost_measured`) | işleyiş (koç) | eksik sonuçlu kampanya × koç | Dış ürün denetimi B6: ölçülmemiş sonuç 0 sayılıp "kapat" öneriliyordu | Harcama yalnızca sonucun ölçüldüğü günlerden; kapsama yetmezse "yetersiz ölçüm" (`tests/test_v2108_koc_rapor.py`) | yok | yardım etti (test) |
| `scripts/analytics/coach.py` (`budget_gate`) | işleyiş (koç) | harcama sınırı dolu marka × koç | Dış ürün denetimi B6: sınır uyarısı varken "büyüt" öneriliyordu | Sınır dolu ya da yakınsa "büyüt" → "tut" | yok | yardım etti (test) |
| `servers/ad_memory/admem/s_meta.py` (`metrics_query`) | işleyiş (rapor) | gelir ya da sonuç ölçülmemiş rapor | Dış ürün denetimi B5: gelir yokken ROAS 0 yazılıyordu | Eşli toplam ve kapsama; ölçülmeyen değer boş | yok | yardım etti (test) |
| `servers/ad_memory/admem/s_meta.py` (`metrics_import_csv`, `metrics_ingest`) | işleyiş (içe alma) | Meta CSV yükleyen her kullanıcı | Dış ürün denetimi B5: aynı reklam-gün son satır kazanıyor, aylık satır ve para birimi denetlenmiyordu | Dönem satırı, para birimi uyuşmazlığı ve yinelenen satır reddediliyor | yok | yardım etti (test) |

**Sahada:** henüz yok.

**Ders:** *Ne zaman:* bir oran ya da karar iki ölçüme dayanıyorsa. *Ne yap:* ikisinin de ölçüldüğü satırları eşle, kapsamayı göster;
ölçülmemişi sıfır sayma. *Dayanak:* bu sürümün koç ve rapor satırları. *Güven:* orta.

## 2.10.7 (2026-11-06): yayın engelleri

**Değişiklikler**

| Bileşen | Tür | Etkilenen vaka / hücre | Gerekçe | Gözlenen fark | Harcama farkı | Karar |
|---|---|---|---|---|---|---|
| `servers/ad_memory/pyproject.toml`, `uv.lock` (`tzdata`), `scripts/setup/kurulum_dogrula.py` (`tz_check`), CI Windows işi | bağımlılık, kurulum | her ürün × her kullanıcı (Windows) | Dış ürün denetimi B3: 2.10.6'da saat dilimi verisi kilitten düştü | Sistem verisi olmadan marka kaydı geçiyor (`tests/test_v2107_yayin_engelleri.py`) | yok | yardım etti (test) |
| `servers/ad_memory/admem/approval.py`, `s_base.py::_user_approval`, `hooks/navigator.py` (`record_prompt`), onay araçları (`session_id`) | işleyiş (kapı) | bütün kapılar, ücretli üretim, koç maddeleri, playbook, hata defteri | Dış ürün denetimi B1: olumsuz ya da modelin yazdığı metin onay sayılıyordu | Onay kullanıcının son mesajından; ret, şart ve eski mesaj geçmiyor | yok | yardım etti (test) |
| `servers/ad_memory/admem/s_creative.py` (`generation_approve`, `generation_reserve`) | işleyiş (maliyet) | ücretli üretim kullanan her kullanıcı, iki oturumlu ajans | Dış ürün denetimi B1: iki bağlantıda 120 onayı 900'lük fiyatı geçiriyordu | Koşullu onay yazımı, rezervasyonda üst sınır, 30 dk süre, tek açık fiyat | ölçülmedi | yardım etti (test) |
| `hooks/cost_guard.py` (`upload_decision`, `_finalize_decision`), `s_legal.py` (izinde yol) | hook | kişi sesi/yüzü/yorumu kullanan marka | Dış ürün denetimi B2: aynı ad ve boyutta başka içerik ve geri çekilen izinle tamamlama geçiyordu | İçerik özeti yükleme ve tamamlama anında yeniden hesaplanıyor | yok | yardım etti (test) |
| `KURALLAR.md` K02, K05; ilgili skill satırları ve `commands/onayla.md` | kural | bütün kapılar | B1 | Araç imzaları ve kural metni `session_id`'yi söylüyor | ölçülmedi | ölçülmedi |

**Sahada:** henüz yok. Temiz Windows kurulumu ve bir örnek reklam bu sürümün kabul koşulu.

**Ders:** *Ne zaman:* bir koruma kullanıcının iznine dayanıyorsa. *Ne yap:* izni modelin aktardığı metinden değil, kullanıcının kendi
eyleminin kaydından al ve izin verilen şeye (fiyat, sürüm, dosya içeriği) bağla. *Dayanak:* bu sürümün onay ve dosya izni satırları.
*Güven:* orta.

## 2.10.6 (2026-11-06): eval araçları

**Değişiklikler**

| Bileşen | Tür | Etkilenen vaka / hücre | Gerekçe | Gözlenen fark | Harcama farkı | Karar |
|---|---|---|---|---|---|---|
| `evals/kor_kiyas.py` (`kayit`, kayıt denetimi) | admin aracı | bütün karşılaştırmalar | Dış kod denetimi: kayıt hangi ham dosyaya ait olduğunu taşımıyordu | Ham dosya özeti ve Claude sürümü denetleniyor (`tests/test_v2106_eval_araclari.py`) | yok | yardım etti (test) |
| `evals/kor_kiyas.py` (rapor) | admin aracı | bütün karşılaştırmalar | Dış kod denetimi: bant ortalaması tek koşudaki düşüşü gizleyebiliyordu | Her vakanın ham koşu puanları tabloda | yok | yardım etti (test) |
| `evals/kor_kiyas.py` (`load_answers`) | admin aracı | kör kıyas | Dış kod denetimi: hakem metni cevap sanılabiliyordu | Hakem anahtarları atlanıyor; birden çok aday varsa durur | yok | yardım etti (test) |
| `evals/ezber_denetimi.py` (`find`), `evals/senaryo-matrisi.json` | admin aracı | alıntı izinli vakalar | Dış kod denetimi: aynı satırda izinli alıntı izinsiz kopyayı gizliyordu | Gizli kalan bir cümle-sınırı parçası çıktı; iki cümle tek alıntı yapıldı (plugin metni değişmedi) | yok | yardım etti (test) |
| `servers/ad_memory/pyproject.toml`, `uv.lock` | bağımlılık | yok | `pandas` ve `duckdb` hiçbir yerde içe aktarılmıyordu | Kurulum küçüldü; 715 test geçti | yok | yardım etti |

**Sahada:** müşteri tarafında değişiklik yok.

**Ders:** *Ne zaman:* bir denetim izin listesiyle çalışıyorsa. *Ne yap:* izin, aynı yerdeki başka bir bulguyu örtmesin; her bulgu ayrı
değerlendirilsin. *Dayanak:* bu sürümün ezber denetimi satırı. *Güven:* orta.
