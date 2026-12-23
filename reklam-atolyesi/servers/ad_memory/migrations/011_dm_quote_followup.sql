-- 011 (2.10.24): teklif takibi. Yalnızca sütun ekler (CHECK değişmez, tablo yeniden kurulmaz; eski kayıtlarda iki alan da boş kalır).
-- Teklifin son geçerlilik zamanı (UTC). Takip listesinde süresi dolmak üzere olan teklif ayrıca görünür.
ALTER TABLE dm_threads ADD COLUMN quote_valid_until TEXT;
-- Konuşmanın organik kaynağı nereden geldiği: profile | post | comment | story | other (yalnızca source='organic'; doğrulama kodda).
ALTER TABLE dm_threads ADD COLUMN source_detail TEXT;
