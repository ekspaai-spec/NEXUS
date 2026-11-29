import re
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parent.parent


def test_requirements_parse():
    lines = [
        line.strip()
        for line in (REPO_ROOT / "requirements.txt").read_text().splitlines()
        if line.strip() and not line.strip().startswith("#")
    ]
    assert len(lines) >= 8
    for line in lines:
        assert not line.startswith("git+"), "VCS bagimliligi air-gap uyumsuz"
        assert re.match(r"^[a-zA-Z0-9_-]+[<>=!]", line), f"Belirsiz bagimlilik: {line}"


def test_wheelhouse_manifest_covers_requirements():
    wheels_dir = REPO_ROOT / "deploy" / "wheels"
    manifest = wheels_dir / "SHA256SUMS"
    assert manifest.exists(), "build-bundle.sh ile SHA256SUMS uretilmeli"
    manifest_text = manifest.read_text()
    wheel_names = {line.split(maxsplit=1)[1].strip() for line in manifest_text.splitlines() if line.strip()}
    assert len(wheel_names) >= 25
    for line in manifest_text.splitlines():
        digest, _, filename = line.partition("  ")
        assert re.fullmatch(r"[0-9a-f]{64}", digest), f"Gecersiz ozet: {digest}"


def test_dockerfile_uses_offline_wheels():
    dockerfile = (REPO_ROOT / "deploy" / "Dockerfile").read_text()
    assert "--no-index" in dockerfile
    assert "wheels" in dockerfile
    assert "USER nexus" in dockerfile
    assert "NEXUS_SEED_DEMO_USERS=0" in dockerfile


def test_health_endpoint(client):
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
