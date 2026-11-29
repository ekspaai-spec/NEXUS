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

- Tekerlek paketleri bu depoya dahildir (`deploy/wheels/`); kurulum `--no-index` ile tamamen yereldir.
- İmaj boyutu hedefi ≤ 8 GB: python:3.12-slim tabanı + bağımlılıklar ~1 GB.
- Konteyner imaj derlemesi bu sandbox'ta Docker daemon olmadığından doğrulanamadı; air-gap QA adımında tekrarlanmalı (açık risk).
- Uygulama internete hiçbir istek göndermez; LLM/embedding bileşenleri yereldir.
