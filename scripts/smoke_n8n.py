"""Test the authenticated n8n production webhook with fictional data."""

import json
import os
import sys
import uuid
from datetime import datetime, timezone
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
from urllib.parse import urlparse

from configure_evolution_webhook import read_env


def send(payload: dict, key: str) -> tuple[int, dict | str]:
    url = os.environ.get("LEADFLOW_N8N_WEBHOOK_URL", "http://localhost:5679/webhook/leadflow-message")
    parsed = urlparse(url)
    if parsed.scheme != "http" or parsed.hostname not in ("localhost", "127.0.0.1") or parsed.port != 5679:
        raise RuntimeError("URL de teste deve apontar para http://localhost:5679")
    request = Request(
        url,
        data=json.dumps(payload).encode(),
        headers={
            "Content-Type": "application/json",
            "X-LeadFlow-Webhook-Key": key,
        },
        method="POST",
    )
    try:
        with urlopen(request, timeout=20) as response:
            raw = response.read().decode()
            try:
                return response.status, json.loads(raw)
            except json.JSONDecodeError:
                return response.status, raw[:200]
    except HTTPError as error:
        return error.code, error.read().decode()[:200]


def main() -> None:
    key = read_env("EVOLUTION_WEBHOOK_KEY")
    if not key:
        raise RuntimeError("EVOLUTION_WEBHOOK_KEY vazia")
    suffix = uuid.uuid4().hex
    payload = {
        "event": "messages.upsert",
        "instance": "leadflow-teste",
        "data": {
            "key": {
                "id": f"smoke-n8n-{suffix}",
                "remoteJid": f"fictional-{suffix}@s.whatsapp.net",
                "fromMe": False,
            },
            "message": {"conversation": "Olá, gostaria de saber o preço"},
            "messageTimestamp": int(datetime.now(timezone.utc).timestamp()),
            "pushName": "Cliente fictício",
        },
    }
    print(f"Teste iniciado às {datetime.now().astimezone():%H:%M:%S}; ID: smoke-n8n-{suffix[:8]}", flush=True)
    first_status, first = send(payload, key)
    if os.environ.get("LEADFLOW_N8N_WEBHOOK_URL"):
        if first_status != 200 or not isinstance(first, dict) or first.get("created") is not True:
            if isinstance(first, dict):
                detail = f"campos={sorted(first.keys())}, created={first.get('created')!r}"
            else:
                detail = f"tipo_resposta={type(first).__name__}"
            raise RuntimeError(f"n8n teste respondeu HTTP {first_status}; {detail}; consulte os nós")
        print("OK: URL de teste do n8n autenticou e salvou a mensagem fictícia.")
        return
    second_status, second = send(payload, key)
    if first_status != 200 or second_status != 200:
        raise RuntimeError(f"n8n respondeu HTTP {first_status} e {second_status}; consulte Executions")
    if not isinstance(first, dict) or not isinstance(second, dict):
        raise RuntimeError(f"Resposta inesperada: {first!r} / {second!r}")
    if first.get("created") is not True or second.get("created") is not False:
        raise RuntimeError(f"Resposta inesperada: {first} / {second}")
    print("OK: n8n recebeu a mensagem fictícia, salvou no CRM e deduplicou a repetição.")


if __name__ == "__main__":
    try:
        main()
    except (RuntimeError, URLError, TimeoutError) as error:
        print(f"ERRO: {error}", file=sys.stderr)
        sys.exit(1)
