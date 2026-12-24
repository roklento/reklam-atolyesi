---
description: "Kurulumu canlı olarak kontrol eder: hesap bağlantıları, otomatik kontroller, Meta bağlantısı ve son kontrol listesi"
argument-hint: "[madde-id]"
---

Bu komut oturumu plugin moduna alır (UserPromptSubmit/UserPromptExpansion hook'u `/reklam-atolyesi:` önekinden tanır); hook bağlamındaki `session_id`, `plugin` ve `data_dir` değerlerini kullan. Maliyet koruması ve Meta izin listesi bu oturumda geçerlidir.

Canlı kurulum kontrolünü yürüt (spec 12.10 canlı liste, 16.5, 12.13). Statik kısım kurulumda `doctor.py` ile yapıldı; durumunu
`system_manifest_get()` ile göster. Argüman verildiyse (`$ARGUMENTS`) yalnızca o maddeyi yeniden çalıştır. Madde kimlikleri
`system_manifest_get(section="live_checks")`'tedir.

1. **Hesap bağlantıları:** kullanıcıyı `/mcp` ekranına yönlendir: `plugin:reklam-atolyesi:ElevenLabs` ve `plugin:reklam-atolyesi:meta-ads` için
   OAuth (Meta'da hesap ve sayfalar seçilir, izin seviyesi **salt okuma**). Meta MCP erişilemiyorsa (`is_ads_mcp_enabled=false`, yetki yok)
   CSV yolu açıkça seçilir: `settings_set("meta_data_mode_default", "csv")` (MCP ise `"mcp"`).
2. **ad-memory:** plugin içinden `data_dir` ile başladı mı, şema sürümü doğru mu (`system_manifest_get`).
3. **UserPromptSubmit gerçekten tetikleniyor:** bu mesajın bağlamında `[reklam-atolyesi] plugin modu: açık` satırı ve veritabanından okunan
   profil sayısı görünüyor mu.
4. **PreToolUse (Meta) gerçekten tetikleniyor:** izin listesinde **olmayan ama zararsız bir okuma aracı** (`ads_get_ad_account_custom_audiences`)
   plugin'in `meta-ads` sunucusunda çağrılır ve hook'un reddettiği görülür. Yazan ya da harcama başlatan araçla bu test **yapılmaz**.
5. **ElevenLabs:** bağlı; araç listesi `hooks/elevenlabs_tools.json` sınıflarıyla karşılaştırılır (sınıflandırılmamış ücretli araç bildirilir;
   liste insan onayıyla güncellenir). Her ücretli aracın canlı şemasında `estimate_only` desteği okunur; okunan şemalar
   `<data_dir>/logs/el-sema-<tarih>.json` dosyasına `{"tools": {"<araç>": <inputSchema>}}` olarak yazılır ve
   `runtime_record("el_estimate_schema", "passed", evidence_ref=<dosya>, component_hashes={"tools_with_estimate_only": [...]})`
   kaydedilir. Sunucu şemada alanı görmediği aracı reddeder; plugin'in ElevenLabs araç sınıfları değişirse kayıt yeniden yapılır. Desteklenen bir araçta
   `estimate_only: true` ile fiyat dönüyor mu (ücretsiz). Fiyat sorgusu `flow_id` verilmezse hesapta her seferinde yeni ve boş bir
   çalışma açar: önce `<data_dir>/logs/el-fiyat-denemesi.json` dosyasındaki `flow_id` değerini kullan. Dosya yoksa ya da
   o çalışma silinmişse (`creative_get_flow` bulamaz) bir kez `creative_create_flow(name="Reklam Atölyesi fiyat denemesi")` ile aç ve
   dönen değeri bu dosyaya `{"flow_id": "…"}` olarak yaz; bu kontroldeki bütün fiyat sorgularında aynı `flow_id` değerini ver.
   Kullanıcıya bu adda boş bir çalışma kaldığını ve silebileceğini söyle. Maliyet korumasının gerçek host tetiklenmesi ücretsiz bir listeleme çağrısında
   geçici deny testiyle sınanır; geçici kural test sonunda kaldırılır.
6. **Meta veri yolu:** MCP'de salt okuma ve `ads_get_ad_accounts` → `is_queryable`; `ads_get_field_context` ile `meta_fields.json` alanları;
   izin listesi gerçek araç listesiyle karşılaştırılır; deney araçları (`ads_experiment_list_tests`) okunabiliyor mu. CSV yolunda sentetik
   örnekle eşleme şeması (`meta_tools.py synth-csv` + `csv-check`) ve otomatik çekmenin kapalı olduğu gösterilir; MCP'ye özgü maddeler
   `not_applicable` + gerekçe.
7. **Reklam Kütüphanesi kapsamı:** kullanıcının verdiği bir terim ve hesap bölgesinin ülke koduyla tek `ads_library_search`; ticari reklam dönüyor
   mu, hangi alanlar geliyor (başlangıç/bitiş, önizleme bağlantısı, platformlar). Dönmüyorsa S01b yedek yolu o profil için varsayılan.
8. **Zamanlanmış işler** (masaüstü uygulaması varsa): dört iş sentetik profil için bir kez "Şimdi çalıştır" ile denenir; okuma araçlarına
   "her zaman izin ver", ücretli ve Meta yazma araçları görev izinlerinde engelli; sonra iş tanımları silinir. Yalnızca terminal varsa
   gerekçesiyle kaydedilir.
9. **Workflow'lar:** `analyze-footage` iki sentetik klipte (ya da yedek yol), `render-variants`, `qc-review`, `analyze-competitors`.
10. **Canlı kabul listesi (16.5):** adımlar `system_manifest_get(section="live_checks")` içinde `acceptance_16_5` maddesinin `steps`
    listesindedir. Hepsini yazıldığı sırayla uygula (`do`), gördüğün sonucu beklenenle (`expect`) karşılaştır. Adım ekleme, atlama ya da
    değiştirme. **Ücretli çağrı ve Meta çağrısı yapma.** Sonuçları `<data_dir>/logs/kabul-<tarih>.json` dosyasına yaz:
    `{"profile_id": <ilk test profili>, "steps": {"<adım id>": {"ok": true, "seen": "<gördüğün sonuç>"}}}`. Sonra
    `runtime_record("acceptance_16_5", "passed", evidence_ref=<dosya>, component_hashes=…)`. Sunucu eksik ya da geçmeyen adımda
    "geçti" kaydını reddeder. Bir adım beklendiği gibi sonuçlanmazsa `failed` yaz ve hangi adımın geçmediğini kullanıcıya söyle;
    dosyayı geçirmek için sonucu değiştirme. Deneme yarıda kalsa da test profillerini arşivle.
11. **Öteki plugin'ler (1.6.0):** `python scripts/lib/plugin_scan.py` çalıştırılır (`claude plugin list --json`, olmazsa
    `~/.claude/plugins` kayıtları). Video üretimi/kurgu işini üstlenebilecek skill'i olan ya da ücretli üretim/yayın sağlayıcısına MCP
    sunucusu bağlayan plugin'ler (`hooks/plugin_clash.json`) kullanıcıya adıyla gösterilir: bu sunucuların araçları `meta_guard` ve
    `cost_guard` kalıplarına uymayabilir, skill'leri plan → render → QC kapılarını atlatabilir. Kullanıcı her biri için **kapat**
    (`claude plugin disable <id>`, geri alınabilir) ya da **dokunma** der; "dokunma" `settings.install_deviations_json` içine
    `check="plugins"`, `plugin_ids`, `decided_by="user"` ile yazılır. Kuruluşça zorunlu (`required_by_org`) plugin kapatılmaz, yalnızca
    sapma olarak kaydedilir. Öteki plugin'lerin skill'leri ve MCP araçları bu plugin'in işlerinde hiçbir zaman çağrılmaz.

Her madde `runtime_record(item_id, status, scope, evidence_ref, component_hashes, not_applicable_reason?)` ile kaydedilir; `component_hashes` içine maddenin `components` listesindeki her anahtarın `system_manifest_get(section="component_hashes")` değeri konur (sürüm değişince yalnızca etkilenen maddeler `stale` olur; 12.13). Profil/hesap/veri yoluna özgü sonuçlar `scope="profile:<id>" | "account:<id>" | "data_path:mcp|csv"` ile yazılır. Ortak zorunlu
maddeler geçince ve statik kontrol kayıtlıysa (`setup_static_ok_at`) `setup_verified_at` sunucu tarafından yazılır. `setup_static_ok_at` boşsa
kullanıcıya kurulum dosyasını (`kur.cmd`) yeniden çalıştırmasını söyle (veri korunur, güncelleme olarak tanınır). Geçmeyen madde kullanıcıya nasıl düzeltileceğiyle söylenir; başarısız
güvenlik kontrolü "uygulanamaz" diye gizlenmez.
