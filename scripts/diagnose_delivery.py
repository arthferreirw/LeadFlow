"""Check local Evolution webhook and n8n route without printing secrets or messages."""

import json
import sys
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from configure_evolution_webhook import read_env


def main() -> None:
    api_key = read_env("EVOLUTION_API_KEY")
    request = Request(
        "http://localhost:8080/webhook/find/leadflow-teste",
        headers={"apikey": api_key},
    )
    try:
        with urlopen(request, timeout=10) as response:
            data = json.load(response)
    except HTTPError as error:
        raise RuntimeError(f"Consulta do webhook na Evolution: HTTP {error.code}") from None
    webhook = data.get("webhook", data)
    headers = webhook.get("headers") or {}
    print("Evolution webhook ativo:", webhook.get("enabled"))
    print("Evolution destino:", webhook.get("url"))
    print("Evolution eventos:", webhook.get("events"))
    print("Evolution header de autenticação presente:",
          any(name.lower() == "x-leadflow-webhook-key" for name in headers))

    probe = Request(
        "http://localhost:5679/webhook/leadflow-message",
        data=b"{}",
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urlopen(probe, timeout=10) as response:
            print("n8n webhook sem chave: HTTP", response.status)
    except HTTPError as error:
        print("n8n webhook sem chave: HTTP", error.code)


if __name__ == "__main__":
    try:
        main()
    except (RuntimeError, URLError, TimeoutError) as error:
        print(f"ERRO: {error}", file=sys.stderr)
        sys.exit(1)
