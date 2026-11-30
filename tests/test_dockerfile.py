from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]


def test_dockerfile_defaults_to_production_apteka_api() -> None:
    dockerfile = (PROJECT_ROOT / "Dockerfile").read_text(encoding="utf-8")

    assert "APTEKA_BASE_URL=https://api.apteka.md" in dockerfile
    assert "APTEKA_MEDIA_BASE_URL=https://api.apteka.md" in dockerfile
    assert '"--port", "8000"' in dockerfile


def test_dockerignore_keeps_secrets_out_of_image() -> None:
    dockerignore = (PROJECT_ROOT / ".dockerignore").read_text(encoding="utf-8")

    assert ".env" in dockerignore.splitlines()
