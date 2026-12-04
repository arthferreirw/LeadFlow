"""Verify repository files do not leak secrets, .env values, or real WhatsApp JIDs."""

import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

IGNORED_DIRS = {
    ".git",
    ".venv",
    "__pycache__",
    ".pytest_cache",
    ".ruff_cache",
    "backups",
    "node_modules",
}

TEXT_EXTENSIONS = {
    ".py", ".js", ".ts", ".json", ".yaml", ".yml", ".md", ".txt", ".sql", ".sh", ".example", ""
}

ALLOWED_EXAMPLE_JIDS = {
    "5511999999999@s.whatsapp.net",
    "5511988888888@s.whatsapp.net",
    "5511900000000@s.whatsapp.net",
}

SECRET_ENV_KEYS = {
    "POSTGRES_PASSWORD",
    "DATABASE_URL",
    "INTEGRATION_KEY",
    "EVOLUTION_API_KEY",
    "N8N_ENCRYPTION_KEY",
    "EVOLUTION_WEBHOOK_KEY",
    "CRM_PASSWORD",
    "GEMINI_API_KEY",
    "AUTO_REPLY_ALLOWED_JIDS",
}

GEMINI_KEY_RE = re.compile(r"AIza[0-9A-Za-z_-]{20,}")
REAL_BR_JID_RE = re.compile(r"\b55\d{10,11}@s\.whatsapp\.net\b")


def load_example_placeholders() -> set[str]:
    example_path = ROOT / ".env.example"
    if not example_path.is_file():
        return set()
    placeholders: set[str] = set()
    for line in example_path.read_text(encoding="utf-8", errors="ignore").splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or "=" not in stripped:
            continue
        _, _, raw_value = stripped.partition("=")
        value = raw_value.strip().strip('"').strip("'")
        if value:
            placeholders.add(value)
    return placeholders


def load_local_secrets() -> list[tuple[str, str]]:
    """Read local .env secret values into memory for leak detection without printing them."""
    env_path = ROOT / ".env"
    if not env_path.is_file():
        return []
    placeholders = load_example_placeholders()
    found: list[tuple[str, str]] = []
    for line in env_path.read_text(encoding="utf-8", errors="ignore").splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or "=" not in stripped:
            continue
        key, _, raw_value = stripped.partition("=")
        key = key.strip()
        value = raw_value.strip().strip('"').strip("'")
        if key not in SECRET_ENV_KEYS or not value or value in placeholders:
            continue
        if key == "AUTO_REPLY_ALLOWED_JIDS":
            for jid in value.split(","):
                jid = jid.strip()
                if len(jid) >= 8 and jid not in ALLOWED_EXAMPLE_JIDS:
                    found.append((key, jid))
                    digits = jid.split("@", 1)[0]
                    if len(digits) >= 10:
                        found.append((f"{key}_NUMBER", digits))
        elif len(value) >= 8:
            found.append((key, value))
    return found


def iter_candidate_files() -> list[Path]:
    """Return tracked/versionable files (or all non-ignored files when git is not initialized)."""
    if (ROOT / ".git").exists():
        result = subprocess.run(
            ["git", "ls-files"],
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=False,
        )
        if result.returncode == 0:
            return [ROOT / line for line in result.stdout.splitlines() if line.strip()]
    files: list[Path] = []
    for path in ROOT.rglob("*"):
        if not path.is_file():
            continue
        rel = path.relative_to(ROOT)
        if any(part in IGNORED_DIRS for part in rel.parts):
            continue
        if path.name == ".env" or (path.name.startswith(".env.") and path.name != ".env.example"):
            continue
        if path.suffix in {".pyc", ".gz", ".dump"}:
            continue
        files.append(path)
    return sorted(files)


def check_git_tracked_sensitive_files(findings: list[str]) -> None:
    if not (ROOT / ".git").exists():
        return
    result = subprocess.run(
        ["git", "ls-files"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        return
    for rel in result.stdout.splitlines():
        name = Path(rel).name
        if name == ".env" or (name.startswith(".env.") and name != ".env.example"):
            findings.append(f"Arquivo sensível rastreado pelo Git: {rel}")
        if rel.startswith("backups/") or rel.endswith((".sql.gz", ".dump")):
            findings.append(f"Backup rastreado pelo Git: {rel}")


def main() -> None:
    findings: list[str] = []
    check_git_tracked_sensitive_files(findings)
    local_secrets = load_local_secrets()

    for path in iter_candidate_files():
        rel = path.relative_to(ROOT)
        if path.suffix not in TEXT_EXTENSIONS:
            continue
        try:
            content = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue

        if GEMINI_KEY_RE.search(content):
            findings.append(f"Possível chave Gemini encontrada em {rel}")

        for match in REAL_BR_JID_RE.findall(content):
            if match not in ALLOWED_EXAMPLE_JIDS:
                findings.append(f"JID WhatsApp potencialmente real encontrado em {rel}")

        for secret_name, secret_val in local_secrets:
            if secret_val in content:
                findings.append(f"Valor de {secret_name} do .env local vazou em {rel}")

        if rel.parts and rel.parts[0] == "workflows" and path.suffix == ".json":
            try:
                wf = json.loads(content)
            except json.JSONDecodeError:
                findings.append(f"Workflow JSON inválido em {rel}")
                continue
            if wf.get("active") is True:
                findings.append(f"Workflow exportado está ativo (active=true) em {rel}")
            for node in wf.get("nodes", []):
                if isinstance(node, dict) and node.get("credentials"):
                    findings.append(f"Credencial embutida no nó {node.get('name')!r} em {rel}")

    if findings:
        print("FALHA na verificação de segredos e privacidade:", file=sys.stderr)
        for item in findings:
            print(f" - {item}", file=sys.stderr)
        sys.exit(1)

    print("OK: nenhum segredo, credencial, .env ou JID real encontrado nos arquivos versionáveis.")


if __name__ == "__main__":
    main()
