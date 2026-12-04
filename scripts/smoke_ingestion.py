"""Verify the local ingestion path without printing the integration secret."""

import json
import os
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


def local_key() -> str:
    if key := os.environ.get("INTEGRATION_KEY"):
        return key
    env_file = Path(__file__).resolve().parents[1] / ".env"
    if not env_file.exists():
        raise RuntimeError("Arquivo .env ausente; configure INTEGRATION_KEY")
    for line in env_file.read_text().splitlines():
        if line.startswith("INTEGRATION_KEY="):
            return line.partition("=")[2].strip().strip('"').strip("'")
    raise RuntimeError("INTEGRATION_KEY ausente em .env")


def post(url: str, payload: dict, key: str) -> tuple[int, dict]:
    request = Request(
        url,
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json", "X-Integration-Key": key},
        method="POST",
    )
    try:
        with urlopen(request, timeout=5) as response:
            return response.status, json.load(response)
    except HTTPError as error:
        return error.code, json.load(error)


def jobs(url: str, conversation_id: int, key: str) -> list[dict]:
    request = Request(
        f"{url}/internal/conversations/{conversation_id}/jobs",
        headers={"X-Integration-Key": key},
    )
    with urlopen(request, timeout=5) as response:
        return json.load(response)


def claim(url: str, conversation_id: int, key: str) -> dict | None:
    request = Request(
        f"{url}/internal/jobs/claim?conversation_id={conversation_id}",
        data=b"",
        headers={"X-Integration-Key": key},
        method="POST",
    )
    with urlopen(request, timeout=5) as response:
        return json.load(response)


def resolve(url: str, job_id: int, token: str, key: str) -> int:
    request = Request(
        f"{url}/internal/jobs/{job_id}/resolve",
        data=json.dumps({"token": token, "outcome": "failed"}).encode(),
        headers={"Content-Type": "application/json", "X-Integration-Key": key},
        method="POST",
    )
    try:
        with urlopen(request, timeout=5) as response:
            return response.status
    except HTTPError as error:
        return error.code


def main() -> None:
    key = local_key()
    if not key:
        raise RuntimeError("INTEGRATION_KEY vazia")
    suffix = uuid.uuid4().hex
    url = os.environ.get("LEADFLOW_API_URL", "http://localhost:8000").rstrip("/")
    payload = {
        "instance_id": "smoke-test",
        "external_contact_id": f"contact-{suffix}",
        "external_conversation_id": f"conversation-{suffix}",
        "external_message_id": f"message-{suffix}",
        "display_name": "Cliente fictício",
        "text": "Gostaria de saber o preço",
        "provider_timestamp": datetime.now(timezone.utc).isoformat(),
    }
    first_status, first = post(f"{url}/internal/messages", payload, key)
    second_status, second = post(f"{url}/internal/messages", payload, key)
    ids = ("lead_id", "conversation_id", "message_id")
    if (
        first_status != 201
        or second_status != 201
        or first.get("created") is not True
        or second.get("created") is not False
        or any(first.get(field) != second.get(field) for field in ids)
    ):
        raise RuntimeError(
            f"Falha na idempotência: primeiro={first_status}/{first}, "
            f"segundo={second_status}/{second}"
        )
    unauthorized_status, _ = post(f"{url}/internal/messages", payload, "invalid-key")
    if unauthorized_status != 401:
        raise RuntimeError(f"Credencial inválida recebeu HTTP {unauthorized_status}")
    created_jobs = jobs(url, first["conversation_id"], key)
    if len(created_jobs) != 1 or created_jobs[0]["conversation_revision"] != 1 or created_jobs[0]["status"] != "pending":
        raise RuntimeError(f"Esperava um job pendente para a mensagem: {created_jobs}")
    claimed = claim(url, first["conversation_id"], key)
    if not claimed or claimed["id"] != created_jobs[0]["id"] or claimed["attempts"] != 1:
        raise RuntimeError(f"Reserva incorreta: {claimed}")
    if claim(url, first["conversation_id"], key) is not None:
        raise RuntimeError("Job foi reservado duas vezes ao mesmo tempo")
    if resolve(url, claimed["id"], "invalid-token-long-enough", key) != 409:
        raise RuntimeError("Token inválido conseguiu resolver job")
    if resolve(url, claimed["id"], claimed["token"], key) != 200:
        raise RuntimeError("Token válido não conseguiu resolver job")
    if claim(url, first["conversation_id"], key) is not None:
        raise RuntimeError("Job encerrado voltou à fila")
    print("OK: mensagem e job únicos; reserva exclusiva; token inválido recusado; job encerrado.")
    print(f"Lead {first['lead_id']}, conversa {first['conversation_id']}, mensagem {first['message_id']}")


if __name__ == "__main__":
    try:
        main()
    except (RuntimeError, URLError, TimeoutError) as error:
        print(f"ERRO: {error}", file=sys.stderr)
        sys.exit(1)
