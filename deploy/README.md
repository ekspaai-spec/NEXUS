# Air-Gap Kurulum Rehberi

## Akış

1. **Bağlantılı makinede** paketleri üret:
   ```bash
   deploy/build-bundle.sh
   ```
   Tüm pip tekerlekleri `deploy/wheels/` altına iner; `SHA256SUMS` bütünlük manifesti üretilir.
2. Depoyu (tekerlekler dahil) air-gap makineye taşı (çıkartılabilir disk, scp, vb.).
3. **Air-gap makinede** bütünlüğü doğrula:
   ```bash
   cd deploy/wheels && sha256sum -c SHA256SUMS
   ```
4. Kur:
   ```bash
   deploy/install.sh
   ```
5. `deploy/.env.example` dosyasını `.env` olarak kopyala; `NEXUS_JWT_SECRET` için en az 32 karakter rastgele değer üret:
   ```bash
   python3 -c "import secrets; print(secrets.token_urlsafe(48))"
   ```
6. Konteyner yolu tercih edilirse:
   ```bash
   cd deploy && docker compose up -d --build
   ```

## Çevrimdışı Lisans Doğrulama Kaydı

| Paket | Lisans | Air-gap uyumu |
|---|---|---|
| FastAPI | BSD-3-Clause | Uyumlu |
| Starlette | BSD-3-Clause | Uyumlu |
| Uvicorn | BSD-3-Clause | Uyumlu |
| SQLAlchemy | MIT | Uyumlu |
| PyJWT | MIT | Uyumlu |
| argon2-cffi | MIT | Uyumlu |
| pypdf | BSD-3-Clause | Uyumlu |
| python-docx | MIT | Uyumlu |
| python-multipart | Apache-2.0 | Uyumlu |
| pytest (yalnız geliştirme) | MIT | Çalışma imajına girmez |
| httpx2 (yalnız test) | BSD | Çalışma imajına girmez |

## Doğrulama Durumu

- Tekerlek paketleri bu depoya dahildir (`deploy/wheels/`); `SHA256SUMS` doğrulaması 32/32 OK (nx-s1-integration dalı).
- `install.sh` (--no-index) birleşik dalda tekrar koşuldu; smoke: health + oturum + yükleme + sorgu + atıf ucu 200.
- Gerçek ağ ad alanı izolasyonu (unshare) bu sandbox'ta salt-okunur /proc nedeniyle denenemedi; pip `--no-index` ağ G/Ç'sini yapısal olarak engeller. QA'da `unshare -n` ile tekrarlanmalı.
- İmaj boyutu hedefi ≤ 8 GB: python:3.12-slim tabanı + bağımlılıklar ~1 GB.
- Konteyner imaj derlemesi bu sandbox'ta Docker daemon olmadığından doğrulanamadı; air-gap QA adımında açık kontrol olarak tekrarlanmalı.
- Uygulama internete hiçbir istek göndermez; LLM/embedding bileşenleri yereldir.
