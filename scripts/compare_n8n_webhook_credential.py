"""Compare decrypted n8n Header Auth values locally without printing secrets."""

import json
import sys
from pathlib import Path


def read_env(name: str) -> str:
    env_file = Path(__file__).resolve().parents[1] / ".env"
    for line in env_file.read_text().splitlines():
        if line.startswith(f"{name}="):
            return line.partition("=")[2].strip().strip('"').strip("'")
    raise RuntimeError(f"{name} ausente em .env")


def main() -> None:
    try:
        exported = json.load(sys.stdin)
    except json.JSONDecodeError:
        raise RuntimeError("A exportação de credenciais não retornou JSON válido") from None
    credentials = exported if isinstance(exported, list) else [exported]
    expected_value = read_env("EVOLUTION_WEBHOOK_KEY")
    matches = [
        item for item in credentials
        if isinstance(item, dict)
        and item.get("type") == "httpHeaderAuth"
        and item.get("name") == "X-LeadFlow-Webhook-Key"
    ]
    if not matches:
        raise RuntimeError("Credencial Header Auth chamada X-LeadFlow-Webhook-Key não encontrada")
    for item in matches:
        data = item.get("data") or {}
        if not isinstance(data, dict):
            raise RuntimeError("Formato da credencial diferente do esperado")
        header_ok = data.get("name", "").lower() == "x-leadflow-webhook-key"
        value_ok = data.get("value") == expected_value
        print("Nome interno do header confere:", header_ok)
        print("Valor confere com EVOLUTION_WEBHOOK_KEY:", value_ok)


if __name__ == "__main__":
    try:
        main()
    except (RuntimeError, FileNotFoundError) as error:
        print(f"ERRO: {error}", file=sys.stderr)
        sys.exit(1)
