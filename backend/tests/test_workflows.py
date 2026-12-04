"""Static and contract tests for exported n8n workflows and privacy guardrails."""

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WORKFLOWS_DIR = ROOT / "workflows"


def test_exported_workflows_are_valid_inactive_and_credential_free() -> None:
    json_files = sorted(WORKFLOWS_DIR.glob("*.json"))
    assert len(json_files) >= 4
    for wf_path in json_files:
        data = json.loads(wf_path.read_text(encoding="utf-8"))
        assert data.get("active") is False, f"{wf_path.name} deve ficar desativado (active=false)"
        nodes = data.get("nodes", [])
        assert len(nodes) >= 2
        node_names = {node["name"] for node in nodes}
        for node in nodes:
            assert not node.get("credentials"), f"{wf_path.name} não pode conter credenciais"
        for src, conn in data.get("connections", {}).items():
            assert src in node_names
            for branch in conn.get("main", []):
                for edge in branch:
                    assert edge["node"] in node_names


def test_inline_js_matches_source_files() -> None:
    recv = json.loads((WORKFLOWS_DIR / "receive-message.json").read_text(encoding="utf-8"))
    recv_js = next(
        n["parameters"]["jsCode"] for n in recv["nodes"] if n["name"] == "Normalizar mensagem"
    )
    assert recv_js == (WORKFLOWS_DIR / "normalize-message.js").read_text(encoding="utf-8").rstrip("\n")

    sim = json.loads((WORKFLOWS_DIR / "analyze-jobs.json").read_text(encoding="utf-8"))
    sim_js = next(
        n["parameters"]["jsCode"] for n in sim["nodes"] if n["name"] == "Simular análise"
    )
    assert sim_js == (WORKFLOWS_DIR / "simulate-analysis.js").read_text(encoding="utf-8").rstrip("\n")


def test_secrets_and_privacy_scanner_passes() -> None:
    result = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "check_secrets.py")],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr or result.stdout
