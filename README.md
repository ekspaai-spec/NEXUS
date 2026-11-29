# NEXUS

EKS-PA NEXUS — kaynak bağımsız Kurumsal Anlam Katmanı. On-premise ve air-gap ortamda çalışacak şekilde tasarlanır.

## Sprint 1 Durumu

- **NX-S1-001 (tamamlandı):** Belge alım servisi, rol bazlı erişim (RBAC), JWT oturum, denetim kaydı.
- **NX-S1-002 (tamamlandı):** Hibrit arama (BM25 + yoğun vektör, ağırlıklı RRF 1.0/0.5), sorgu öncesi erişim filtresi ve atıflı çıkarımsal yanıt. Değerlendirme `NEXUS_JWT_SECRET=... python -m evaluation.run_eval` (sıralamadan bağımsız qrels; Recall@5 ilk 5 sonuçla, nDCG@10 tüm ilgili etiketlerle ideal sıralama): hibrit Recall@5 0.990, MRR@10 0.948, nDCG@10 0.948; gecikme p95 servis 70.9 ms / HTTP uçtan uca 83.7 ms (sentetik set, 10 belge / 20 parça / 50 sorgu).
- **NX-S1-003 (birleşik):** Web arayüzü — oturum, sorgu, tıklanabilir kaynak atıfları (parça metnine odaklanma), erişim reddi mesajı ve rol bazlı panel görünürlüğü. Build gerektirmez; statik dosyalar FastAPI tarafından sunulur (`/` ve `/static`). Jeton `sessionStorage`'da tutulur; XSS saldırı yüzeyi nedeniyle üretimde HttpOnly çerez yaklaşımı değerlendirilmelidir (açık risk).
- **NX-S1-004/005:** Sırasıyla air-gap paketleme ve bağımsız doğrulama.

## Kurulum

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/uvicorn nexus.main:app --reload
```

API temel adresi: `http://localhost:8000/api/v1`

## Test

```bash
.venv/bin/pytest
```

## Yapılandırma (Ortam Değişkenleri)

| Değişken | Varsayılan | Açıklama |
|---|---|---|
| `NEXUS_DATABASE_URL` | `sqlite:///./nexus.db` | SQLAlchemy bağlantısı; PostgreSQL'e geçiş için değiştirilir. |
| `NEXUS_JWT_SECRET` | yok | JWT imza anahtarı; en az 32 karakter. Tanımsız/geçersizse ve demo modu kapalıysa uygulama başlamayı reddeder. |
| `NEXUS_ACCESS_TOKEN_MINUTES` | `60` | Erişim jetonu ömrü (dakika). |
| `NEXUS_MAX_UPLOAD_MB` | `25` | Maksimum belge boyutu. |
| `NEXUS_CHUNK_MAX_WORDS` | `400` | Parça başına maksimum kelime. |
| `NEXUS_SEED_DEMO_USERS` | `0` | `1` iken boş veritabanında demo kullanıcıları oluşturur ve varsayılan JWT anahtarına izin verir; yalnız demo için. |

## Air-Gap Kurulum

Paketleme yapıları `deploy/` altındadır: bağlantılı makinede `deploy/build-bundle.sh` tekerlekleri ve SHA256 manifestini üretir; air-gap makinede `deploy/install.sh` `--no-index` ile yalnız yerel tekerleklerden kurar. Ayrıntılar için `deploy/README.md`.

## Demo Kullanıcıları (yalnız demo)

`NEXUS_SEED_DEMO_USERS=1` iken ilk başlatmada oluşturulur; parolalar `nexus-demo-password`:

| Kullanıcı | Rol |
|---|---|
| `admin` | admin |
| `analyst` | analyst |
| `viewer` | viewer |

Üretim kullanımı için `NEXUS_SEED_DEMO_USERS=0` ayarlanmalı ve kullanıcılar yönetici tarafından oluşturulmalıdır.

## Tasarım Kararları

- Veritabanı: SQLite (demo) — PostgreSQL'e geçiş `NEXUS_DATABASE_URL` ile yapılır.
- Parola özeti: Argon2id.
- Yetkilendirme: Rol-belge sınıfı matrisi (`nexus/constants.py`); API + retrieval + generation katmanlarında uygulanır.
- Sayfa doğruluğu: Yalnız PDF için gerçek sayfa numaraları; TXT ve DOCX'te sayfa bilgisi 1 olarak işaretlenir (Sprint 1 kapsamı).
- Hesap kilitleme: 5 başarısız denemeden sonra 15 dakika (veritabanı tabanlı).
- Yoğun vektör kanalı: özellik karmalemeli TF-IDF (4096 boyut, kelime + bigram + 4-5 karakter önek) — sözcüksel bir yer tutucudur. Gerçek nöral embedding modeli (ADR-005) hedef donanım doğrulamasından sonra değiştirilir; bu açık bir varsayımdır.
- RRF kanal ağırlıkları (1.0 BM25 / 0.5 yoğun) sentetik kabul setinde kalibre edilmiştir; gerçek veriyle yeniden ayarlanması gerekir.
- Şema yükseltme: başlangıçta `run_migrations()` eksik `chunks.embedding` kolonunu ekler ve boş embedding'leri metinden geri doldurur; NX-S1-001 veritabanları veri kaybı olmadan yükseltilir (`tests/test_migrations.py`).

## Proje Yapısı

```
nexus/
├── main.py        # FastAPI uygulaması, yaşam döngüsü
├── config.py      # Yapılandırma
├── database.py    # SQLAlchemy kurulumu
├── models.py      # ORM modelleri
├── constants.py   # Rol, sınıflandırma, erişim matrisi
├── schemas.py     # Pydantic şemaları
├── errors.py      # Hata zarfı ve işleyiciler
├── security.py    # Parola özeti ve JWT
├── auth.py        # Oturum uçları ve bağımlılıklar
├── documents.py   # Belge uçları
├── extraction.py  # PDF/TXT/DOCX metin çıkarma
├── chunking.py    # Parçalama
└── audit.py       # Denetim kaydı yardımcıları
tests/            # RBAC, oturum, parçalama testleri
```

## Air-Gap Notu

Tüm bağımlılıklar pip ile kurulabilir paketlerdir; harici SaaS çağrısı yoktur. Air-gap paketleme (imajlar, çevrimdışı ağırlıklar) NX-S1-004 kapsamındadır.
