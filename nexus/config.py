import os


def _int_env(name: str, default: int) -> int:
    raw = os.environ.get(name, "")
    try:
        return int(raw) if raw else default
    except ValueError:
        return default


DATABASE_URL = os.environ.get("NEXUS_DATABASE_URL", "sqlite:///./nexus.db")
JWT_ALGORITHM = "HS256"
ACCESS_TOKEN_MINUTES = _int_env("NEXUS_ACCESS_TOKEN_MINUTES", 60)
MAX_UPLOAD_MB = _int_env("NEXUS_MAX_UPLOAD_MB", 25)
CHUNK_MAX_WORDS = _int_env("NEXUS_CHUNK_MAX_WORDS", 400)
LOCKOUT_THRESHOLD = _int_env("NEXUS_LOCKOUT_THRESHOLD", 5)
LOCKOUT_MINUTES = _int_env("NEXUS_LOCKOUT_MINUTES", 15)
SEED_DEMO_USERS = os.environ.get("NEXUS_SEED_DEMO_USERS", "0") == "1"
DEMO_PASSWORD = "nexus-demo-password"

_DEV_DEMO_SECRET = "dev-only-secret-change-me"
_env_secret = os.environ.get("NEXUS_JWT_SECRET", "")
if _env_secret.strip():
    JWT_SECRET = _env_secret
elif SEED_DEMO_USERS:
    JWT_SECRET = _DEV_DEMO_SECRET
else:
    JWT_SECRET = ""


def validate_config() -> None:
    if SEED_DEMO_USERS:
        return
    if len(JWT_SECRET) < 32:
        raise RuntimeError(
            "NEXUS_JWT_SECRET tanımsız veya geçersiz: en az 32 karakter gereklidir. "
            "Yalnızca demo kurulumlarında NEXUS_SEED_DEMO_USERS=1 ile varsayılan anahtar kullanılabilir."
        )
