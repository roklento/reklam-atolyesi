# Reklam Atölyesi (reklam-atolyesi) · 2.10.32

Meta video reklamlarını **rakip analiziyle stratejiden yayın paketine** kadar üreten, yayındaki reklamları matematikle okuyup koçluk
yapan ve her turda öğrenen bir Claude Code plugin'i. Marka, reklam hesabı ve ürünler **profil verisidir**; plugin kodu markadan bağımsızdır.

## Kurulum
**Dağıtılan kurulum (Windows):** Müşteri, kurulum paketindeki `kur.cmd` dosyasını çalıştırır. Betik sırayla şunları yapar:
1. Özel GitHub marketplace'ini ekler.
2. Plugin'i `--config data_dir=<klasör>` ile kullanıcı kapsamında kurar.
3. Plugin'in `scripts/setup/windows/kurulum.ps1` adımlarını çalıştırır: araçlar, `.venv`, `.node`, sonra `scripts/setup/kurulum_dogrula.py`.

Doğrulama sırası:
1. Duman testi.
2. Türkçe render ve galeri; referans karelerle karşılaştırılır.
3. `doctor --write-ok`.

Müşteri paketinde (`musteri-paketi/`) `kur.cmd` yalnızca ilk kurulumu yapar (yarıda kalan kurulumu kaldığı yerden sürdürür);
tamamlanmış kurulumun güncellemesi `guncelle.cmd` ile testsiz yapılır (yedek, plugin, değişen bağımlılıklar, migration). Depo kökündeki
eski `kur.cmd` hem kurulum hem güncelleme yapar: yedek alır ve `doctor --update` çalıştırır.

**Yerel marketplace (geliştirme):** Plugin'in üst klasöründeki `.claude-plugin/marketplace.json` (adı `reklam-atolyesi`) kullanılır.
Plugin bu klasörden yerinde okunur. `data_dir` kurulumda verilir (verilmezse sorulur):

```
claude plugin marketplace add <plugin-üst-klasörü>
claude plugin install reklam-atolyesi@reklam-atolyesi --scope user --config data_dir=<veri-klasörü>
```

## Başlatma
Yeni bir Claude Code oturumu açın ve yalnızca şunu yazın:

```
reklam-atolyesi
```

İlk açılışta: canlı kurulum kontrolü → `/mcp` ile **ElevenLabs** ve **Meta Ads (salt okuma)** OAuth bağlantıları → marka tanışması.
Sonrasında arayüz **sabit** numaralı ana menüdür (navigator); komut yazmanız beklenmez. Maddeler ve numaralar hiç değişmez
(`hooks/menu.json`); metni model değil `hooks/menu.py` üretir. Her an "menü" yazmak ana menüye döndürür (yarım iş devam notuna
kaydedilir, "1. Devam et" oradan sürdürür). Tek sayı yalnızca son ekran ana menüyse menü maddesidir. "çık" plugin modundan çıkar.

## Döngü
Brief → rakip analizi → strateji (kapı) → konsept görüşmesi (kapı) → çekim rehberi (kapı) → deneme → çekim → ingest → analiz →
stil yönleri (kapı) → malzeme (kapı: ses kararları + maliyet) → kurgu → ses (kapı: taslak) → varyasyon/export → QC (kapı) →
yayın paketi (kapı) → **insan yayına alır** → takip → koçluk (kapı) → öğrenme (kapı) → yeni tur.

Kapılarda sistem durur ve **açık onayınızı** bekler. Yaratıcı kararlar birlikte alınır; Claude bitmiş işi "onaylatmaz".

## Neler yapmaz
- Meta'ya yazmaz: reklam oluşturmaz, yayına almaz, bütçe değiştirmez (izin listesi hook'u + salt okuma OAuth).
- Onaysız ücretli üretim yapmaz: her ElevenLabs üretimi tahmin → kayıt → açık onay → tek kullanımlık atomik rezervasyon yolundan geçer.
- Rakip hesaplarına girmez, sosyal medya kazımaz; rakip varlıkları üretime girmez.
- AI ile insan yüzü/eli üretmez, ses klonlamaz, sahte yorum kullanmaz.

## Bileşenler
| Klasör | İçerik |
|---|---|
| `skills/` | navigator, 21 aşama skill'i (S00a–S17), 4 destek skill'i (`data-connection`, `dm-sales`, `organic`, `profile-check`), `memory`, `ref-system-map`, 7 referans skill'i (toplam 35) |
| `agents/` | meta-historian, competitor-analyst, creative-strategist, cinematographer, footage-analyst, art-director, editor, sound-designer, qc-reviewer, media-analyst, coach |
| `commands/` | `/reklam-atolyesi:basla`, `kurulum-kontrol`, `profiller`, `profil-ekle`, `profil-sec`, `tanis-marka`, `tanis-urun`, `meta-gecmis`, `yeni-kampanya`, `durum`, `sonraki`, `onayla`, `geri`, `rapor`, `rakip-analizi`, `takip`, `karar-hazirla`, `gece-uretim`, `bakim` |
| `workflows/` | `analyze-footage`, `analyze-competitors`, `render-variants`, `qc-review` (kapısız paralel işler; yedek yol: alt ajanlar) |
| `hooks/` | plugin modu ve navigator bağlamı, Meta izin listesi + Kütüphane sorgu bütçesi, ElevenLabs maliyet koruması, render mini-QC, Stop uyarısı |
| `servers/ad_memory/` | `ad-memory` MCP sunucusu (Python, SQLite WAL, FTS5 trigram, numaralı migration'lar) |
| `scripts/` | ingest, analiz, ses, kurgu planı, render, export, QC, Meta CSV, rekabet, analitik, hafıza, kurulum, duman testi |
| `templates/` | Remotion projesi ve 42 bileşenli kütüphane, nötr stil kitabı, LUT, rapor şablonları |
| `vendor-skills/` | pinlenmiş, lisanslı hazır skill'ler (skill olarak kaydedilmez; `OVERRIDES.md` önce okunur) |
| `system_manifest.json` | sistemin kendi haritası, test sonuçları, sapmalar, canlı kontrol tanımları |

## Veri
Bütün durum `data_dir` altındadır (userConfig; plugin klasörüne durum yazılmaz): `db/ad-memory.sqlite`, `.venv`, `.node`,
`profiles/<profil>/…`, `memory/system/`, `logs/`, `backups/`, `.sessions/` (geçici oturum durumu). Yedekler haftalık ve her
migration öncesi alınır; son 8 yedek tutulur. Denetim ve geri dönüş: `<py> scripts/setup/db_restore.py check --data-dir <dd>`,
`restore --data-dir <dd> --backup <dosya> [--confirm]` (Claude Code kapalıyken; mevcut veritabanı `db/onceki-<zaman>/` altında kalır).

## Geliştirici notları
- Kurulumu Claude'un yürüttüğü (etkileşimsiz) durumda: `kurulum.ps1 -DataDir <data_dir> -GlobalSkills tasi|birak` (çakışan genel skill
  kararı; varsayılan `sor` kurulum penceresinde sorar).
- `<py>` = `<data_dir>/.venv/Scripts/python.exe` (Windows) ya da `<data_dir>/.venv/bin/python` (macOS/Linux).
- Testler (plugin kökünden): `<py> -m pytest tests -q -p no:cacheprovider` (FFmpeg PATH'te olmalı).
- Statik kurulum kontrolü: `<py> scripts/setup/doctor.py --data-dir <data_dir>`.
- `hooks/hooks.json` kurulum işletim sistemine göre üretilir; plugin başka bir işletim sistemine taşınırsa `<py> scripts/setup/gen_config.py <plugin-kökü>`
  yeniden çalıştırılmalıdır (doctor uyumsuz yorumlayıcı yolunu kırmızı gösterir).
- Hook ve `.mcp.json` üretimi: `scripts/setup/gen_config.py <plugin-kökü>` (exec biçimi; Windows/posix yorumlayıcı yolu).
- `ad-memory` sunucusu `uv run` ile değil, `data_dir` sanal ortamının Python'uyla `servers/ad_memory/server.py` olarak başlar.
  - Sanal ortam: `uv sync --project servers/ad_memory --frozen --no-install-project` (yalnızca bağımlılıklar).
  - Kod her zaman yüklü plugin sürümünün klasöründen okunur.
  - Gerekçe: Dağıtılan kurulumda her sürüm ayrı bir önbellek klasörüne kopyalanır.
- Vendor güncelleme: `scripts/setup/update-vendor.sh <repo> <commit>` (fark incelemesi ve insan onayı).
- Lisanslar: `vendor-skills/THIRD_PARTY_NOTICES.md`; Remotion ve ElevenLabs kullanım koşulları `skills/ref-legal-tr-meta`.

## Müşteri paketi
Deponun `musteri-paketi/` klasöründe ilk kurulum (`kur.cmd`) ve testsiz güncelleme (`guncelle.cmd`) ayrıdır.
Eski kök kurulum betikleri aynı davranışı korur. Yeni güncelleyici SQLite yedeği alır, plugin'i günceller,
yalnızca değişen bağımlılıkları alır ve gerekli migration'ları uygular. İlk kurulumu tamamlamış kullanıcıda
toplu canlı kabul testleri açılışta tekrarlanmaz; önceki test kayıtları değiştirilmez.
Gerçek araç hataları `PostToolUseFailure` ile yerel loga yazılır; kullanıcıya bir kez "hata defterine yazıp geliştiriciye gönderelim mi?" diye sorulur (2.8.0).
Kaynak: https://code.claude.com/docs/en/hooks#posttoolusefailure
Python/Claude başlayamıyorsa hook çalışamaz; kullanıcı ekrandaki hatayı iletir. Arka plan log izleyicisi yoktur.

## Sürüm notları
**2.10.32** — canlı kabul denemesinin adımları yazılı ve sonuçları zorunlu
- Migration yok, yeni bağımlılık yok. Müşteri paketi değişmedi (ZIP yeniden gönderilmez).
- **Kabul adımları (`scripts/setup/manifest.py` `ACCEPTANCE_STEPS`):** kurulum kontrolü "kabul listesini uygula" diyordu ama liste hiçbir
  dosyada yazmıyordu. Sekiz adım artık `system_manifest.json` içindedir; ücretli çağrı ve Meta çağrısı içermez.
- **Kanıtsız "geçti" yazılamaz (`runtime_record`):** `acceptance_16_5` için her adımın sonucu bir dosyada istenir; test profili
  veritabanından da denetlenir. Güncellenen müşteride bu deneme kendiliğinden yeniden başlatılmaz.
- **ElevenLabs'te boş çalışma birikmez:** kurulum kontrolü ve kampanya, fiyat sorgularında aynı `flow_id` değerini kullanır.
**2.10.31** — yarıda kalan ilk kurulum geçen uzun adımları tekrar etmez
- Migration yok, yeni bağımlılık yok. Müşteri paketi değişmedi (ZIP yeniden gönderilmez).
- **Geçen adımların kaydı (`scripts/setup/kurulum_dogrula.py` `GecenAdimlar`):** duman testi, Türkçe video ve galeri geçince sonucu
  `<data_dir>/logs/gecen-adimlar/` altına yazılır. `kur.cmd` yeniden çalıştırılınca bu adımlar tekrar edilmez, yalnızca kalanlar çalışır.
- **Ne zaman kullanılmaz (`setup_fingerprint`):** eklentinin herhangi bir dosyası, Python paketleri, video programları, Node, FFmpeg ya
  da işletim sistemi değiştiyse; sonuç 24 saatten eskiyse; saklanan dosya bozuksa; parmak izi hesaplanamıyorsa. Güncellemede hiç
  kullanılmaz. Düşen adım saklanmaz. Son denetim (doctor, bütün testler) her denemede baştan çalışır. Kurulum bitince kayıt silinir.
**2.10.30** — son kontrol kurulu eklentide depo dosyalarını aramaz
- Migration yok, yeni bağımlılık yok. Müşteri paketi değişmedi (ZIP yeniden gönderilmez).
- **Depo testleri (`tests/conftest.py` `depo_testi`):** on test, deponun kökündeki dosyaları (müşteri paketi, CI tanımı, `CLAUDE.md`, git
  kaydı) okuyor. Kurulu eklentide bu dosyalar olmadığı için her ilk kurulumun son kontrolü kırmızı bitiyordu. Bu testler artık yalnızca
  kaynak depoda çalışır, kurulu eklentide atlanır.
- **CI (`kurulu-duzen` işi):** bütün testler, eklentinin yalnızca kendi klasörünün bulunduğu düzende Linux ve Windows'ta da çalışır.
**2.10.29** — ilk kurulumun son kontrolünü düşüren iki hata daha
- Migration yok, yeni bağımlılık yok. Müşteri paketi değişmedi (ZIP yeniden gönderilmez).
- **Sabit kapanış kartı donma sayılmaz (`scripts/qc/checks.py` `still_endcards`, `black_freeze(plan=)`; `self_review.py`):** 2.10.5'ten
  beri dosya sonuna kadar süren donma da yakalanıyor; animasyonu bitip sabit duran kapanış kartı bu yüzden teknik QC'den kalıyordu (duman
  testinin 4. adımı ve gerçek videolar). İçinde video katmanı olmayan `endcard` sahnesinin içinde kalan durma `endcard_hold`'a yazılır.
  Kapanıştan önce başlayan ya da kapanıştaki videonun donması hâlâ hatadır; plan verilmezse kural eskisi gibidir.
- **Doctor'ın sabit yol maddesi (`hooks/upload_guard.py`):** 2.10.20'de eklenen bir yorumdaki örnek Windows yolu "hook'larda gömülü yol yok"
  maddesini her kurulumda kırmızı yapıyordu. Örnek düzeltildi; madde artık otomatik testlerde de çalışır (`doctor.hooks_with_fixed_paths`).
**2.10.28** — kurulumdaki duman testi kendi onay cümlesine takılıyordu
- Migration yok, yeni bağımlılık yok. Müşteri paketi değişmedi (ZIP yeniden gönderilmez).
- **Duman testi (`scripts/selftest/smoke.py`):** sentetik marka ve ürün tanışmasını "onaylıyorum (duman testi)" ile onaylıyordu. 2.10.19'dan
  beri onay yalnızca onay sözcüklerinden oluşmalı; ek açıklama onay sayılmıyor. 1. adım düşüyor, verisine dayanan 3, 4 ve 5. adımlar da
  düşüyordu; her ilk kurulumun son kontrolü "geçmedi" ile bitiyordu. Onay cümlesi "onaylıyorum" oldu. Duman testi otomatik testlerde
  yoktu; hızlı adımları (1, 2, 5, 9) artık `tests/test_v21028_duman_testi.py` ile her koşuda çalışıyor.
- **Render ilerlemesi (`scripts/render/render.py`, `render.mjs`):** `REKLAM_RENDER_ILERLEME` varsa render.mjs'nin ilerleme satırları
  adım kaydına akar (`galeri.log`, `turkce-render.log`); her işin sonunda `n`/`of` yazılır. Son kontrol bu değişkeni verir. Galeri
  yavaş bilgisayarda uzun sürebiliyor ve kayıt boş kaldığı için takıldı sanılıyordu.
- **Galeri hızlandı (`render.py gallery`, `render.mjs` `shareBrowser`):** karşılaştırma bileşen başına 4 kare kullanıyordu ama 60 karelik
  video hazırlanıyordu. Artık yalnızca o 4 kare çizilir ve tarayıcı bir kez açılır. 4 bileşenlik ölçümde 68 sn'den 32 sn'ye indi
  (hazırlık dahil); 42 bileşen inceleme referansıyla tutuyor (ortalama 42,8 dB, eşik 30). Video kodlamasını Türkçe final render sınar.
**2.10.27** — yarım ilk kurulumda güncelleyicinin bıraktığı kilit dosyası
- Migration yok, yeni bağımlılık yok. **Müşteri paketi değişti (ZIP yeniden gönderilir):** `guncelle.ps1`.
- **Kurulum (`scripts/setup/windows/kurulum.ps1`, `scripts/setup/doctor.py`):** güncelleyicinin `.guncelleme.lock` ve
  `.guncelleme-python-sha256` dosyaları veri klasöründe kabul edilir. İlk kurulum bitmeden `guncelle.cmd` çalıştırılınca kalan kilit,
  `kur.cmd`'yi "veri klasörü boş değil" diye durduruyordu. Kurulumun kabul listesi doctor'unkiyle aynı (`.gorsel` eklendi).
- **Güncelleyici (`musteri-paketi/guncelle.ps1`):** `.kurulum-statik-tamam` yoksa (ilk kurulum son kontrolü geçmemişse) veri
  klasörüne bir şey yazmadan durur ve `kur.cmd`'yi çalıştırmasını söyler.
**2.10.26** — Windows kurulumunda son kontrolün süre aşımında sessizce kapanması
- Migration yok, yeni bağımlılık yok. Müşteri paketi değişmedi (ZIP yeniden gönderilmez); düzeltme plugin içindeki kurulum adımlarında.
- **Özet her durumda yazılır (`scripts/setup/kurulum_dogrula.py`):** bir adım süre sınırını aşınca ya da beklenmeyen bir hata olunca
  program önceden özet dosyası yazmadan kapanıyordu; kurulum penceresi yine de "ayrıntılar şu dosyada" diyordu. Artık süre aşımı adımın
  ayrıntısına (`sure_asimi`, `kayit`, `son_satirlar`) yazılır, beklenmeyen hata "Beklenmeyen hata" adımı olur, özet her durumda
  `logs/kurulum-dogrulama-<zaman>.json`'dadır. Adım çıktıları ve `ilerleme.txt` `logs/kurulum-dogrulama-<zaman>/` klasöründe
  (PowerShell 5.1 kayıt dosyası bu programın çıktısını yazmaz); başarıda klasör silinir.
- **Takılan test adıyla durur (`tests/conftest.py`):** kurulum testleri `REKLAM_TEST_SURE_SINIRI` (300 sn) ile çalışır; bir test bu süreyi
  aşarsa adı ve yığını `takilma-*.txt`'ye yazılır, test ortamı durur, özet `takilan_testler` alanında gösterir. Testler normalde 2 dakikada biter.
- **Alt süreçler dosyaya yazar (`scripts/lib/common.py` `run_logged`):** duman testi, render, galeri, doctor ve doctor içindeki testler
  çıktıyı boruya değil dosyaya yazar, girişleri kapalıdır, süre dolunca süreç ağacı (`taskkill /T`) durdurulur. Windows'ta açık kalan bir
  torun süreç boruyu tutup süre sınırından sonra da bekletebiliyordu. `doctor._run` süre aşımında çökmez, maddeyi kırmızı yazar.
- **Kurulum penceresi (`scripts/setup/windows/kurulum.ps1`):** özet dosyası yoksa "dosyayı gönderin" demez; ekran görüntüsünü ve
  kayıt klasörünü ister. 5/5 başlığında ilerlemenin hangi klasöre yazıldığı söylenir.
- Hook testlerinin alt süreç sınırı 30 sn'den 120 sn'ye çıktı (Windows'ta ilk Python açılışı virüs taramasıyla yavaşlayabilir).
**2.10.25** — yorum cevap taslakları ve ürün türüne göre organik içerik fikirleri (admin revizesi, 10. madde)
- Migration yok, yeni bağımlılık yok. Müşteri paketi değişmedi (ZIP yeniden gönderilmez).
- **Organik fikirler (`scripts/organic/candidates.py`):** `--product-type physical|handmade|digital|service` ve `--seasonal` ile reklam
  kliplerinden kendiliğinden çıkmayan, güven veren içerik fikirleri (`ideas`: yapılış, çalışma yeri, yakın plan ayrıntı, ekran kaydı,
  işin yapılışı, sık gelen soru, kamera arkası). Tür bilinmiyorsa fikir üretilmez, kullanıcıya sorulur. Klipler iki haftayı
  doldurmuyorsa boş günlere çekim isteyen fikirler girer.
- **Yorum cevap taslakları (`skills/organic` 4a):** kullanıcının yapıştırdığı yorumlar türe ayrılır (satın almaya yakın soru, övgü,
  şikâyet, genel soru, spam); taslaklar sohbette verilir, yorum ve kullanıcı adı kaydedilmez, gönderimi kullanıcı yapar. Mesaja geçen
  kişi `source_detail="comment"` ile kaydedilir.
- **Çekim rehberi:** isteğe bağlı "Organik için kısa çekimler" bölümü (çekim menüsüne girmez).

**2.10.24** — teklif takibi, huni uyarısı, test sonrası talimatı ve organik "yapılmaz" kuralı (admin revizesi, 6–10. maddeler)
- **Migration 011** (`dm_threads.quote_valid_until`, `source_detail`; yalnızca sütun ekler). Yeni bağımlılık yok. Müşteri paketi
  değişmedi (ZIP yeniden gönderilmez); güncelleyici migration'ı uygular.
- **Teklif takibi (`s_dm`):** ileri tarihli takip zamanı artık kabul ediliyor (önceden "gelecekte olamaz" diye reddediliyordu; takip
  tarihi pratikte kullanılamıyordu). Teklife son geçerlilik günü (`valid_until`) yazılır. Takip zamanı verilmeyen teklife alıcı türüne
  göre takip önerilir (yerel: bireysel 1, kurumsal ve bayi 3 gün; son gün daha yakınsa o günün sabahı). `dm_follow_ups` gecikmiş,
  bugün ve bu hafta diye ayırır; teklif aşaması ve büyük tutar önce; ileri tarihli takibi olan konuşma "sessiz" diye listeye düşmez;
  son gününe 2 gün kalan teklif bugün grubunda.
- **Organik kaynak:** `source_detail` (profil, gönderi, yorum, hikâye; yalnızca organik). `dm_summary.by_source` konuşma ve satışı
  kaynağa göre verir; organik işin ölçütü takipçi değil bu sayıdır.
- **Huni uyarısı (`concept_diversity_check.warnings`):** normal turda bütün test fikirleri "almaya yakın" aşamasındaysa engel olmayan
  bir uyarı; kullanıcı devam edebilir.
- **Kreatif testi bittikten sonra:** yayın paketi, koçluk ve §7 resmi kaynakla güncellendi (okundu 2026-12-23): test reklamları
  kendiliğinden durmaz, kazanana bütçe kaymaz; kapatma kararı kullanıcının; testin takvimi yalnızca ölçüm penceresi.
- **Organik "yapılmaz":** takipçi satın alma, takip et/bırak, otomatik yorum ya da beğeni yok; çekiliş varsayılan değil.

**2.10.23** — yazı tipi ve sahne önbelleği (2.10.22 sonrası doğrulama)
- Migration yok, yeni bağımlılık yok. **Müşteri paketi değişti (ZIP yeniden gönderilir; 2.10.22 ZIP'i yerine bu gönderilir).**
- **Önbellek:** `scene_cache.lock_versions` `@fontsource/*` paket sürümlerini de taşır; aynı yazı tipi paketi güncellenirse eski sahne
  yeniden kullanılmaz. İlk render'da sahneler bir kez yeniden çizilir.
- **Güncelleyici:** `guncelle.ps1` video parçalarını yeniden kurarken (`npm ci`) markanın sonradan kurduğu `@fontsource/<ad>`
  paketlerini önce okur, sonra aynı sürümle yeniden kurar; önceden siliniyor, eski kampanyanın videosu yazı tipini bulamıyordu.
- Doğrulandı, değişiklik gerekmedi: vuruş dosyası çizimi değiştirmez (vuruşlar planda); `UserPromptExpansion` girdisindeki `prompt`
  kullanıcının yazdığı satırdır (resmi belge), navigator buna göre çalışıyor.

**2.10.22** — kurgu, izin geri çekme, yardımcı betikler ve kurulum (2.10.18 dış denetimi Y-02, Y-03, Y-07, O-02, O-03, O-04, O-06, O-07, D-02)
- Migration yok, yeni bağımlılık yok. **Müşteri paketi değişti (ZIP yeniden gönderilir):** `kur.ps1` ve `guncelle.ps1` en az Claude Code
  2.1.295 ister (hook'ların `onFailure` ayarı bu sürümü ister); güncelleyici de sürümü denetler ve gerekirse günceller; boş damga dosyası
  hata vermez. Kullanılmayan `session_menu_set` aracı kaldırıldı (152 araç).
- **Geçiş ve açıklama metni (Y-02):** `Master.tsx` geçiş başlamadan gelen sahneyi ilk karesinde dondurup çizer (önceden geçiş boşluğa
  açılıyordu). Şablon açıklama metnini (`disclaimer.text`) çizmez; metin bir yazı katmanında yoksa hazır plan geçmez, taslakta uyarıdır.
- **İzin geri çekme (Y-03):** önce/sonra, köşe video ve telefon ekranı bileşenlerinin kaynakları da taranır; yayındaki kreatif de eskir;
  durdurma maddesi hedef değeri (`PAUSED`) taşır, Meta'dan okunan durumla kapanabilir.
- **Organik öneri (O-02):** izni olmayan kişinin konuşma dökümü aday olmaz; varlık kaydı bulunamayan döküm izin denetimi notuyla gelir.
- **Hata hook'u (O-03):** kendi hatasında yalnızca plugin aracında ya da plugin modu açıkken konuşur.
- **Önizleme ve kareler (O-04):** `--fast` sahne önbellek anahtarına girer; ses efekti kareleri Türkçe karakterli Windows yoluna da yazılır.
- **Zamanlanmış işler (O-06):** başka oturumun kilidi yalnızca 180 dakikadan eskiyse uzlaştırılır; `analyze` ve `track` zamanlanmış
  modda soru sormaz; bakım, arşivlenmemiş kampanyanın adını verdiği rakip önizlemesini silmez.
- **Plugin taraması (O-07):** "VİDEO" gibi Türkçe büyük İ'li yazılar video desenine takılır; kapatılamayan plugin kullanıcı kabulü
  diye kaydedilmez (kurumun zorunlu tuttuğu plugin sapma olarak kalır).
- **Para birimi (D-02):** kapı mesajı örneklerinde sabit "TL" yerine hesabın para birimi.

**2.10.21** — talimat ile sunucu uyumu (2.10.18 dış denetimi Y-01, O-01, O-05)
- Migration yok, yeni bağımlılık yok. Müşteri paketi değişmedi (ZIP yeniden gönderilmez). Yeni MCP aracı: `creative_to_reserve` (153 araç).
- **Talimattaki biçimler sunucuyu çökertmez (Y-01):** düz sağlayıcı listesi (`providers: ["elevenlabs"]`) `brand_upsert`'te sağlayıcı
  sözlüğüne çevrilir, eski kayıt da okunur (`s_legal.normalize_permissions`); kanıtlanabilir iddiada `claim` anahtarı tanınır;
  `features` içindeki `taxonomy_version` ve `competitive_role` yok sayılır (sunucu kendisi yazar); hook tablosu S03'e dönülünce yeniden
  üretilir, önceki tablo `c<tur>-hooks-v<n>.csv` adıyla kenara alınır; kamerada konuşan kişi `measure.py` alan adlarıyla
  (`speech_detected`, `person_on_camera`, `people[].speaking`) tanınır. `analyze`, `compose`, `variants`, `brand-onboarding`,
  `product-onboarding` metinleri sunucuyla eşlendi; 11 skill'deki `gate_approve` örneğine `session_id` yazıldı.
- **CI sözleşme testi:** skill, ajan ve komut metinlerindeki her örnek araç çağrısı sunucunun gerçek parametreleriyle karşılaştırılır;
  onayı kullanıcının mesajından alan araçlarda `session_id` aranır.
- **Taslak denetimi (O-01):** tur belge başına sayılır; Meta metin taraması yüklenemezse uyarı gerçekten eklenir.
- **Son kontrolde kalan reklam (O-05):** `creative_to_reserve` düzeltilemeyen test reklamını bütün formatlarıyla yedeğe alır; S13 kapısıyla
  aynı "evet" ikisini de onaylar. Yayından sonra ya da hiç test reklamı kalmayacaksa yapılmaz. `qc-reviewer` düzeltme listesi biçimi iş
  akışıyla aynı (metin listesi); iş akışları Python'u tam yoluyla çağırır.
- `tests/test_v21021_talimat_sunucu.py`.
**2.10.20** — veri içe aktarma ve markalar arası sınır (2.10.18 dış denetimi K-01, K-02, K-03, Y-04, K-06, Y-06, Y-08, D-01)
- Migration yok, yeni bağımlılık yok. Müşteri paketi değişmedi (ZIP yeniden gönderilmez).
- **İngilizce Meta dökümü (K-01):** sütun adındaki para birimi yalnızca büyük harfli üç harflik koddur; "CTR (all)" artık "ALL para
  birimi" sanılıp dosyayı reddettirmez. Gerçek para birimi uyuşmazlığı ("Amount spent (USD)" / bağlam TRY) yine reddedilir.
- **Tek CSV okuyucu (K-02):** `util.decode_import` sipariş dosyası, Meta dökümü ve `meta_tools.py csv-check` için ortak. UTF-16 yalnızca
  bayt sırası işaretiyle seçilir; Excel'de Türkçe Windows kodlamasıyla kaydedilmiş dosya artık bozuk okunmaz.
- **Ondalık ayırıcı (K-03):** tutarın yanındaki para birimi ayıklanır ("12.50 USD"), tam kısmı 0 olan değer ("0.045") ondalıktır. Elde
  yalnızca "1.250" gibi değerler varsa sütun ayırıcısı yerel ayarı gösterir; çelişki ya da sekmeli dosyada tahmin edilmez, hiçbir satır
  yazılmadan `csv_decimal` / `decimal` sorulur.
- **Başka markanın klasörü (Y-04, K-06):** `_assert_not_other_profile` tek yardımcı; Meta dökümüne ek olarak sipariş dosyası, strateji
  belgesi, kreatif, üretim çıktısı ve yükleme izni dosyası da başka markanın klasöründen alınmaz.
- **Kişi izni (K-06):** `processing_permission_check` artık `data_kinds` okur; `face`, `voice`, `person` varsa gönderim kişisel veridir
  ve kişi izni (`consent_ids`) zorunludur. Yükleme koruması betiğin adını komutta aramak yerine komutun tek başına
  `<python> …/scripts/ingest/izinli_yukleme.py` olduğunu denetler (zincir, boru, yorum geçmez).
- **Unutma (Y-06):** bozuk oturum dosyası unutulan metni taşıyorsa silinir; silinemezse kalan yerlere yazılır ve aynı silme yeniden
  çağrılınca tamamlanır.
- **Ölçülmeyen oran (Y-08):** 3 saniyelik izlenme ya da tıklama hiç ölçülmediyse huni bölümünde oran "okunamadı" sayılır, %0 yazılmaz.
- **Pano (D-01):** harcanan kredi kampanyanın bütün üretimlerinden toplanır.
- `skills/materials`, `skills/meta-history`; `tests/test_v21020_veri_sinir.py`.
**2.10.19** — onay ve yayın kaydı (2.10.18 dış denetimi K-04, K-05, Y-05)
- Migration yok, yeni bağımlılık yok. Müşteri paketi değişmedi (ZIP yeniden gönderilmez).
- **Yayın kaydı kullanıcının kendi mesajından (K-04):** `launch_confirm` artık `session_id` ister ve teyidi `gate_approve` gibi
  kullanıcının bu oturumdaki son mesajından alır. "hayır, henüz yayınlamadım" ya da "yayına alalım mı?" turu S15'e kilitlemez
  (K04 geri dönüşü kapatırdı). Yayını bildiren sözler (`approval.LAUNCH_CORE`: "yayına aldım", "yayında"…) onaydır; paket onayında
  kullanılan mesaj yayın için yeniden kullanılamaz. Kimlik ve eşleme denetimleri mesaj tüketilmeden önce yapılır.
- **Günlük Türkçe onaylar (K-05):** "evet, devam edelim", "tamam, geçebiliriz", "evet, beğendim" gibi cevaplar onay sayılır; şartlı,
  olumsuz ya da soru biçimli cevaplar yine sayılmaz. "1.250" binlik ayırıcıyla 1250 okunur; karışık biçim eşleşmez.
- **Tek mesajda gösterilen kararlar tek "evet"le (K-05):** koçluk kapısı ve karar maddeleri (`coach:<tur>`), öğrenme kapısı ve kalıcı
  kurallar (`learn:<profil>`) aynı mesajı paylaşır; mesaj başka grubun ya da grupsuz bir onayın (ör. ücretli üretim) işinde geçmez.
- **Kalıcı kural (Y-05):** doğrulama turunun yapısı kaydedilmemişse kural önerilmez; kural onayı kural önerildikten sonra yazılmış olmalı.
- `skills/launch-pack` 12, `skills/coach` 12, `skills/learn`; `tests/test_v21019_onay_yayin.py`.
**2.10.18** — yazının okuma süresi, AI klipte ürünün değişmezleri, canlı ilerleme panosu (dış video aracı karşılaştırmasından)
- Migration yok, yeni bağımlılık yok. Müşteri paketi değişmedi (ZIP yeniden gönderilmez).
- **Okuma süresi uzunluğa göre:** yazı ekranda saniyede 15 harf (boşluk sayılmaz) + 0,5 sn pay kadar kalmalı, kısa yazıda alt sınır
  yine 1,5 sn. Önceden her yazıya sabit 1,5 sn yetiyordu; uzun bir fiyat ya da kargo cümlesi okunamadan geçebiliyordu. Kurgu planı
  denetimi (`admem.editplan.reading_seconds`) ve QC güvenli alan denetimi (`checks.py safe_zone`) aynı kuralı kullanır; `qc` ve
  `ref-legal-tr-meta` metinleri buna göre güncellendi.
- **AI klipte ürün değişmesin:** kurgu planındaki AI kaynağına `invariants` (ürünün değişmeyecek özellikleri: silüet, renk, kapak, etiket
  düzeni), `first_frame` ve `last_frame` (modele sabitlenen onaylı ürün kareleri) eklendi. Hazır planda AI kaynağında değişmez listesi
  yoksa, AI klipte ilk kare sabitlenmemişse uyarı verilir. `materials` §6: aynı liste hem prompt'un "değişmeyecekler" kısmı hem kabul
  kontrolünün ölçütüdür; elde olmayan görünüş (arka yüz, iç kısım) AI ile uydurulmaz.
- **Canlı ilerleme panosu (`scripts/analytics/pano.py`):** kampanyanın aşamalarını, onay bekleyen konuyu, kurgu planının sahnelerini,
  ücretli üretimleri ve harcanan krediyi gösteren, kendini yenileyen yerel bir sayfa. Veritabanını salt okuma kipinde açar, dışarıya
  istek göndermez. Navigator kurgu ya da ücretli üretim aşamasında bir kez önerir (§9); `/durum` da açabilir.
- `tests/test_v21018_okuma_degismez_pano.py`; `test_v152_safe_zone` örnek planındaki sahneler 3 sn'ye uzatıldı (uzun açılış yazısı).
**2.10.17** — yerel ürün ayırma ve "görseli hareketlendiren" skill'lerin çakışma denetimi (beş dış video skill'i değerlendirmesinden)
- Migration yok, çekirdek ortama yeni bağımlılık yok. Müşteri paketi değişmedi (ZIP yeniden gönderilmez).
- **Yerel ürün ayırma (`scripts/compose/cutout.py`):** ürün fotoğrafından saydam ürün (`<ad>.urun.png`), ürünün arkası doldurulmuş arka
  plan (`<ad>.arka.png`) ve maske. Ücretsizdir, fotoğraf bilgisayardan çıkmaz. Model BiRefNet-lite (MIT; boyut ve sha256 sabit, tutmazsa
  kullanılmaz); motor kendi sanal ortamında (`DD/.gorsel/cutout/.venv`: onnxruntime, numpy, pillow sabit sürüm; torch yok), yalnızca ilk
  kullanımda kullanıcıya sorularak kurulur (≈ 0,3 GB). Boşluk doldurma OpenCV ile, ek model yok. Önceden ürünü ayırmak yalnızca ücretli
  servisle mümkündü ve `Parallax25D` arka planda ürünün kendisini de taşıyordu (hareket edince ürün iki kez görünürdü). Ücretli yol,
  kullanıcı indirmek istemezse yedek olarak kalır. `ref-production-recipes` ve `ref-remotion-components` buna göre güncellendi; doctor
  `DD/.gorsel` klasörünü tanır.
- **Çakışma denetimi:** skill'in tetik metni (`when_to_use`) de okunur, çok satırlı ön bilgi değerleri birleştirilir; video desenlerine
  video dosyası çıktısı (mp4, webm), döngü animasyonu ve "hareketlendir/canlandır" eklendi. Bir görseli kısa videoya çeviren skill'ler
  (açıklamasında "video" geçmese de) artık gösterilir. Yalnızca GIF kaydı yapan araçlar (ör. tarayıcı kaydı) sayılmaz.
- `tests/test_v21017_urun_ayirma.py`.

**2.10.16** — video skill çakışması ve "önce kütüphanede ara" (dış araç değerlendirmesinden iki fikir)
- Migration yok, yeni bağımlılık yok. Müşteri paketi değişmedi (ZIP yeniden gönderilmez).
- **Kurulum denetimi (`global_skills`):** `~/.claude/skills` altına plugin olmadan, tek tek kurulan skill'lerden adı ya da açıklaması
  video üretimi/kurgu işini üstlenebilecek olanlar da gösterilir (`hooks/plugin_clash.json` video desenleri; yalnızca SKILL.md ön bilgisi
  okunur). Önceden yalnızca vendor adı ve `remotion*` adları yakalanıyordu; böyle kurulan bir video aracı plan → render → QC adımlarını
  atlatabiliyordu. "Dokunma" kararı artık ad bazındadır (`skills` alanı): sonradan kurulan yeni bir video skill'i yeniden sorulur.
  Adları listelemeyen eski kayıt yalnızca eski kuralın yakaladığı adları kapsar.
- **compose adım 7 + `ref-remotion-components` "İhtiyaca göre mevcut bileşen" tablosu:** yeni bileşen yazmadan önce kütüphane, profilin
  onaylı bileşenleri ve prop/sarmalayıcı birleşimleri denenir; yeni bileşen gerekirse bakılan en yakın bileşenler ve neden uymadıkları
  kurgu notuna yazılır.
- `tests/test_v21016_kutuphane_ve_skill_cakismasi.py`.

**2.10.15** — kapalı vaka doğrulayıcısı (yalnız admin araçları)
- Migration yok, yeni bağımlılık yok. Müşteri paketi değişmedi (ZIP yeniden gönderilmez); müşterinin gördüğü bir değişiklik yok.
- **`evals/kapali_dogrula.py`:** yeni kapalı vakaların biçimini ve yayın testinde çalışıp çalışmayacağını denetler, vaka metnini
  yazdırmaz. Sonuç ya "geçerli" ya da "vaka 2 · prompt.md: "Durum:" ile başlayan satır yok" gibi dosya ve alan adıdır; vaka adları
  da gizlenir (`--adlarla` yalnızca yazanın bilgisayarında). Kayıt, klasörler, ön bilgi, Senaryo/Durum/Kullanıcı satırları, ölçüt
  dosyaları (Geçer ve Kalır), açık vakalarla hücre çakışması, plugin metninden ve açık vakalardan 6 kelimelik kopya denetlenir.
- **`kor_kiyas.py kabul`** doğrulayıcıdan geçmeyen kapalı vakalarla kabul kaydı yazmaz.
- Manifestin `evals` özeti yerel `evals/kapali/` kopyasını saymaz; kopya yerindeyken kurulum kontrolü manifesti eski göstermez.
- `tests/test_v21015_kapali_dogrula.py`.

**2.10.14** — bakım ve yayın araçları (2.10.10 bağımsız denetimi B9, B13, B14, B15, B16, B17, B18, B19)
- Migration yok, yeni bağımlılık yok. **Müşteri paketi değişti** (`guncelle.ps1`): yeni ZIP gönderilmeli.
- **Güvenlik taraması dürüst sayar:** `bagimlilik_denetimi.py` npm'in hata yanıtını (ör. kayıt sunucusu 503) ya da okunamayan raporu
  "0 açık" değil "denetlenemedi" sayar; yüksek ya da kritik bildirim varsa 1 koduyla çıkar (CI adımı kırmızı görünür, işi durdurmaz).
- **Kör kıyas hakemi:** hakem hata koduyla biterse ya da karar satırı okunamazsa `karar.md` yazılmaz, komut 1 ile çıkar; sonraki
  çalıştırma o vakayı yeniden dener. Başarılı karar geçici dosyadan yerine taşınır.
- **Profil açma geri alınır:** profil klasörü açılamazsa profil satırı silinir ve anlaşılır bir hata verilir; tekrar deneme aynı adla
  açılır ("-2" kopyası oluşmaz). Salt okunur veritabanı açılışları her yerde dosya adresi biçimiyle yapılır ("#", "%" ve boşluk
  içeren klasör güvenli): `db_restore.py`, `doctor.py`, `memory_tools.py`, `plugin_mode.py`.
- **Güncelleyici:** hata mesajı "verileriniz yedeklendi" sözünü yalnız yedek gerçekten alındıysa ve yedeğin yeriyle birlikte söyler;
  yedek alınamazsa güncellemeye başlanmaz ve verilere dokunulmadığı söylenir.
- **Kök `kur.ps1`:** kurulum mantığının ikinci kopyası kaldırıldı; aynı parametreleri `musteri-paketi/kur.ps1`'e iletir.
- **Mixkit sesleri paketten çıktı:** `vendor-skills/ai-product-video/assets/audio/` (144 MP3 ve kaynak tablosu) silindi; Mixkit lisansı
  yeniden dağıtıma izin vermiyor. Efekt araması profil → Kenney (CC0) → Earshot (MIT) sırasıyla yapılır; organik ses (alkış, kalp
  atışı) bankada yoksa profil kütüphanesinden ya da ElevenLabs'ten (fiyat ve onayla) gelir.
- **Kapalı vakalar plugin deposundan çıktı:** kapalı vakalar artık proje dosyalarındaki `kapali-vakalar/` klasöründe durur; yönetici
  yayından önce bu klasörü `evals/kapali/` altına kopyalar (`.gitignore`). `senaryo-matrisi.json` yalnız açık vakaları taşır; kapalı
  kayıt o klasördeki `kapali-matris.json`'dadır.
  Klon yoksa `kor_kiyas.py puan` durur. 2.10.0'daki üç kapalı vaka depo geçmişinde göründüğü için yenileri yazılacak.
- **Kabul kaydı:** `kor_kiyas.py kabul` her müşteri sürümünün gerçek model sonucunu `evals/kabul/<sürüm>.json`'a yazar (commit,
  Claude sürümü, model, açık vaka puanları, kapalı vakaların yalnız özeti, harcama, süre, karar). Kaydı dolduracak ücretli koşu
  yönetici tarafında yapılır.
- `tests/test_v21014_bakim.py`.

**2.10.13** — video ve ölçüm doğruluğu (2.10.10 bağımsız denetimi B7, B8, B10, B20)
- Migration yok, yeni bağımlılık yok, müşteri paketi değişmedi.
- **Altyazı düzeltmesi videoda görünür:** sahne önbelleği anahtarına sahnenin aralığına düşen altyazı girdilerinin (metin, kelime,
  zaman) özeti girer; fiyatı düzeltilen altyazının sahnesi yeniden çizilir, değişmeyen sahneler yeniden kullanılır. Altyazısız sahnelerin
  anahtarı değişmedi.
- **Anlatıcısız miks durur:** `mix.py` planın beklediği anlatıcı ya da sahne sesi yoksa ya da o aralık sessizse miks yapmaz (çıkış 2).
- **Sayım sütunları her dilde aynı okunur:** gösterim, tıklama, sonuç gibi sütunlarda "1,250" ve "1.250" 1250'dir; ondalık ayırıcı
  yalnızca para/oran sütunlarından tahmin edilir; kesirli sayım dosyayı reddeder.
- **Ölçülmeyen sonuç sıfır değil:** A/B bölümü bir hücrede sonuç ölçülmemişse (ya da harcamanın çoğunda ölçülmemişse) kazanan ve
  olasılık vermez; rapor "karşılaştırma yapılmadı" der. Hiç ölçülmemiş sonuçta maliyet hesabı hedef olasılığı vermez.
- `tests/test_v21013_video_olcum.py`.

**2.10.12** — dosya izni ve araç sınırı (2.10.10 bağımsız denetimi B3, B11, B12)
- Migration yok, yeni bağımlılık yok, müşteri paketi değişmedi.
- **Kişisel dosya yalnızca izinli dosyadan gider:** `creative_create_asset_upload` sonrası baytları `scripts/ingest/izinli_yukleme.py`
  gönderir; betik izin kaydındaki dosyayı kendisi açar, içerik özetini ve kişi iznini yeniden denetler. Sağlayıcının verdiği yükleme
  kimliği ve adresi yeni `hooks/upload_guard.py` (PostToolUse) ile kaydedilir; tamamlama yalnızca aynı kimlikle ve betikle gönderilmiş
  dosyada geçer. Bekleyen yükleme adresine komutla ya da dosya yazarak doğrudan gönderim reddedilir. Kimliği okunamayan kişisel yükleme
  tamamlanmaz.
- **Meta koruması bütün araçlarda:** hook eşleşmesi plugin'in Meta sunucusunun bütün araçlarını (adı `ads_` ile başlamasa da) ve adında
  Meta reklam sunucusu geçen bağlantıları kapsar; izin listesinde olmayan reddedilir.
- **Tahmin desteği kanıtla:** `el_estimate_schema` "geçti" kaydı, data_dir altına kaydedilmiş canlı şema dosyası ister; şemada
  `estimate_only` görünmeyen araç reddedilir. Kayıt ElevenLabs araç sınıflarına bağlıdır. Eski (kanıtsız) kayıtla tahmin kapalıdır:
  kurulum kontrolünün ElevenLabs adımı bir kez yeniden yapılır.
- **Alt ajan görevinde serbest metin veri:** iş akışları rakip adı, dosya yolu gibi alanları tek satıra indirir, serbest metni tırnak
  içinde verir; rakip analistinde dosya yazma araçları kapalı.
- `tests/test_v21012_dosya_arac_siniri.py` (iş akışları node ile çalıştırılarak denenir).

**2.10.11** — onay ve silme (2.10.10 bağımsız denetimi B1, B2, B4, B5, B6)
- Migration yok, yeni bağımlılık yok, müşteri paketi değişmedi.
- **Onay oturumsuz alınmaz:** onay isteyen MCP araçları (`gate_approve`, `generation_approve`, `action_item_set_status`, `playbook_activate`,
  `feedback_export`, `memory_forget`) boş `session_id` ile çalışmaz. Serbest metinle onay yalnızca doğrudan (test) çağrısında kalır.
- **Onay markaya bağlı:** navigator her kullanıcı mesajıyla o anki markayı da saklar; başka markaya bağlı oturumda yazılan "evet" bu
  markanın işini onaylamaz.
- **Onay biçimi sıkılaştı:** `/onayla` yalnız tam komut olarak geçer ve arkasındaki metin de denetlenir ("/onaylama", "/onayla ama …"
  geçmez). Emoji, soru işareti, başka alfabe, 300 karakterden uzun ya da kaydı kesilmiş mesaj onay değildir. Başka dilde "yes" gelirse
  kullanıcıya Türkçe kısa cevap yazması söylenir.
- **Silme kullanıcının cevabıyla:** `memory_forget(session_id, item_id, profile_id)` onayı kullanıcının mesajından alır; "evet, sil" ve
  "bunu unut" geçer, "hayır, silme" hiçbir şey silmez.
- **Silme kalıntısız ve sürdürülebilir:** günlüğün ayrıntı alanı ve oturumda tutulan son mesajlar da temizlenir; okunamayan dışa aktarım
  "tamamlanmadı"ya sayılır. Açılamayan kopyalar içerik saklanmadan kaydedilir; aynı silme yeniden çağrılınca kalan yerler denenir.
  Yedek taraması `#` ve boşluk içeren veri klasöründe de çalışır.
- **CSV başka markadan alınmaz:** başka markanın klasöründeki Meta dökümü reddedilir; genel klasörler ve markanın kendi klasörü serbest.
- `tests/test_v21011_onay_silme.py`.

**2.10.10** — bağımlılık güncellemesi (bağımsız ürün denetimi B9)
- Migration yok, müşteri paketi değişmedi. Güncellenen bağımlılıklar: Pillow 12.3.0 → 13.0.0, certifi 2026.7.22 → 2026.10.23, Remotion
  paketleri 4.0.532 → 4.0.540, zod 4.5.4 → 4.6.7 (alt bağımlılık fast-uri de güncellendi). pip-audit ve `npm audit --omit=dev`
  bildirim bulmadı.
- Fotoğraf (HEIC dahil) ve EXIF yönü testleri eklendi. Remotion şablonu tür denetiminden geçti; örnek video (9:16, 90 kare) ve galeri
  görüntüsü bu sürümle render edildi.
- **Bağımlılık raporu:** `scripts/setup/bagimlilik_denetimi.py` Python ve npm kilitlerini tarar. CI'da her çalıştırmada rapor verir,
  yüksek ya da kritik bildirimde uyarı basar, yayını durdurmaz.
- `tests/test_v21010_bagimliliklar.py`.

**2.10.9** — kişisel içerik, silme ve profil ayrımı (bağımsız ürün denetimi B4, B7, B8, B11, B12)
- Migration yok, yeni bağımlılık yok, müşteri paketi değişmedi.
- **Yorum kartı kayıttan çizilir:** `ReviewCard` katmanındaki metin, puan ve gösterilen ad yorum kaydıyla aynı olmalı; farklıysa plan
  doğrulanmaz. Kaydedilen plana bu alanlar kayıttan yazılır. Planın kullandığı klipte izni olmayan ya da geri çekilmiş kişi varsa plan
  doğrulanmaz. `creative_register` ve QC "passed" kaydı yorum ve kişi izinlerini yeniden denetler.
- **Unut bütün yerel kopyaları kapsar:** `memory_forget`, yedek sınırı ve `db_restore.py check` tek yedek envanterini kullanır
  (`admem.util.backup_inventory`): sunucu yedekleri, güncelleme yedekleri (`guncelleme-*.sqlite`) ve geri dönüşte kenara alınan eski
  veritabanları. Açılamayan bir kopya varsa sonuç `local_copies_complete: false` döner.
- **Profil ayrımı:** başka bir profilin klasöründeki dosya `asset_register` ile kaydedilmez; profil klasörlerinin dışından gelen dosya
  profilin `inbox/` klasörüne kopyalanır. Meta koruması, hesap belirten okumada hesabı oturumdaki markanın hesabıyla karşılaştırır;
  hesap listesi gibi ortak çağrılar etkilenmez.
- **Oturum kilidi:** kilit süresinde alınamazsa değişiklik yazılmaz, geçici hata döner. Hook'lar ve sunucu tek kilit uygulamasını kullanır;
  navigator ve stop_check yalnızca değiştirdikleri alanları kilit altında yazar.
- Kullanılmayan dil seçeneği (`language`) kaldırıldı; plugin Türkçe çalışır.
- `tests/test_v2109_kisisel_icerik.py`.

**2.10.8** — koç ve rapor doğruluğu (bağımsız ürün denetimi B5–B6)
- Migration yok, yeni bağımlılık yok, müşteri paketi değişmedi.
- **Eksik ölçüm sıfır sayılmaz:** `metrics_query` toplamları ölçülmemiş alanlarda boş döner. ROAS ve sonuç başı maliyet yalnızca
  pay ve paydanın birlikte ölçüldüğü satırlardan hesaplanır (`*_coverage`); kapsama %80'in altındaysa boş kalır, 0 yazılmaz.
- **Koç:** maliyet harcamayı yalnızca sonucun ölçüldüğü günlerden alır. Kapsama yetmezse "kapat" ya da "büyüt" denmez, etiket
  "yetersiz ölçüm" olur. Toplam ya da reklam başı harcama sınırı doluysa ya da yaklaştıysa "büyüt" önerisi "tut"a döner
  (`gated: budget_limit`).
- **CSV içe alma:** bitişi başlangıçtan farklı (dönem toplamı) satır, başlıktaki para birimi ölçüm bağlamıyla uyuşmayan dosya ve aynı
  reklam-gün için ikinci satır içeren dosya reddedilir; hata mesajı hangi dışa aktarımın alınacağını söyler. `metrics_ingest` de aynı
  çağrıdaki yinelenen reklam-gün satırını reddeder. Aynı dosyayı yeniden yüklemek eskisi gibi çalışır.
- `tests/test_v2108_koc_rapor.py`.

**2.10.7** — yayın engelleri (bağımsız ürün denetimi B1–B3)
- Migration yok. Yeni bağımlılık: `tzdata` (Windows'ta saat dilimi verisi; 2.10.6'da pandas'la birlikte kilitten düşmüştü ve ilk
  marka kaydı "geçersiz saat dilimi" ile duruyordu). Kurulum doğrulamasının ilk adımı saat dilimi verisini denetler. CI'a Windows işi
  eklendi; müşteri paketi testleri orada gerçek PowerShell ile çalışır.
- **Onay kullanıcının kendi mesajından:** navigator hook'u plugin modundaki kullanıcı mesajlarını oturuma yazar. `gate_approve`,
  `generation_approve`, `action_item_set_status`, `playbook_activate` ve `feedback_export` `session_id` ister ve onayı modelin yazdığı
  metinden değil, kullanıcının onaylanan şey gösterildikten sonra yazdığı son mesajından alır. Mesaj yalnızca onaydan oluşmalı (izin
  listesi; "hayır", şart ya da değişiklik isteği geçmez), 30 dakikadan eski olmamalı ve bir kez kullanılır.
- **Ücretli onay fiyata bağlı:** onay okunan tahmine koşullu yazılır (başka oturum fiyatı değiştirirse onay yazılmaz). Rezervasyon
  tahmini onaylanan üst sınırla yeniden karşılaştırır; onay 30 dakika geçerlidir; aynı çağrı için iki açık fiyat kaydı varsa durur.
- **Dosya izni içeriğe bağlı:** izin dosyanın yolunu ve içerik özetini saklar; yükleme başlatılırken ve tamamlanırken içerik yeniden
  hesaplanır, ad ve boyut birlikte eşleşmeli. Tamamlama adımı yalnızca izinle başlatılmış bir yüklemeyle ve izin hâlâ geçerliyse geçer.
- `tests/test_v2107_yayin_engelleri.py`.

**2.10.6** — eval araçları (bağımsız kod denetiminin dördüncü dalgası)
- Migration yok, müşteri paketi değişmedi. Kullanılmayan iki bağımlılık (`pandas`, `duckdb`) kaldırıldı.
- **Deney kaydı ham sonuca bağlı:** `kor_kiyas.py kayit` ham sonuç dosyasının özetini yazar. Kayıt başka bir dosyaya taşınırsa ya da
  dosya kayıttan sonra değişirse karşılaştırma durur. Ham dosyadaki Claude sürümü de kayıtla karşılaştırılır.
- **Ham puanlar raporda:** karşılaştırma tablosu her vakanın tek tek koşu puanlarını da gösterir (ör. `1.00 (1.00/1.00/1.00)`).
- **Cevap okuyucu:** hakem metni model cevabı sanılmaz; iç içe kayıtta birden çok aday varsa tahmin edilmez, elle dışa aktarma istenir.
- **Ezber denetimi:** izinli bir alıntı aynı satırdaki izinsiz kopyayı artık gizlemez. Bu düzeltme `hooks/error_notify.py`'deki iki
  cümlelik alıntının cümle sınırını aşan parçasını ortaya çıkardı; `senaryo-matrisi.json`'da iki cümle tek alıntı olarak yazıldı.
- `tests/test_v2106_eval_araclari.py`.

**2.10.5** — video ve görsel denetimi (bağımsız kod denetiminin üçüncü dalgası)
- Migration yok, yeni bağımlılık yok, müşteri paketi değişmedi.
- **Siyah kare ve donma denetimi:** dosya okunamazsa sonuç "temiz" değil "ölçülemedi" olur. Videonun sonuna kadar süren donma da
  sayılır (önceden atlanıyordu). İlk gerçek render'larda sonda sabit kalan kapanış karesinin donma sayılıp sayılmadığına bakılmalı.
- **Render ara dosyaları:** render'a giden kopyanın adı içeriğinin özetini taşır; aynı boyutta değişmiş dosya ya da farklı klasörlerdeki
  aynı adlı iki dosya artık karışmaz.
- **Sahne önbelleği:** bileşen ayarlarında kullanılan dosyalar (ör. logo) değişince sahne yeniden çizilir.
- **Fotoğraflar:** aynı adlı iki fotoğraf (IMG_1.png ve IMG_1.jpg gibi) ayrı çıktılara yazılır.
- **Sarsıntı ölçüsü:** sağa-sola titreme artık ölçülür (önceden yönü sayılmadığı için 0 çıkıyordu). Bu ölçü önceki sürümden yüksek ya da
  eşit çıkar; eşiği aşan klip sayısı biraz artabilir. Ölçüm hiç yoksa sonuç "ölçülemedi" diye işaretlenir.
- `tests/test_v2105_medya_denetimi.py`.

**2.10.4** — karar verisi (bağımsız kod denetiminin ikinci dalgası)
- Migration yok, yeni bağımlılık yok, müşteri paketi değişmedi.
- **Farklı ölçüm ayarları karıştırılmaz:** deneme süresinde Meta'daki ölçüm ayarı (ör. atıf penceresi) değiştiyse koçluk raporu fikirleri
  karşılaştırmaz, "büyüt" ya da "kapat" demez ve tahmin kaydı açmaz.
- **Kaydedilen ayar uygulanan ayardır:** hesapta kullanılmayan bir aralık, tohum ya da örnek sayısı anlık görüntüye yazılamaz.
- **Para birimleri toplanmaz:** ürünün para biriminden farklı satışlar raporda ayrıca gösterilir; gelire ve maliyet hesabına eklenmez.
- **Sipariş düzeltmesi:** yalnızca adedi ya da para birimi düzeltilen sipariş de yeniden içe aktarılınca güncellenir.
- **Sonlu sayılar:** ekonomi hesabı "NaN" gibi değerleri bilinmiyor sayar; bütçe planı eksi ya da sonsuz bütçeyi kabul etmez.
- `tests/test_v2104_karar_verisi.py`.

**2.10.3** — sahiplik, onay ve silme (bağımsız kod denetiminin ilk dalgası)
- Migration 010 (sahne önbelleği tablosu yeniden kurulur, kayıtlar korunur). Yeni bağımlılık yok, müşteri paketi değişmedi.
- **Onaylanan adım değişirse yeniden onay:** onaylanmış bir öneride bütçe, hedef ya da eylem değişirse öneri yeniden onay bekler.
  Önceden yeni tutar eski onayla "onaylandı" kalıyordu. Yalnızca yeni kanıt eklemek onayı bozmaz.
- **"Uygulandı" için her alan okunmalı:** önerinin hedefindeki alanlardan biri Meta'dan okunmadıysa öneri "uygulandı" sayılmaz;
  hangi alanın okunmadığı yazılır.
- **Kapı onayı belgeye bağlı:** aşama tamamlandıktan sonra belge değiştiyse eski hâli için verilen onay kullanılmaz.
- **Profil yalıtımı:** bir profil başka profilin devam notunu kapatamaz; sahne önbelleği profil başına ayrıdır.
- **Dondurulmuş önseller:** tur durumu geri alınarak ölçüm sırasında önsel değiştirilemez.
- **Unutma:** `%` ya da `_` içeren kısa bir hafıza öğesi unutulurken ilgisiz günlük kayıtları artık silinmez.
- **Koruma hook'ları:** Meta izin listesi ve maliyet koruması hiç çalışamazsa (yorumlayıcı yok, süre doldu) çağrı durur
  (`onFailure: block`, Claude Code 2.1.295+).
- **Yükleme izni dosyaya bağlı:** kişisel veri içeren gönderimde izin `files` ile verilen dosyalar içindir; başka bir dosya ya da geri
  çekilmiş kişi izniyle gönderim durur.
- **Yedekten dönüş:** yedek önce geçici dosyaya kopyalanıp denetlenir; kopyalama yarıda kalırsa mevcut veritabanı yerinde kalır.
- `tests/test_v2103_sahiplik_onay.py`.

**2.10.2** — ölçülmeyen değer sonuç sayılmaz (bağımsız sürüm denetiminin bulduğu açıklar)
- Migration yok, yeni bağımlılık yok, müşteri paketi değişmedi.
- **Huni oranları:** "tıklayıp sayfayı açanlar" gibi oranlar artık pay ve paydanın ikisinin de ölçüldüğü satırlardan hesaplanır. Önceden
  olay bazı reklamlarda gelmediğinde oran yarıya düşebiliyordu (doğrusu %80 iken %40). Rapor olayın tıklamaların ne kadarında
  ölçüldüğünü yazar; yarısından azında ölçüldüyse oran yerine "veri yetersiz" der. Aynı düzeltme geçmişten önsel hesabında da var.
- **Taslak kapısı:** aşama tamamlanırken belge güncel kayda karşı yeniden denetlenir. Denetimden sonra bütçe gibi bir kayıt değiştiyse
  ve belge artık uyuşmuyorsa aşama tamamlanmaz. Başka adla denetlenmiş bir belge aşama belgesi yerine geçmez.
- **Okunuş sözlüğü:** "WİFİ" gibi Türkçe büyük İ ya da "WIFI" gibi İngilizce büyük harfle yazılmış sözcükler seslendirmeyi artık
  durdurmuyor; sözlükteki okunuş uygulanıyor.
- **Efekt öz denetimi:** efekt izi okunamazsa efektin kareye oturması ve seviyesi "ölçülemedi" sayılır; sonuç "geçti" olmaz.
- **Playbook adayı:** sunucu doğrulama turunun yapısını ve Meta iyileştirmelerini kendi kaydından okur. Tur kontrollü değilse,
  iyileştirmeler açıksa ya da hiç kontrol edilmediyse kural aday olmaz.
- **Admin araçları:** hata defteri sürümleri aşama, gün ya da defter başına eşitleyerek kıyaslar. Hata kodu olan bir imzayı yalnızca o
  kodu `kodlar` listesinde taşıyan vaka kapsar; aynı aşama ve hücredeki vaka "ilgili olabilir" diye ayrı yazılır. Etki özeti kararı
  yalnız birim testine dayanan bileşenleri ayrıca listeler.
- `tests/test_v2102_kanit_kapilari.py`.

**2.10.1** — sürüm karşılaştırması eksik ya da hatalı sonucu artık başarılı saymıyor (admin tarafı)
- Müşterinin gördüğü hiçbir şey değişmedi. Migration yok, yeni bağımlılık yok, müşteri paketi değişmedi.
- **Eksik sonuçta durur:** `evals/kor_kiyas.py puan` ve `hazirla`, yarım kalmış değerlendirmeyi, desteklenmeyen şema sürümünü, hata
  veren ya da durdurulan koşuyu, atlanmış hakemi, puanı okunamayan ya da 0–1 dışında kalan koşuyu, eksik ya da fazla vakayı, tutmayan
  koşu sayısını ve aynı vakanın iki kez geçmesini reddeder. Önceden bunlar sessizce ayıklanıp sonuç başarılı sayılabiliyordu.
- **Aynı deney:** yeni `kayit` komutu sonucun yanına sürüm, commit, Claude sürümü, koşu sayısı ve vaka dosyalarının parmak izini
  yazar; `puan` iki kayıt tutmazsa karşılaştırmaz. Eski yayının 13 vakalık sonucu 16 vakalık yeni sonuçla artık karşılaştırılamaz.
- **Eşik:** her vakanın yeni ortalaması 0,8'in altındaysa "fark yok" çıksa bile sürüm durur. "Fark yok" eşitlik kanıtı sayılmaz.
- **Harcama:** yalnızca aynı kapsamda karşılaştırılır, yoksa "ölçülemedi" yazılır; %20 sınırındaki yuvarlama hatası giderildi.
- **Kör karşılaştırma:** cevaplar puanla aynı yerden, yalnızca eklentili koldan okunur; her karşılaştırma yeni bir klasöre yazılır.
- **Ezber denetimi:** `"alinti"` artık vakanın bütün eşleşmelerini değil, matriste tek tek yazılan plugin cümlelerini serbest bırakır.
- Henüz doğrulanmayan: koşu başına alanların gerçek JSON'daki kesin yolu (küçük ücretli bir koşu ister). Bu yapılana kadar "sürüm
  eval ile doğrulandı" denmez.

**2.10.0** — ezber önlemleri: düzeltmelerin yalnızca test vakalarına değil, bütün müşterilere iyi gelmesi (admin tarafı)
- Müşterinin gördüğü hiçbir şey değişmedi: akış, mesajlar, belgeler ve harcama aynı. Migration yok, yeni bağımlılık yok, müşteri paketi
  değişmedi.
- **Ezber denetimi:** CI, plugin metnine bu değişiklikte eklenen satırlarda bir vakadan birebir alınmış 6 kelimelik parça ya da vaka
  adı varsa durur (`evals/ezber_denetimi.py`). Plugin cümlesini bilerek alıntılayan iki vaka matriste `"alinti": true` ile işaretli.
- **Kapalı vakalar:** `evals/kapali/` altında, düzeltme yazarken açılmayan üç yeni vaka. İlk kez U8 kullanıcı (toplam sınırı yetmeyen),
  K04 (yayındaki tur) ve K12 (kanıt eşiği) model cevabı düzeyinde sınanıyor. Yayın testi 13 vakadan 16 vakaya çıktı (yaklaşık %23
  daha uzun ve pahalı).
- **Oynama payı ve harcama:** `kor_kiyas.py puan` iki yayın testinin JSON çıktısını karşılaştırır: puan farkı eski sürümün kendi
  koşuları arasındaki farktan büyük değilse "fark yok" sayılır; gerileyen vaka sürümü durdurur, kapalı vakadaki gerileme "ezbere
  kayma şüphesi" diye işaretlenir. Harcama %20 ya da daha çok arttı ve hiçbir vaka iyileşmediyse uyarı verir.
- **Etki defteri:** "Gerekçe" ve "Harcama farkı" sütunları; `evals/etki_ozeti.py` birkaç sürümdür işe yaramamış bileşenleri
  "silmeye aday" diye listeler (hiçbir şeyi silmez).
- Depo kökünde `CLAUDE.md`: bu depoda çalışan Claude oturumlarına kapalı vaka ve ezber kurallarını hatırlatır.
- Yöntem fikirleri RRSI'den (google-research/rrsi, Apache 2.0, arXiv 2609.24972) ve HarnessPro'dan (pzs19/HarnessPro, MIT,
  arXiv 2610.26770); kod ya da metin kopyalanmadı.

**2.9.0** — sade ve net dil: kullanıcının gördüğü her yerde tam cümle, günlük kelimeler, iç ad yok (KURALLAR K16)
- **Tek kural, her oturumda:** K16 "kullanıcıya sade Türkçe ve tam cümleyle yazılır: önce sonuç, sonunda tek soru; aşama kodu, araç
  ya da alan adı gösterilmez; terim ilk geçtiğinde açıklanır". Kısa liste her oturumda bağlama girdiği için modelin bütün konuşması
  bu kurala bağlıdır. Ayrıntı, yaklaşık 60 terimlik sözlük (CPA, hook, kreatif, playbook, TOFU…) ve kötü/iyi örnekler yeni
  `ref-sade-dil` skill'indedir.
- **Onay ve geçiş mesajları:** 25 adımın kalıp mesajı yeniden yazıldı: "·" dizileri ve ok zincirleri yerine tam cümleler; "QC",
  "VO", "LUFS", "proven/gap", "s2 original_clean" gibi ifadeler yerine "son kontrol", "seslendirme", "daha önce işe yaramış fikirler",
  "çekimdeki sesi temizleyip kullanıyoruz". Ses yüksekliği gibi ölçüm değerleri kullanıcı mesajında sayıyla verilmez.
- **Koddan gelen metinler:** aşama adları ("Brief" → "Reklamın özeti", "Ingest" → "Çekimleri alma", "Varyasyon ve export" →
  "Farklı sürümler ve dosyalar"), ana menü (madde numaraları aynı; "Performans ve koçluk" → "Reklam sonuçları ve öneriler", üst satır
  tam cümle), hata sorusu ve hata defteri özeti ("sen" diliyle; aşama kodu yerine adı), ses kurulumu önerileri, komut açıklamaları.
- **Belgeler:** özet, strateji, rakip, çekim rehberi, yayın paketi ve hesap sağlığı şablonları sade dille; yazım notları belgeye
  kopyalanmayan HTML yorumuna taşındı. Taslak denetiminin aradığı başlık ve satır adları değişmedi. Koçluk raporu ve analiz
  notları sadeleşti ("hook oranı" → "açılışı izleme oranı", "portföy rolü proven" → "daha önce işe yaramış fikirler").
- **Kurulum ve güncelleme (Windows):** "bağımlılık", "veritabanı geçişi", "sağlayıcınıza gönderin", "Test çalıştırılmadı" gibi
  ifadeler kalktı; hata olunca "bu mesajı ve kayıt dosyasını geliştiriciye gönderin" denir. `KULLANIM.txt` adım adım yeniden yazıldı.
  Müşteri paketi değişti: ZIP yeniden gönderilmeli.
- **Denetim:** `scripts/lib/sade_dil.py` tarayıcısı ve `tests/test_v290_plain_language.py` kodun ürettiği metinleri ve kapı
  mesajlarını tarar; değerlendirme rubriğinin R3'ü sıkılaştı, iki yeni vaka eklendi (yeni başlayana strateji, sade son kontrol).

**2.8.0** — hata defteri ve geliştirme döngüsü (sahadaki hata → eval vakası → düzeltme → kör karşılaştırma → etki defteri)
- **Müşteriye tek ve sade soru:** bir araç hata verdiğinde müşteri artık "bu dosyayı sağlayıcınıza gönderin" görmez; "Burada bir hata
  aldık. İsterseniz bunu hata defterine yazıp geliştiriciye gönderelim" görür. Soru bir oturumda bir kez sorulur, sonraki hatalar
  yalnızca kayda eklenir. "Evet" derse defter `logs/hata-defteri/` altına yazılır ve müşteriye dosyanın yeri ile "e-postayla ya da
  WhatsApp'tan göndermeniz yeterli" söylenir. "Paket", "önizleme", "dışa aktarma" terimleri müşteriye kullanılmaz.
- **Defter imza taşır:** hangi adımda ne olduğu (değişiklik isteği, geri dönüş, bekleyen adım, son turda da kalan taslak, kalan
  sorunla onay, kreatif reddi, araç hatası), kodu ve senaryo hücresi (ürün × kullanıcı, ör. P8.U5). Ad, marka, ürün, tutar ya da
  serbest metin yine girmez; anonimlik denetimi aynen geçer (K15).
- **Admin tarafı (`evals/`, müşteride çalışmaz):** `defter_oku.py` gelen defterleri toplu okur: sürüm başına saha göstergeleri,
  tekrarlayan imzalar ve onları kapsayan vaka var mı, önceki sürüme göre kötüleşen imzalar; kapsanmayan imza için vaka iskeleti.
  `kor_kiyas.py` eski ve yeni sürümün cevaplarını kimliği gizleyerek hakeme verir; "eski daha iyi" çıkan vaka regresyondur.
  `etki-defteri.md` her sürümde neyin değiştiğini ve işe yarayıp yaramadığını tutar. Yeni vaka: `hata-sonrasi-defter-sorusu`.
- **CI:** skill, ajan ve komut metinlerinde adı geçen her betiğin varlığı ve her zaman bağlamda duran kurallar özetinin boyutu (≤ 3000).
- Yöntem fikirleri Harness²'den (google-research/harness2, Apache 2.0, arXiv 2610.14224); kod ya da metin kopyalanmadı.
**2.7.0** — efektin kareye oturması, türe göre seviye, görüntüden aday anlar, efekt öz puanlaması
- **Oturma noktası (`scripts/audio/sfx_place.py`):** miks artık efektin ilk örneğini değil, türüne göre doğru noktasını kareye koyar:
  darbe, tık, pop, bildirim gövdesiyle (`arrive`); riser, whoosh, swell, logo sting doruğuyla (`peak`); müzik vuruşu ve ortam sesi
  başıyla (`start`). Tür cue'nun `role` alanından, yoksa dosya adından; o da yoksa sesin biçiminden çıkarılır. Önceden 0,9 sn'de
  doruğa çıkan bir riser kareden 0,9 sn sonra patlıyordu. Eski davranış `anchor: "start"`.
- **Türe göre seviye:** efektin tepesi türünün hedefine getirilir (darbe -4, whoosh -9, riser -12, tık -14, ortam -24 dBFS; en fazla
  +18 dB yükseltme), `gain_db` ince ayardır. Eski davranış `level: "file"`. `mix_report.sfx_placed` her efektin kararını yazar.
- **Aday anlar (`scripts/analyze/sfx_moments.py`):** önizlemeden ya da ham çekimden kesme, ani hareket, hareketin başlaması ve durması
  (ürün masaya kondu, kapak oturdu); eşikler elde çekimin gürültüsüne uyarlanır. `--plan` ile sahnelere çevrilir, mevcut efektle
  örtüşenler `covered`. Kareler bakılmak üzere yazılır; karar ajan ve kullanıcınındır.
- **Efekt öz puanlaması (`scripts/qc/sfx_review.py`):** senkron, seviye, konuşma üstü, yoğunluk, kapsama, kesilme eksenleri (1–10, geçme 8),
  en kötü üç sorun ve kullanıcının kulakla dinleyeceği en fazla 5 an. S11 kapı mesajına girer.
- Plan şeması cue'da `anchor`, `role`, `level`, `gain_db` alanlarını tanır. Yöntem fikirleri Clipwing real-sfx'ten; depoda lisans dosyası
  olmadığı için kod kopyalanmadı, hepsi sıfırdan yazıldı.

**2.6.0** — Earshot ses bankası
- Yeni dağıtılabilir efekt kaynağı `vendor-skills/sfx-earshot/`: Earshot'un (Leonxlnx/earshot, MIT, commit 591fa3e) tariflerinden kodla
  üretilmiş 252 ses (6,2 MB OGG): whoosh, swish, riser, downlifter, reverse swell, impact, sub drop, cut hit, logo sting, shimmer,
  bildirim, tık, hover, toggle, pop, glitch, klavye, damla, deklanşör, tokmak, kalimba. 15'i CC0 kayıtlardan çıkarılmış tariflerden.
  Dosya başına kaynak kaydı (kimlik, tohum, denetim sonucu, SHA-256); kayıtsız ya da değişmiş dosya listelenmez.
- Earshot'un kendi denetiminde uyarı alan 16 ses (yükselen perde, metalik kuyruk, kesik kuyruk) varsayılan aramada yok;
  `sfx_library.py --include-flagged` ile görünür, yalnızca dinlenerek seçilir.
- Arama sırası: profil → Kenney CC0 → Earshot → Mixkit. Eşit puanda dosyanın kendi ailesi sorguyla eşleşen önce gelir; yeni Türkçe
  sözcükler: "logo", "marka", "iniş", "düşüş", "gerilim", "bozulma", "kayma", "fermuar", "tokmak", "ters", "kesme", "vurgu", "tuş".
- Banka `scripts/setup/sfx_earshot_build.py` ile pinli commit'ten, Earshot'un kendi ortamında yeniden üretilir; çekirdek ortama torch
  ve Earshot kodu girmez. Analiz kısmı (CLAP/AST modelleri, `critique`) alınmadı.

**2.5.0** — değişmez kurallar, taslak öz-denetimi, senaryo matrisi, anonim geri bildirim
- **Değişmez kurallar (`KURALLAR.md`):** her aşamada geçerli 15 kural tek dosyada; her kuralın kodla zorlandığı yer ve testi yazılı
  (`tests/test_v250_rules.py` dosya, sembol ve testin gerçekten var olduğunu denetler). Kısa liste plugin modu açılırken ve oturum
  özetlendikten sonra modele hook ile verilir; skill ile çelişirse bu dosya geçerlidir.
- **Taslak öz-denetimi (`draft_check`, `draft_status`):** metin aşamasının belgesi (brief, rakip analizi, strateji, görüşme özeti, çekim
  rehberi, yayın paketi, tanışma ve öğrenme notları) kullanıcıya gösterilmeden önce şablona ve **kayıtlara** karşı denetlenir: sonuç
  türü, günlük bütçe, toplam sınır, başa baş CPA / aday maliyeti, sezon, test reklamı sayısı, risk sınırı, yüklenecek kreatifler,
  Advantage+ kapatma, AI açıklaması, gizlilik bağlantısı, yer tutucu ve bozuk karakter. Kritik sorun varsa model düzeltip yeniden
  denetler; en fazla 2 tur, turu sunucu sayar (değişmemiş dosya yeni tur değildir). `stage_complete` denetlenmemiş ya da denetimden
  sonra değişmiş belgeyi kabul etmez. Tur sınırı dolarsa kalan sorunlar kullanıcıya söylenir; onaylanırsa kapı kaydına yazılır.
- **Yeni kapı koşulları (S02 ve S14):** katkısı ≤ 0 olan ürünle satış/aday kampanyası, kullanıcı zararı bilerek kabul ettiğini
  söyleyip sözü `strategy.loss_acknowledged` ile kaydedilmeden ilerlemez; zarar-risk sınırı ürünün/hesabın para biriminde olmalıdır
  (USD hesapta TRY onayı kapıyı açmaz). Reklam seti günlük bütçesi sonlu ve pozitif olmalı.
- **Bütçe hesabı (`budget.py`):** CPM 0/negatif/sayı değil, risk sınırı ≤ 0, bilinmeyen karar metriği ve tur no < 1 açık hatayla
  reddedilir (önceden CPM 0 "14 günde bile yetmiyor" gibi yanıltıcı sonuç veriyordu); günlük test bütçesi ≤ 0 iken plan uyarı taşır.
- **Senaryo matrisi (`evals/`):** 8 ürün türü × 8 kullanıcı profili (yeni başlayan, sınırsız, deneyimli, ajans, CSV, USD, bütçesi
  yetmeyen, toplam sınırı yetmeyen). 64 birleşim pytest'te S00a'dan yayın kaydına kadar yürür; beklenen kapı sonucu matristen okunur.
  Model cevabı için rubrik (R1–R6) ve 10 `claude plugin eval` vakası; yayın öncesi elle çalıştırılır (`evals/README.md`).
- **CI:** `.github/workflows/ci.yml` her push ve PR'da testleri ve `scripts/setup/ci_check.py`'yi (sürüm dört yerde aynı, manifest ve
  nötrlük güncel) çalıştırır.
- **Anonim geri bildirim (`feedback_preview`, `feedback_export`; ana menü 9):** kullanıcı isterse aşama tamamlanma/geri dönüş/takılma
  sayıları, taslak denetimi sorun kodları ve araç hata türlerinden oluşan paket önizlenir; yalnızca açık onayla
  `<data_dir>/logs/geri-bildirim/` altına yazılır. Pakette marka, ürün, kampanya adı, yol, tutar, kişi bilgisi ya da serbest metin
  yoktur (`assert_anonymous`); plugin paketi hiçbir yere göndermez.
- Migration 009 yalnızca tablo ekler (`draft_checks`); mevcut kayıtlar değişmez. Yeni bağımlılık yok.

**2.4.0** — tıklamadan sonra adım adım huni teşhisi: "yalnız ROAS'a bakma, hunide nerede takıldığını bul"
- **Koçluk (`funnel_diagnosis.steps`):** kampanya düzeyinde bağlantı tıklaması → sayfaya ulaşma (landing_page_view) → ürünü görme
  (omni_view_content) → sepete ekleme → ödemeye geçme → ödemeyi tamamlama. Her adım **bir önceki adıma** bölünür; payda yazılır;
  oranlar birbiriyle çarpılmaz. Önceden tıklama sonrası tek oran (tıklama → satış) okunuyor, yalnızca hiç satış yoksa uyarı çıkıyordu;
  sorunun sayfada mı, sepette mi, ödemede mi olduğu görünmüyordu.
- **Adımlar her ürün ve satış yeri için ortaktır** (Meta'nın standart olayları); platforma özel aşama eklenmez. Platform yalnızca hangi
  olayın geldiğini belirler: gelmeyen olay "okunamadı" (sıfır sayılmaz), sonraki adım en yakın okunan adıma bölünür ve geçmişle
  kıyaslanmaz. Hiçbir olay gelmiyorsa (pazaryeri, DM, piksel yok) "Meta tıklamadan sonrasını görmüyor" yazılır. Sayım bir öncekinden
  büyükse (atıf, adım atlayan ödeme akışı) oran hesaplanmaz.
- **Darboğaz yalnızca geçmişe göre işaretlenir:** paydası ≥ 30 (yerel eşik) ve aralığının üst ucu markanın geçmiş ortalamasının altında
  kalan adım; birden çoksa en çok gerileyen. Olası neden hipotez olarak yazılır (sayfa hızı, ilk ekran, fiyat/ürün sayfası, kargo
  ücreti, ödeme seçenekleri). Geçmiş yoksa işaretlenmez: adımların doğal oranları farklıdır, ham oranlar kıyaslanmaz. Beta(1,1)
  geçmiş sayılmaz.
- **Önseller:** `priors_from_history` beş adım metriğini de üretir (reklam başına payda ≥ 30). Dondurulmuş eski tur önselleri değişmez;
  yeni adım önselleri sonraki `priors_from_history` çağrısından sonra açılan turlarda kullanılır.
- Rapor "Reklam mı, teklif mi, sayfa mı" bölümünde adım tablosu. Migration yok, yeni bağımlılık yok.

**2.3.0** — Andromeda 28 Ekim 2026 değerlendirmesi: Advantage+ kreatif iyileştirmeleri yayın paketinde ve koçlukta
- Meta'nın Andromeda ikinci nesil yazısı (2026-10-28) birincil kaynaktan doğrulandı: reklam seçiminin ilk aşaması yeniden yazıldı,
  reklamverenin açıp kapatacağı ayar yok. Plugin'in kreatif çeşitliliği, tek set yapısı ve koçluk kuralları **değişmedi**; "benzer
  kreatifler gruplanır" ve "%60 benzerlik" yeni yazıda da yok (yerel koruma kuralı olarak kalır). %2,4 / %18,9 gibi Meta toplu
  rakamları eşik ya da vaade çevrilmez (ref-legal-tr-meta §7).
- **Yayın paketi (S14) adım 5a:** her reklamda "İyileştirmeler" ve gelişmiş önizleme → Advantage+ kreatif sekmesi kontrol edilir
  (resmi: bazıları varsayılan açık, metin ve medyayı ayarlayabilir). Kreatif testi/A/B testi turunda metin, görsel, müzik ve varış yeri
  (ürün gezinme dahil) iyileştirmeleri kapatılır: test tek değişkenli, QC'den geçen sürüm yayında aynı kalır (yerel koruma kuralı).
  İlk tur ve ölçeklemede seçim kullanıcının.
- **Ürün gezinme** (product browsing) 28.10.2026'dan beri mevcut reklamlarda varsayılan açık olabilir: kaynak Meta'nın Ads Manager
  bildirimi, Yardım Merkezi makalesi yok (§7'de "teyit edilmedi"). Bildirim katalog şartı koymuyor; her hesapta kontrol edilir.
- **Yayın kaydı:** `launch_confirm(..., enhancements)` açık kalan iyileştirmeleri kaydeder (`cycles.enhancements_json`); verilmezse
  tur "kontrol edilmedi" diye kaydedilir ve uyarı döner. Sonradan değişirse `cycle_set(enhancements_json=…)`. Durum ekranı ölçümdeki
  turlar için uyarır.
- **Koçluk:** açık iyileştirmenin dokunduğu konseptlerin hükmüne "Meta iyileştirmesi açık" eklenir; rapor uyarı satırı yazar; learn
  bu konseptleri kontrollü doğrulama saymaz.
- Migration 008 (yalnızca sütun ekler: `cycles.enhancements_json`); 2.3.0 öncesi turlarda kayıt yoktur, uyarı da çıkmaz. Yeni bağımlılık yok.

**2.2.0** — profil kontrolü: 5 etiket sınırı, "kendi ortancasının kaç katı", profil puanı, İstatistikler girdisi; organik açıklama denetimi
- Etiket bulgusu "10'dan fazla ortalama" yerine "5'ten fazla etiketli paylaşım" (Instagram Aralık 2025'ten beri paylaşım ve Reels başına
  en fazla 5 etiket; Instagram'ın Threads duyurusu ikincil kaynaklardan, yardım merkezinde teyit edilmedi — ref-legal-tr-meta). Eski
  eşik yeni paylaşımlarda hiç tetiklenmiyordu. Etiket sayımı Türkçe harfli etiketleri de sayar.
- **Kendi ortancasına göre kat** (`outliers`): son 30 paylaşımda her paylaşımın beğeni+yorumu hesabın ortancasının kaç katı; en iyi ve
  en zayıf 5 paylaşım, türe göre ortanca kat ve güven düzeyi (6'dan az paylaşımda hesaplanmaz). İzlenme/erişim araçta yok; kat yalnızca
  beğeni+yorumdan hesaplanır.
- **Profil puanı** (`score`): araçtan ölçülenler + kullanıcının verdiği yazılı alanlar (isim alanı, biyografi, bağlantı, öne çıkanlar,
  sabitlenmiş, iletişim düğmesi, hikâye) 100 üzerinden, yerel ağırlıklarla; bilinmeyen madde paydadan düşer ("kazanılan / bilinen").
  Skill puan kaybına göre sırayla kopyalanabilir taslak verir (isim alanı 3 seçenek, biyografi, sabitlenmiş 3'ün görevleri, öne
  çıkan adları); profile hiçbir şey yazılmaz.
- **İstatistikler girdisi** (`--insights`): kullanıcının ekran görüntüsünden okunan izlenme, erişim, takipçi dışı erişim, gönderme,
  kaydetme, takip; izlenme katı, erişim başına gönderme/takip ve teşhis ("görüntü çok, takip az" → profil; "görüntü az" → açılış).
- **Organik açıklama denetimi** (`scripts/organic/caption_check.py`): akışta görünen ilk 125 karakter (organik için resmi sayı yok,
  yerel varsayım), ilk satır, görünen kısımda somut bilgi, en fazla 5 etiket, tek yönlendirme kanalı, görünmez karakter temizliği;
  `organic` taslakları bununla denetlenir.
- Fikir kaynağı: Jakeschincariol/instagram-agent-skill (MIT) değerlendirmesi; kod alınmadı.
- Veritabanı migration'ı yok, yeni bağımlılık yok.

**2.1.0** — yerel seslendirme (EMA): cümle duraklaması, okunuş raporu ve okunuş sözlüğü
- Gerekçe EMA'nın kaynak kodundan (ema-lightning 1.1.2, `chunker.py`): ~10 sn'ye (≈ 180 harf) kadar metin tek parça okunur, cümle
  arasına duraklama yalnızca motorun böldüğü yerde girer; 15 sn'lik VO'da cümleler birbirine bitişiyordu. Artık metin cümlelere
  bölünür, her cümle ayrı okunur (model cümle sonuyla biten parçalarla eğitilmiş), baş/son sessizliği kırpılır ve araya `--pause`
  kadar sessizlik konur (varsayılan 0,25 sn, motorun kendi cümle duraklaması; `0` = eski davranış). Kelime zamanları kaydırılır.
- **Okunuş raporu:** `tts_local.py check` sentezden önce, ses üretmeden normalleştiricinin emin olmadığı ifadeleri ("10x" → "bir sıfır
  iks", "24/7", "4,8/5") ve Türkçe harflerle okunacak yabancı görünen sözcükleri listeler. "3. kat" (sıra sayısı), "1-3 gün" (aralık) ve
  telefon numarası normalleştiriciye ipucuyla verilir ("üçüncü kat", "bir ila üç gün"). Rapor `synth` çıktısında da (`reading`).
- **Okunuş sözlüğü:** genel liste (`templates/voices/okunus-genel.json`: Wi-Fi, Bluetooth, USB-C, Hz, Black Friday, vs., örn. …) +
  marka profilinde `okunus.json` (`tts_local.py lexicon --profile-dir … --add "Yazım=okunuş"`). Yalnızca okunuş değişir: altyazı özgün
  yazımla kalır, Whisper okunuş denetimi iki yazımı da kabul eder. Sayılar metinde rakamla kalır (normalleştirici 850 TL, 2.499,90 TL,
  %12,5, 5.3, 500 ml, 14:30'u doğru okuyor; bulut ortamında 30 cümleyle denendi).
- **Kurulum önerisi:** `capability` çıktısında `install`: EMA ve Whisper eksikse birlikte önerilir (Whisper'sız okunuş denetimi yapılmaz).
- Bulut ortamında EMA ve Whisper modelleri indirilemediği için gerçek ses üretilip dinlenmedi: kod ve testler sentetik sesle ve gerçek
  normalleştiriciyle sınandı; ilk kullanımda duraklama süresi ve sözlük girdileri dinlenerek doğrulanmalıdır.
- Veritabanı migration'ı yok, yeni bağımlılık yok.

**2.0.0** — deneme kullanıcısına hazırlık: uçtan uca denetim ve düzeltmeler
- Son güncellemeler (1.6.0–1.9.0: ölçülü yazı, renk eşitleme, CC0 ses efektleri, beş yeni bileşen, ses araması, huni planlaması)
  birlikte denetlendi: kurulum, doctor, manifest, migration zinciri 001–007, testler, duman testi (9/9 adım, gerçek Remotion
  render'ı dahil), komut/skill/script/araç adı çapraz kontrolü ve belgeler. Ardından algoritma, mimari, güvenlik, dayanıklılık, yasal
  içerik, ilk kullanım ve performans ayrı ayrı denetlendi (aşağıda). Veritabanı migration'ı yok; yeni bağımlılık yok; tek yeni araç
  `scripts/setup/db_restore.py`.
- **Eski kampanya projeleri:** `render.py upgrade --project <k>/src [--dry-run]` önceki bir sürümle kurulmuş kampanya projesini güncel
  şablona getirir. Yalnızca yayımlanmış bir şablon sürümüyle bayt bayt aynı (elle değiştirilmemiş) dosyalar güncellenir; değiştirilmiş
  dosyalar `kept_customized` listesinde kalır (`templates/remotion/template_history.json`, üretici `scripts/setup/template_history.py`).
  Plan projenin çizemediği bir özelliği (ör. 1.8.0 bileşenleri, KenBurns odak) kullanıyorsa render başlamadan açık bir mesajla durur;
  önceden finalde gri "bilinmeyen bileşen" paneli çiziliyordu. S10 kullanıcıya sade dille sorar, onayla günceller ve taslakları yeniden çizer.
- **Sahne önbelleği:** segment anahtarı artık plugin şablonunu değil kampanya projesinin kendi kod dosyalarını içerir. Önceden projeye
  bileşen eklenince ya da proje tazelenince eski segmentler yeniden kullanılabiliyordu; plugin güncellemesi de değişmemiş projenin bütün
  segmentlerini boşuna yeniden render ettiriyordu.
- **Kurulum:** müşteri paketindeki `kur.cmd`, doğrulaması tamamlanmamış (yarıda kalmış) kurulumu artık kaldığı yerden sürdürür. Önceden
  "zaten kurulu, guncelle.cmd kullanın" diyordu; `guncelle.cmd` ise veritabanı olmadığı için "ilk kurulum için kur.cmd kullanın" diyerek
  kullanıcıyı döngüde bırakıyordu. Kurulumun veri klasörü denetimi isteğe bağlı ses motoru klasörünü (`.tts`) de tanır.
- **Ingest:** sarsıntı ölçümü `fileformat` seçeneğini yalnızca FFmpeg'in libvidstab'ı destekliyorsa verir (libvidstab 1.1.1+). Eski
  sürümde FFmpeg seçeneği tanımayıp çıkıyor, klibin ingest'i bütünüyle başarısız oluyordu.
- **Testler:** önceki sürümlerde "ortamdan" sayılan başarısızlıklar giderildi: ingest testleri yukarıdaki gerçek uyumluluk hatasıydı;
  doctor testi depodaki Windows `.mcp.json`'ını makinenin işletim sistemine göre denetliyordu (artık dosyanın üretildiği sisteme göre).
  Linux'ta tam paket 427 geçti, 0 başarısız, 5 atlandı (Windows'a özgü); 2.0.0 düzeltmelerinin her biri için test var
  (`tests/test_v200_*.py`).
- **Koçluk ve istatistik:** önseller kampanyanın Meta amacından dondurulur (önceden markanın bütün amaçlarının önselleri karışıyor,
  metrik başına rastgele bir amacınki kullanılıyordu; amaç okunamazsa ve birden çok amaç varsa Beta(1,1)). Ölçülmemiş metrik sıfır
  sayılmaz: ThruPlay sütunu olmayan dışa aktarımda tutma oranı "%0 · kanıt" değil, yoktur (koç ve `metrics_query`). Kalibrasyon kutuları
  tamsayı yüzdeyle (etiket "%70–79" çıkıyordu) ve "kaybeder" diyen tahminin isabeti doğru yönde sayılır. Yorgunluk penceresi baz
  günleriyle örtüşmez; tutma eğrisi beklentisi aynı format/süredeki kreatiflerden. Eşlenmemiş reklamlar konsept kıyasına, tahmin
  kaydına ve "kapat" kararına girmez. Aday kampanyasında büyütme aday ekonomisine bakar. Risk sınırı kreatif başı harcamanın altındaysa
  S02 gerekçesi bunu söyler.
- **Metrik alımı:** daha az alanla yapılan yeniden çekim önceki ölçümü silmez. CSV tarih sırası (gün/ay) dosyadan belirlenir; belirsizse
  (03/04/2026) hiçbir satır yazılmadan `csv_date_order` istenir (önceden İngilizce dışa aktarım sessizce yanlış güne yazılıyordu).
- **Ses ve görüntü:** ara miks kırpılmadan kayan noktada yazılır (yüksek müzik + VO toplamı kalıcı bozuluyordu); müzik konuşma altında
  gerçekten 4,5 dB kısılır (konuşma maskesi örnek yerine 20 ms pencereyle); negatif müzik konumu hata vermez. Renk eşitleme, gri/beyaz
  alanı olmayan klipte beyaz dengesine dokunmaz, yalnız pozlamayı eşitler (kırmızı ürün yakın çekimi "sıcak ışık" sanılıp ürün rengi
  kayıyordu). Emojili uzun yazının render ölçümü artık eşleşir; köşe kutusu çakışması ölçülmüş yazı bloğuyla denetlenir.
- **İki oturum ve yarıda kalan işler:** kapı onayı, aşama tamamlama, çekim tamam ve yayın kaydı işlem içinde yeniden denetlenir (iki
  pencerede aynı anda onay S17'de iki tur açabiliyordu). Oturum dosyası kilitle yazılır: paralel Reklam Kütüphanesi sorguları sorgu
  bütçesini, hook yazımı oturum bağlamasını ve yükleme iznini silmez. `ingest --only` önceki klipleri manifestten silmez. Yarıda kalan
  sahne sesi ve final birleştirme bitmiş dosya adıyla kalmaz.
- **Yedek ve geri dönüş:** yedek geçici ada yazılıp bütünlüğü denetlenerek yerine konur; yeni kurulumda boş veritabanının migration
  yedekleri alınmaz. `db_restore.py check|restore` veritabanını ve yedekleri denetler, seçilen yedeği önceki veritabanını
  `db/onceki-<zaman>/` altında saklayarak geri koyar (Claude Code kapalıyken).
- **Güvenlik:** aşama çıktısı yalnızca kendi profilinin klasöründen kabul edilir; `metrics_export_csv` profil klasörü dışına yazmaz;
  kurgu planı dosya adına plandaki serbest metin yol olarak giremez. İddia eşleştirmesi Türkçe büyük/küçük harfi doğru tanır.
- **Yasal:** Meta AI etiketi resmi metinden okundu (otomatik "AI info" etiketi; Türkiye'de reklamveren beyanı seçeneği yok; Türkiye'deki
  görünür açıklama yükümlülüğü Ticari Reklam Yönetmeliği'nden). İlk açılışta profil yokken kurulum eksiği marka tanışmasından önce gelir.
- **Meta kıyas:** `ads_insights_performance_vs_peers` (salt okuma) izin listesine eklendi: takip, reklam setini benzer reklamverenlere
  göre metrik başına yüzdelikle gösterir (`kind: "peers"`). Yüzdelik bağlamdır; önsel, hüküm ya da CPM tahmini değildir.
- **Belgeler:** kurulum/güncelleme yönergesi müşteri paketine göre düzeltildi (`kur.cmd` ilk kurulum, `guncelle.cmd` güncelleme, yarıda
  kalan kurulum, eski kampanyalar); yerel marketplace adı (`reklam-atolyesi`), skill sayısı (35) ve `.gitignore` (`*.egg-info/`).

**1.9.0** — huni aşamasına göre içerik planlama (TOFU/MOFU/BOFU)
- Aşama bir kitle değil, mesajın seslendiği karar anıdır. Plugin yine tek geniş set kurar, yeniden hedefleme kitlesi kurmaz; reklamı kimin
  gördüğünü Meta seçer. Taksonomiye sabit `stage` ekseni (tofu, mofu, bofu) eklendi.
- Mesaj kartı (S03, `concept_upsert(message=...)`): aşama ve dayanağı (veri, kullanıcı, varsayım), değişmesi istenen düşünce, odak
  (ihtiyaç, istek, satın alma engeli), kanıt ve beklenen eylem. Test konseptinin kartı yoksa S03 kapısı açılmaz.
- Satın alma engelleri ürün kartında (`products.objections_json`, S00c). BOFU konsepti gerçek kanıt ister (onaylı ve geri çekilmemiş yorum,
  kanıtlanabilir iddia ya da okunma tarihli sayfa bilgisi); engele odaklanan konsept üründe kayıtlı bir engele bağlanır. Uydurma yorum,
  istatistik, stok azlığı ya da kampanya süresi yok.
- Huni turu (S02, `budget_plan_json.round_mode = "funnel"`): aynı alıcı için 2–3 konsept, her biri farklı aşamada. Yalnızca 2. turdan
  itibaren açılır (ilk tur keşif turudur). Varsayılan keşif turu değişmedi.
- Koç: konsept başına aşama ölçüleri (TOFU izlenme/tutma, MOFU bağlantı tıklaması/sayfa görüntüleme, BOFU sepet/ödeme/satın alma) ve
  Meta kitle segmenti dökümü (yeni, etkileşime geçmiş, mevcut müşteri) okunabiliyorsa rapora. Huni turunda TOFU/MOFU kreatifi yalnızca
  satın alma az diye kapatılmaz; kendi aşama ölçüsü de zayıfsa kapatılır.
- Yeni günlük metrikler: `landing_page_views`, `view_content`, `initiate_checkout` (migration 007).
- QC: `checks.py funnel-diff` huni turundaki planlar yalnızca son sahne/CTA'da ayrışıyorsa uyarır.
- Soru yasağı Meta'nın kişisel özellik listesine (§8a) daraltıldı: "Hediye seçmek zor mu geliyor?" serbest, "Kilo mu aldın?" gibi kişisel
  özelliği izleyicide varsayan soru yasak. `checks.py meta-text` taraması zaten bu ayrımı yapıyordu.

**1.8.1** — ses efekti aramasında kalan boşluklar
- `sfx_library.py`: "alkış", "kalp", "ışıltı", "sayaç", "daktilo", "kalem", "damla" gibi arşivdeki organik sesler için Türkçe etiketler
  (önceden "alkış" ve "kalp" sonuç vermiyordu, "ışıltı" önce cam kırılma seslerini getiriyordu). Ekli sorgu kökle açılır ("geçişi" →
  geçiş). Eşit puanda ve aynı kaynakta eşleşen karşılık sayısı sıralar ("geçiş" → önce transition/); CC0 önceliği değişmedi. Profil
  dosyaları kütüphaneye göre göreli puanlanır (mutlak yoldaki klasör adları artık eşleşmiyor).
- Kaynağı doğrulanamayan 5 Mixkit arşiv dosyası silindi (`sparkle`, `riser-cine`, `keyboard`, `whoosh-big`, `pop`; zaten
  listelenmiyordu). "riser → impact → sparkle" cümlesi sentez riser ve kayıtlı dosyalarla kurulur; karşılıklar ai-product-video `OVERRIDES.md`.
- S04 `sfx_plan` organik sesleri önce kütüphaneye yönlendirir (doğrudan ElevenLabs değil); `ref-vendor-map` ATTRIBUTION yolu düzeltildi.

**1.8.0** — beş yeni bileşen ve KenBurns odak (37 → 42)
- `BeforeAfter` (önce/sonra; wipe, split, cut): iki kaynak da gerçek çekim olmalı; plan doğrulaması AI kaynağını, konseptte
  `before_after` seçilmemesini, sağlık hizmeti sektörünü ve cilt beyazlatma kategorisini reddeder; kozmetik/kilo için 18+ uyarısı verir.
  Renk eşitleme bu kaynaklara uygulanmaz (fark kanıtın kendisidir).
- `NumberRoll` (rakam sayacı, isteğe bağlı hane dönmesi): değer ya fiyattır (para birimi zorunlu) ya da kanıtlanabilir iddia
  listesindeki bir sayıdır (`claimIndex`/`claimRef`); belgesiz iddia reddedilir. `TextMark` (el çizimi vurgu, `@remotion/rough-notation`;
  Türkçe katlamalı eşleşme, 15 sn'de en fazla 2). `PictureInPicture` (köşe video; yazıyla çakışırsa güvenli alan uyarısı).
  `PhoneScreen` (telefon çerçevesinde ekran kaydı; kişisel veri durumu `none`/`blurred` beyan edilmeden hazır plan geçmez).
- Kamera: `kenburns_in/out` için `focus {x,y}` (yakınlaşma o noktaya kayar) ve `settle_s` (sonda duruş). KenBurns 1.1.0.
- Bileşen kaynak alanları (`before`, `after`, `inset`, `screen`) sahne ara dosyası olarak kesilir; konuşan kişi tespiti bunları da görür.

**1.7.0** — klipler arası renk eşitleme, CC0 ses efekti çekirdeği
- Farklı ışıkta çekilmiş klipler sahne ara dosyasında (LUT'tan önce) referans klibe eşitlenir: pozlama ve beyaz dengesi doğrusal ışıkta
  5 kareden ölçülür (`scripts/analyze/color_match.py`), düzeltme `colorchannelmixer` kazancıdır. Sınır ±0,5 stop ve kanal başına ±%12;
  aşan klip düzeltilmez, `color_match.json`'da yeniden çekim adayıdır. Referans `grade.match_ref` ya da pozlaması en iyi klip.
  `grade.match: false` kapatır (giyim, boya, kozmetik gibi renk hassas kategoriler). S08 kapısında önce|sonra kareleri (`compare`).
  Kurulum ffmpeg'de `colorchannelmixer` süzgecini de arar.
- Render segment önbelleği artık ara dosyanın içeriğini görür (önceden hash'ler eşleşmeyen anahtarla yazılıyordu; ara dosya değişince
  segment bayat kalabiliyordu). İlk render'da segmentler bir kez yeniden üretilir.
- CC0 ses efekti çekirdeği `vendor-skills/sfx-cc0/`: soundcn deposundan yalnız Kenney paketleri (arayüz, dijital, darbe/adım, kısa müzik
  vuruşları; 377 dosya), dosya başına kaynak URL ve SHA-256. soundcn'in World of Warcraft koleksiyonu (Blizzard, CC0 değil) alınmadı.
  `sfx_library.py` sözcük bazlı arar, Türkçe sorguyu ("tık", "darbe cam", "onay") İngilizce etiketlere açar; sıra profil → CC0 → Mixkit.

**1.6.0** — kurulum denetimi bütün plugin'ler, ölçülü yazı, sahne kesimi, döküm güveni
- Kurulum denetimi kurulu **bütün** plugin'lere bakar (`claude plugin list --json`, olmazsa `~/.claude/plugins` kayıtları, claude.ai
  senkronu, skills-dir). Video üretimi skill'i ya da ücretli/yayın sağlayıcısı MCP'si olan etkin plugin doctor'da `plugins` maddesidir;
  kurulumda kullanıcı kapatır (`claude plugin disable`, geri alınabilir) ya da kimlik bazında sapma olarak bırakır (`--plugins`).
  Kurulumdan sonra eklenen böyle bir plugin için navigator tek satır uyarır.
- Yazı bileşenleri (TextReveal, KineticWords, SoftType, LowerThird, PriceTag etiketi, CTAPulse, EndCard, BehindSubjectText) satırlarını
  gerçek fontla ölçer (`@remotion/layout-utils` 4.0.540, MIT); sığana dek `minFontSize`'a küçülür, sığmazsa kırmızı **YAZI SIĞMIYOR**.
  Ölçüm `<video>.layout.json`'a yazılır; `checks.py safe --layout` (ve `tech`) blok boyunu ölçümden alır, taşmayı sorun sayar. Tahmin
  yolu da sözcük sözcük kırmaya geçti.
- Referans videoda kesimler PySceneDetect 0.7.2 (BSD-3) AdaptiveDetector ile (hızlı kamera hareketini kesim saymaz); kurulu değilse
  ffmpeg yöntemine düşer ve `cut_method` kaydedilir. `--cut-method both` iki yöntemi karşılaştırır; kararmalar `fades_s`.
- Yerel döküm: Whisper'ın emin olmadığı sözcükler (olasılık < 0,5) kullanıcıya gösterilen metinde `[?sözcük]` ve `low_confidence`
  listesinde; altyazıya girmez.

**1.5.3** — Meta kural kayıtları resmi kaynakla güncellendi
- `ref-legal-tr-meta` §7: Meta yardım merkezinden yeniden okundu (2026-10-29). Öğrenme aşaması için ~50 sonuç/hafta ve kreatif test
  aracında bütçenin en fazla %20'si artık **resmi** (önceden "teyit edilmedi"); sayılan şey seçilen optimizasyon olayıdır.
- Kreatif test aracı 2–7 test reklamı alır (önceden "2–5, bazı hesaplarda 10"): `budget.py` ve sunucudaki `creative_test_tool_max`
  varsayılanı 5 → 7. Hesabın Ads Manager ekranındaki sayı daha düşükse girdiyle verilir. İlk turun reklam tavanı da bu sınırdır.
- §7'ye Advantage+ kampanya bütçesi (CBO) set harcama limitleri ve "yeni set diğerlerini sıfırlamaz" kuralı eklendi (plugin CBO
  kullanmaz; değerlendirme kaydı). "Benzer reklamlar tek varlık gibi gruplanır" hâlâ teyit edilmedi.
- strategy, launch-pack, ref-metrics-math, yayın paketi şablonu ve `exploration_share` açıklaması aynı bilgiye çekildi.

**1.5.2** — yazı konumu ve güvenli alan
- Yazıların yeri tek tablodan (`templates/remotion/src/layout.json`): şablon ve güvenli alan denetimi aynı dosyayı okur. Fiyat etiketi,
  harekete geçirme butonu, alt bant, altyazı ve rol yazılarının (reveal, offer, alt çapa) 9:16 varsayılanı yukarı alındı (ör. fiyat
  ortası %70 → %53, buton %80 → %55, altyazı %70 → %52); 2 satırlık blok açıklamalı reklamın alt %40'ı dahil güvenli alanda kalır. 4:5'te
  buton ve rol yazıları da sınır içine çekildi; 1:1 değişmedi. `props.y` her zaman önceliklidir.
- `checks.py safe` artık yazı bloğunun üst ve alt kenarına bakar (satır sayısı ve bileşen boyu tahmini; gerçek render'la ölçüldü),
  bileşen varsayılanlarını, `props.y` önceliğini ve altyazıyı (`--captions`) kapsar. Yazı şeritleri aynı hesabı kullanır.

**1.5.1** — küçük yazının denetimi
- **Yazı şeritleri:** öz denetim (`self_review.py`) önizlemeden her yazı anını (katman yazısı, fiyat etiketi, alt bant, kapanış kartı,
  altyazı) yazının durduğu yükseklikte 540 piksel genişliğinde, küçültmeden keser ve sayfalara dizer (`text_bands`). Kontak sayfasındaki
  270 piksellik karelerde 32 piksellik yazı okunamıyordu; bozuk harf, yedek font ve taşma artık şeritte görülür.
- **Font glif kapsamı** (`scripts/qc/font_coverage.py`): projenin yüklediği fontların (Fontsource alt kümeleri ve ağırlıkları) plandaki
  yazının, altyazının ve Türkçe alfabenin her karakterini kapsayıp kapsamadığını denetler. Eksikte (ör. `latin-ext` yüklenmemiş: ğ ş İ Ğ
  Ş ₺) öz denetim bulgu verir; yüklenmeyen ağırlık uyarıdır. Önceki Türkçe testi yalnızca Inter'i sınıyordu.
- **Önizlemede font bekleme:** şablon (`style.ts`, `Master.tsx`) stilde ve planda kullanılan bütün fontları her ağırlıkta, Türkçe örnek
  metinle yükleyip bekler; ilk karede yedek fontla çizim olmaz. Mevcut kampanya projeleri eski `src` dosyalarını korur; glif denetimi
  onlarda da çalışır.

**1.5.0** — yol haritasının son maddeleri
- **Müşteri adayı (form) sonucu + hizmet işletmesi:** sonuç türü `lead` (yol: anlık form · sitedeki form · arama; sitedeki form için
  Meta'nın Lead olayını görmesi gerekir). Ürün kaydı hizmet olabilir (`kind='service'`: süre, kapasite, randevu biçimi, bölge, düzenlenen
  alan, Meta özel reklam kategorisi ve kitle ülkeleri). Başa baş/hedef aday maliyeti = katkı × adaydan satışa dönüş oranı. Aday sonrası
  huni (ulaşılan → nitelikli → satış) haftalık dönem toplamıyla, kişisel veri olmadan (`lead_outcome_set`); koçlukta aday başı,
  nitelikli ve satış başına maliyet, dönüş oranı %90 aralığı, varsayılan oranın gözlenenle tutarlılığı. Tanışma, brief, konsept, çekim
  ve yayın paketinde hizmet dalı; özel reklam kategorisi resmi bölge listesinden; sağlıkta yönetmelik doğrulanamadığı için güvenli
  varsayılan (§7).
- **Meta A/B testi (yüksek bütçe):** `budget.py` `ab_check` (2–5 hücre, 7–30 gün, eşit bütçe — resmi; hücre başına ≥ 30 beklenen sonuç
  — yerel); uygunsa seçenek olarak sunulur, testi kullanıcı Deneyler'de kurar. Yapı `ab_test` yalnızca okunmuş çalışmayla yazılır; koçlukta
  hücre başına en düşük maliyet olasılığı ve Meta'nın kazananıyla uyuşma; hükümlerde "Meta'nın dağıtımı altında" yok.
  `ads_experiment_check_eligibility` (salt okuma) izin listesine eklendi; çalışma oluşturma araçları listede değil.
- **Vurgulu altyazı:** parçada en fazla bir vurgu sözcüğü (anahtar kelime → sayı/fiyat → en uzun anlamlı sözcük); ön ayarlar `plain` ·
  `keyword` · `keyword_upper` (Türkçe büyük harf) · `karaoke`; vurgu rengi stilden.
- **Ses efekti yoğunluğu:** 1 saniyede en fazla 2 efekt, aynı efekt 2 saniye içinde tekrar yok, efekt sahne içinde (doğrulayıcı); miks
  konuşma üstündeki efekti ~6 dB kısar, konuşmayı kısmaz.
- **Profil kontrolü** (`profile-check`): IG profili salt okumayla (son paylaşım, sıklık, video payı, yönlendirme, etkileşim); araçta
  olmayanlar (biyografi, bağlantı, öne çıkanlar) kontrol listesi.
- **Organik destek** (`organic`): kullanılmamış iyi klipler, kazanan reklamlar ve konuşma çekimlerinden aday listesi, haftalık takvim,
  taslaklar; paylaşım yapılmaz, reklam kararlarına girmez.
- Migration 006: `campaigns` ve `cycles` aynı satır ve kimliklerle yeniden kurulur (CHECK değişimi; yabancı anahtar denetimi işlem dışında
  kapatılır, sonda bütünlük denetlenir, ihlalde geri alınır); `products.kind`, `products.service_json`, `lead_outcomes` eklenir.

**1.4.9**
- **Varsayılan ses EMA**; ses kütüphanesi (VoxCPM2, 6 tasarlanmış ses) artık varsayılan değil. `tts_local.py capability` bilgisayarı
  ölçer: NVIDIA ekran kartı, RTX 30xx ve sonrası (bfloat16 için compute ≥ 8.0), ≥ 8 GB ekran belleği, sürücü CUDA ≥ 12.8, ≥ 15 GB boş
  disk. Uygunsa ve kurulu değilse kütüphane kullanıcıya **öneri** olarak sunulur (ek ses sayısı, indirme boyutu, boş alan); kabul ederse
  kurulur. Uygun değilse önerilmez, EMA kullanılır. Eşikler bu sürümde ölçüldü (RTX 5070: üretimde ≈ 6,1 GB ek ekran belleği, kurulu
  ≈ 9,8 GB).
- Seçilmiş kütüphane sesi bu bilgisayarda ya da o an çalışamıyorsa (motor yok, ekran belleği dolu) üretim EMA ile yapılır; sonuçta ve
  `.tts.json`'da `fallback` gerekçesi ve istenen ses yazılır.
- `tts_setup.py --engine voxcpm` uygun olmayan donanımda kurulumu reddeder (CPU yolu kaldırıldı). `voices --data-dir` her sesin bu
  bilgisayarda kullanılabilirliğini gösterir; doktor kütüphane uygunluğunu bilgi olarak yazar.

**1.4.8**
- **Mesajla satış modülü** (`dm-sales`): Instagram DM, WhatsApp, Messenger, telefon, web sohbeti, e-posta. Konuşma takma kodla
  (M-0001) tek tek ya da günlük toplam olarak kaydedilir; kişisel veri (telefon, e-posta, IBAN, kimlik no, @kullanıcı adı) sunucuda
  reddedilir. Durum makinesi: açık → nitelikli → teklif → satış/kayıp (kayıp nedeni zorunlu), sessiz/yeniden açma; satışta ödeme yolu
  zorunlu (mağaza bağlantısıyla ödenen satış çift sayılmaz). Günlük toplam o günün bütün konuşmalarıdır, tek tek kayıtlar onu aşamaz;
  gün markanın saat dilimindedir. Reklam bağı yalnızca kanıtla. Takip listesi, cevap/teklif/takip taslakları (gönderim yok).
- **Veri bağlantısı** (`data-connection`): satış düzenine (site platformu, Shopier, pazaryeri, DM, mağaza, kurumsal), ayarlara erişime ve
  müşteri verisi tercihine göre yol seçimi — platform entegrasyonu, piksel kodu, Events Manager'a yükleme (yalnızca açık onayla), sipariş
  içe aktarma, DM, elle. Platforma özgü adım yalnızca okunan resmi kaynakla "doğrulandı"; "tamam" yalnızca Purchase olayı görülerek ya da
  içe aktarmayla.
- **Mağaza sipariş içe aktarma** (`sales_import_csv`): her platformun CSV dışa aktarımı; yalnızca eşlenen sütunlar okunur, sipariş no
  hash'lenir, çok satırlı sipariş birleştirilir, aynı dosya iki kez sayılmaz, durum değişen sipariş güncellenir. Platform adı yazımından
  bağımsız; gün/ay sırası ve ondalık ayırıcı dosya için bir kez belirlenir; para birimi 3 harfli kod; UTF-16 okunur; aynı no farklı
  tarihle gelirse eski kayıt korunur.
- **Tek satış defteri** (koçluk): verilen dışa aktarım aralığı elle girişin dönemini kapsıyorsa dosya esastır; kapsamıyorsa ve mesaj
  kanallarında (DM modülü) aynı kanal ve dönemde ikisinden büyüğü sayılır; her çakışma rapora yazılır. Mağaza kaydı varken piksel satışı
  ayrıca eklenmez. **Meta ↔ mağaza** satırı (yalnızca pikselin gördüğü site/Shopier siparişleri) piksel sağlığını gösterir.
  Rapora mesajla satış hunisi (%90 aralık, kayıp nedenleri, ilk cevap süresi).
- **Reklam metni uzunluğu** (`checks.py copy`): Meta önerisi birincil 125 / başlık 40 / açıklama 30 görünür karakter (resmi kaynakla) +
  videonun yapısına göre kurallar (ana vaat görünür kısımda, dikeyde ilk cümle, videoda yazı/konuşma yoksa mesajı metin taşır, fiyat
  videodaysa tekrar etme); profil daha sıkı hedef verebilir.
- **Yerel seslendirme** (`tts_local.py`): VO artık bilgisayarda ve ücretsiz üretilir; ElevenLabs TTS yalnızca kullanıcı isterse yedek
  (ElevenLabs'in ana görevi çekimde olmayan sahnelerin görsel/klip üretimi). EMA Lightning (Apache-2.0, CPU) varsayılan ses; ses
  kütüphanesinde VoxCPM2 (Apache-2.0) ile metin tarifinden tasarlanmış 3 kadın + 3 erkek ses (gerçek kişiye ait değil; ekran kartı
  önerilir). Tek model yüklemesiyle 2–4 alım, kelime zamanları, okunuş eşlemesi (altyazı "850 TL" yazar), tepe koruması.
- **Yerel yazıya dökme** (`asr_local.py`, Whisper large-v3-turbo, MIT; CPU int8, torch yok, ≈ 1,9 GB): kullanıcı kaydı ve kamerada
  konuşmanın kelime zamanları ücretsiz (Scribe artık yedek). Sayı/para/yüzde okunuşu eşlenir ("850 TL" = "sekiz yüz elli lira").
  **Okunuş denetimi:** yerel seslendirmenin her alımı dökülüp metinle karşılaştırılır; farklı okunan alım farkıyla gösterilir.
- **Konuşmalı kurgu** (`asr_local.py cuts`): kameraya konuşan çekimde dolgu ("eee", dökümde olmayan sesli bölge), uzun sessizlik ve
  yeniden başlanan cümle (son alım tutulur) kesim **önerisi**; kullanıcı geri alabilir. Whisper'ın sözcük sınırları ses enerjisine
  oturtulur (duraklamadan sonraki sözcüğün başını sessizliğe çekiyordu). Tutulan parçalar kurgu planı sahnesi olur; kesikler dönüşümlü
  `punch_in` yakınlaştırmayla gizlenir; altyazı kurgu zamanına taşınır, VO altyazısıyla birleştirilebilir. Çekim rehberine "beğenmezsen
  cümlenin başından yeniden söyle" talimatı.
- Ses motorları isteğe bağlı ve ayrı ortamlarda (`tts_setup.py --engine ema|voxcpm|whisper`; boyut önce gösterilir, onaysız indirme yok;
  güncelleyici kurmaz). Windows 260 karakter yol sınırı hem motor ortamı hem model önbelleği için baştan denetlenir. Bütün modeller
  sınanan sürüme sabit ve çalışırken ağ kapalı; Whisper bağımlılıkları sabit (PyAV 19 faster-whisper 1.2.1 ile ses açamıyor). Doktor
  motor durumunu bilgi olarak gösterir.
- Satış kanalları genişledi (pazaryeri, Messenger, telefon). Migration 005 (yeni tablolar ve sütun; mevcut tablolar yeniden kurulmaz).
- §7: metin uzunluğu resmi; mesaj hedefli kampanyada başlatılan konuşma için ayrı alan bu bağlantıda yok (`results`); A/B test listesi
  okunabiliyor, ayrıntı bir çalışma olmadan sınanamadı.

**1.4.7**
- **Meta satışı görüyor mu:** S00b veri kümesinde son 7 günün Purchase olayını salt okumayla kontrol eder (`meta_signal_set/get`).
  Satış sonuçlu kampanya yalnızca Meta satışı görüyorsa açılır (sunucu kuralı). Görmüyorsa üç yol: piksel kur, satışları KVKK
  dayanağıyla Events Manager'a yükle, ya da bilinçli olarak mesaj/tıklama sonucuna optimize et. Durum ekranı uyarır.
- **Karar metriği raporda:** üstünlük olasılığı hook oranı üzerindendir ("tüm konseptlerin en iyisi olma", satış değil); her olasılık
  payda ile yazılır; Özet'te kararın sonuç maliyetinden mi üst huniden mi verildiği ve Meta'nın satış görüp görmediği.
- **"Reklam mı, teklif mi, sayfa mı?" teşhisi** (rapor bölümü): konseptler arası göreli açılış ve tıklama; tıklama var ama görünür satış
  yoksa "reklam sonrası şüpheli" — o turda kreatife satış gerekçeli olumsuz hüküm ve playbook kanıtı yazılmaz.
- **Satış kanalı ve talep:** `sales_add` kanal (Shopier, site, Instagram DM, WhatsApp, kurumsal, mağaza) ve tür (satış | talep) alır;
  rapor kanala göre yazar. Migration 004 (yalnızca sütun ekler).
- **Strateji:** problem tanımı ("ürün değil, alıcının problemi"), fiyat dışı teklif tasarımı (kişiselleştirme, paket, teslim güvencesi,
  kurumsal yol) ve kendi satış sayfası kontrol listesi.
- İlk tur yapısı değişmedi (tek set, "Meta'nın dağıtımı altında"); konsept başına eşit bütçeli ayrı set ve tahmine dayalı "ana reklam +
  kreatif test" seçenekleri değerlendirildi, eklenmedi (gerekçe: bütçe parçalanması ve ayrı öğrenme, eşit harcamanın kontrol sağlamaması,
  şema değişikliği riski, ana reklamın kanıtsız %80 bütçe alması).
- İlk turun reklam tavanı da kreatif test aracı sınırıdır: aç kalan konseptlerin hepsi sonraki turun tek testine sığar; S02 uyarısı
  Meta'nın tek sette bütçeyi eşit dağıtmadığını söyler.
- Aç kalan konsept (`carry_over`) sonraki turun kreatif testinde ilk sıradadır; hazır kreatifi yeni tur adıyla yeniden dışa aktarılır
  (render/çekim yok, ses korunur).

**1.4.6**
- Ölçekleme katmanı (test ayrı, ölçek tek): S16'da "büyüt" hükmü alan reklam ya ana sette bütçe artışıyla büyür ya da ayrı ölçekleme
  kampanyasına **mevcut gönderiyle** (beğeni ve yorumlar taşınır) taşınır. Taşıma dört koşul ister: doğrulanmış kreatif test yapısında
  hedef altı maliyet (P ≥ 0,90), günlük bütçe ≥ 7 × hedef maliyet (öğrenme için ~50 olay/hafta; yerel eşik), kampanya toplam sınırına
  sığma ve okunmuş gönderi kimliği. Hesap `coach.py` (`scale_candidates`, `budget.py scale_check`); sunucu eksik koşullu ya da gönderi
  kimliksiz taşıma maddesini reddeder.
- Yeni araçlar `scale_layer_set` / `scale_layer_get`: katman kaydı doğrulanır, üyeler ölçekleme setinin kimliğiyle kreatife bağlanır.
  S02'nin yeni bütçe planı kaydı silmez, kayıt yeni tura taşınır. Ölçekleme satırları test hesabından ayrılır; raporda ayrı bölüm
  ("Ölçekleme katmanı"), test hükmüne, önsele ve playbook kanıtına girmez. Ölçekleme harcaması toplam plana girer (`scale_layer_daily`);
  girmezse S02/S14 kapısı açılmaz. Takip, kayıtlı ölçekleme kampanyasını sapma saymaz.
- Slayt gösterisi riski (`scripts/qc/slideshow.py`): durağan kaynak payı, zayıf hareket, açılışta hareket, ardışık tekrar, tekdüze
  ritim, yazıya yaslanma. Öz denetimde `critical` düzeltilecek bulgu, `high` uyarı; QC'de de çalışır. Eşikler yereldir.
- Referans video (`scripts/analyze/reference.py`): kullanıcının "şuna benzer" dediği videonun kesimleri, çekim süreleri, hareket
  profili, sesi ve ekran yazısı bantları ölçülür; S03'te sözlükle kodlanıp **farklılaşan** yönler önerilir. Referans klasörü
  (`/references/`) kurgu planında kaynak olamaz.
- Son iki madde açık kaynak OpenMontage'daki fikirlerden uyarlandı; kod ve eşikler bu plugin'indir (AGPLv3 kodu alınmadı).
- §7: "%20–30 test bütçesi" ajans önerisi olarak işaretlendi (Meta'nın değil); öğrenme olayı sayısı ve "mevcut gönderi beğenileri
  taşır" teyit edilmedi; aynı gönderinin iki sette birlikte yayında kalmaması yerel koruma kuralı.
- Test düzeltmesi: güncelleyici testi Windows'ta geçici klasör yolundaki "pytest" sözcüğünü komut sanıyordu.

**1.4.5**
- Kreatif çeşitliliği: test hakkı önce farklı alıcılara konuşan farklı fikirlere gider. Yeni `buyer` (kime konuşuyor) sözlük ekseni
  (sözlük 1.5.0); ürün tanışmasının 5. sorusu alıcıları ve anları ayrı kaydeder (`buyers_json`, migration 003).
- S03 kapısı keşif konseptlerini denetler: konsept başına tek test hook'u (öteki açılışlar yedek, sonraki turun karşılaştırması için),
  tek alıcı, konseptler arasında farklı alıcı ve `emotion/moment/proof/first_frame`'den en az ikisinde fark. Aynı denetim görüşme
  sırasında `concept_diversity_check` ile. Birincil doğrulama çifti muaf. Yedek hook'tan üretilen çıktı test reklamı olarak kaydedilemez.
- `concept_upsert` / `hook_upsert` güncellemede verilmeyen alanları korur; ses niyeti gibi tek alanlı güncelleme kararı, alıcıyı ve
  yedek işaretini silmez.
- Meta dayanağı `ref-legal-tr-meta` §7'de: Advantage+ kitle, kreatif yorgunluğu ve öğrenme aşaması resmi; "benzer reklamlar aynı
  kişilere gider" teyit edilmedi, kural yerel koruma kuralıdır. Alıcı etiketi reklam metninde izleyiciye atfedilmez (§8a).

**1.4.4**
- Ayrı müşteri kurulum/güncelleme paketi; güncellemede test ve örnek render yok.
- Kullanım hatalarında yerel log ve kullanıcı bildirimi; otomatik veri gönderimi yok.

**1.4.3**
- Meta reklam standartları (`ref-legal-tr-meta` §8, resmi yardım merkezi metinlerinden): kişisel özellikler, sansasyonel içerik, sağlık
  ve görünüm, önce/sonra sahnesinin kategoriye göre kuralı. Konsept, çekim planı, QC, yayın paketi ve QC incelemecisi bunu denetler.
- `checks.py meta-text --plan | --text`: Türkçe metinde kişisel özellik imaları, şok/korku dili, sağlıkta kesin/süreli sonuç vaadi ve
  önce/sonra için uyarı taraması. Uyarıdır, karar değildir; her uyarı QC'de gözle karara bağlanır.

**1.4.2**
- Meta platform kuralları için kaynak protokolü (`ref-legal-tr-meta` §7): her kural resmi (yardım merkezi `ads_get_help_article` ya da
  canlı araç, bağlantı + tarih), yerel koruma kuralı ya da "teyit edilmedi" olarak işaretlenir. Strateji, yayın paketi, QC, takip,
  koçluk ve kurgu bu durumu denetler.
- Güvenli alan: açıklama metni (`disclaimer.on`) ya da AI (`ai_share > 0`) içeren 9:16 planda alttaki %40 boş (Meta resmi kılavuzu).
- Kreatif test payı ~%20 artık "Meta sınırı" diye değil, plugin'in yerel üst sınırı ve teyit edilmemiş Meta önerisi diye yazılır;
  günlük bütçe artışı ≤ %20 yerel koruma kuralıdır.
- Takip: ilk harcamadan sonra Meta kıyas araçları (`ads_insights_industry_benchmark`, `ads_insights_auction_ranking_benchmarks`;
  2.0.0'dan itibaren `ads_insights_performance_vs_peers`)
  bağlam olarak; veri yoksa "kıyas yok". Kıyas önsel değildir.
- Geçmiş ve kıyas yokken "sektör ortalaması" vaadi engellendi.

**1.4.1**
- Sabit ana menü (9 madde, `hooks/menu.json` + `hooks/menu.py`); "menü" her yerden ana ekrana döner; sayılar yalnızca menüdeyken menü
  maddesidir. Yeni `menu_render(session_id)` aracı hook'la aynı metni verir.
- İlk kurulum düzeltmesi: Claude Code'u kuran resmi betiğin açtığı katı mod `kurulum.ps1`'i 1/5'te durduruyordu (`Set-StrictMode -Off`).
- Hook çıktısı ASCII kaçışlı JSON: Windows kod sayfasında Türkçe karakterler artık bozulmaz.
- Doctor: çakışan genel skill'ler ayrı madde (`global_skills`); "dokunma" kararı sapma olarak kaydedilir. `setup_verified_at` statik kontrol
  geçmeden yazılmaz.
- `meta_fields.json` canlı doğrulanmış kanonik adlarla; ekonomi hesabında bilinmeyen maliyet kalemi çökme yerine "bilinmiyor"; rakip görüntüsünde
  `competitor_id` doğrulaması; profil düzeyinde tek açık devam notu; `memory_add` kaynak değeri skill'de düzeltildi.
- Güncelleme: aynı kurulum dosyası (`kur.cmd`) yeniden çalıştırılır; veriler korunur, canlı kontrollerin etkilenen maddeleri yeniden yapılır.
