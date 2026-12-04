"""Compare n8n Header Auth credentials with the local CRM key without printing secrets."""

import json
import secrets
import sys

from compare_n8n_webhook_credential import read_env


def main() -> None:
    try:
        exported = json.load(sys.stdin)
    except json.JSONDecodeError:
        raise RuntimeError("A exportação de credenciais não retornou JSON válido") from None
    credentials = exported if isinstance(exported, list) else [exported]
    expected = read_env("INTEGRATION_KEY")
    candidates = [
        item for item in credentials
        if isinstance(item, dict)
        and item.get("type") == "httpHeaderAuth"
        and isinstance(item.get("data"), dict)
        and str(item["data"].get("name", "")).lower() == "x-integration-key"
    ]
    print("Credenciais Header Auth com X-Integration-Key:", len(candidates))
    for item in candidates:
        value = item["data"].get("value")
        matches = isinstance(value, str) and secrets.compare_digest(value, expected)
        print(f"{item.get('name', '(sem nome)')}: valor igual ao .env = {matches}")


if __name__ == "__main__":
    try:
        main()
    except (RuntimeError, FileNotFoundError) as error:
        print(f"ERRO: {error}", file=sys.stderr)
        sys.exit(1)
