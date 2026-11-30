import re
from pathlib import Path

WORKFLOW = Path(__file__).resolve().parents[1] / ".github" / "workflows" / "docker-image.yml"


def test_docker_workflow_publishes_apteka_claude_image() -> None:
    text = WORKFLOW.read_text(encoding="utf-8")

    assert "IMAGE_NAME: apps-apteka-claude-ai" in text
    assert "kokiko" not in text.lower()
    assert "${{ env.IMAGE_NAME }}:latest" in text


def test_docker_tags_are_valid_when_dispatching_a_feature_branch() -> None:
    text = WORKFLOW.read_text(encoding="utf-8")
    tags = [
        line.strip()
        for line in text.splitlines()
        if line.strip().startswith("${{ secrets.DOCKERHUB_USERNAME }}/")
    ]
    assert tags
    for template in tags:
        reference = (
            template.replace("${{ secrets.DOCKERHUB_USERNAME }}", "example")
            .replace("${{ env.IMAGE_NAME }}", "apps-apteka-claude-ai")
            .replace("${{ github.ref_name }}", "feat/apteka-image-build")
            .replace("${{ github.sha }}", "a" * 40)
        )
        tag = reference.rsplit(":", 1)[1]
        assert re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_.-]{0,127}", tag), reference
