"""Configure the local Evolution instance to call the n8n production webhook."""

import json
import sys
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


def read_env(name: str) -> str:
    env_file = Path(__file__).resolve().parents[1] / ".env"
    if not env_file.exists():
        raise RuntimeError("Arquivo .env não encontrado")
    for line in env_file.read_text().splitlines():
        if line.startswith(f"{name}="):
            return line.partition("=")[2].strip().strip('"').strip("'")
    raise RuntimeError(f"{name} ausente em .env")


def main() -> None:
    api_key = read_env("EVOLUTION_API_KEY")
    webhook_key = read_env("EVOLUTION_WEBHOOK_KEY")
    if not api_key or not webhook_key:
        raise RuntimeError("As chaves da Evolution e do webhook não podem estar vazias")
    payload = {
        "webhook": {
            "enabled": True,
            "url": "http://n8n:5678/webhook/leadflow-message",
            "headers": {"X-LeadFlow-Webhook-Key": webhook_key},
            "byEvents": False,
            "base64": False,
            "events": ["MESSAGES_UPSERT"],
        }
    }
    request = Request(
        "http://localhost:8080/webhook/set/leadflow-teste",
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json", "apikey": api_key},
        method="POST",
    )
    try:
        with urlopen(request, timeout=15) as response:
            status = response.status
    except HTTPError as error:
        raise RuntimeError(f"Evolution retornou HTTP {error.code}; verifique o workflow e os logs") from None
    if status != 201:
        raise RuntimeError(f"Evolution respondeu HTTP {status}; esperado HTTP 201")
    print(f"Webhook configurado: HTTP {status}; evento MESSAGES_UPSERT → n8n.")


if __name__ == "__main__":
    try:
        main()
    except (RuntimeError, URLError, TimeoutError) as error:
        print(f"ERRO: {error}", file=sys.stderr)
        sys.exit(1)
