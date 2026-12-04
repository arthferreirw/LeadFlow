"""Identify which local key, if any, the n8n production webhook accepts."""

import json
import sys
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from configure_evolution_webhook import read_env


def probe(header_name: str | None, value: str | None) -> int:
    headers = {"Content-Type": "application/json"}
    if header_name and value:
        headers[header_name] = value
    request = Request(
        "http://localhost:5679/webhook/leadflow-message",
        data=json.dumps({"event": "invalid-auth-probe"}).encode(),
        headers=headers,
        method="POST",
    )
    try:
        with urlopen(request, timeout=10) as response:
            return response.status
    except HTTPError as error:
        return error.code


def main() -> None:
    candidates = [
        ("sem header", None, None),
        ("chave de webhook", "X-LeadFlow-Webhook-Key", read_env("EVOLUTION_WEBHOOK_KEY")),
        ("chave de integração no header de webhook", "X-LeadFlow-Webhook-Key", read_env("INTEGRATION_KEY")),
    ]
    for label, name, value in candidates:
        status = probe(name, value)
        print(f"{label}: HTTP {status}")
    print("HTTP 403 = autenticação recusada; outro código = passou pela autenticação.")


if __name__ == "__main__":
    try:
        main()
    except (RuntimeError, URLError, TimeoutError) as error:
        print(f"ERRO: {error}", file=sys.stderr)
        sys.exit(1)
