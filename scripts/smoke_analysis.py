"""Exercise a simulated analysis without calling an AI provider."""

import json
import sys
import uuid
from datetime import datetime, timezone
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from smoke_ingestion import claim, local_key, post


def request_json(url: str, key: str, token: str, payload: dict | None = None) -> tuple[int, dict]:
    headers = {"X-Integration-Key": key, "X-Job-Token": token}
    if payload is not None:
        headers["Content-Type"] = "application/json"
    request = Request(
        url,
        data=json.dumps(payload).encode() if payload is not None else None,
        headers=headers,
        method="POST" if payload is not None else "GET",
    )
    try:
        with urlopen(request, timeout=5) as response:
            return response.status, json.load(response)
    except HTTPError as error:
        return error.code, json.load(error)


def main() -> None:
    key = local_key()
    suffix = uuid.uuid4().hex
    base = "http://localhost:8000"
    message = {
        "instance_id": "smoke-analysis", "external_contact_id": f"contact-{suffix}",
        "external_conversation_id": f"conversation-{suffix}",
        "external_message_id": f"message-{suffix}",
        "display_name": "Cliente fictício", "text": "Quanto custa o serviço?",
        "provider_timestamp": datetime.now(timezone.utc).isoformat(),
    }
    status, ingested = post(f"{base}/internal/messages", message, key)
    if status != 201 or ingested.get("created") is not True:
        raise RuntimeError(f"Mensagem não criada: {status} {ingested}")
    job = claim(base, ingested["conversation_id"], key)
    if not job:
        raise RuntimeError("Job não reservado")
    context_status, context = request_json(f"{base}/internal/jobs/{job['id']}/context", key, job["token"])
    if context_status != 200 or [m["id"] for m in context["messages"]] != [ingested["message_id"]]:
        raise RuntimeError(f"Contexto incorreto: {context_status} {context}")
    result = {
        "token": job["token"], "intent": "pedido_de_preco", "temperature": "morno",
        "rationale": "O cliente perguntou o preço.", "summary": "Cliente pediu preço do serviço.",
        "next_step": "Esclarecer qual serviço deseja.",
        "evidence_message_ids": [ingested["message_id"]],
        "model_name": "smoke-simulator", "prompt_version": "smoke-v1",
    }
    invalid = dict(result, evidence_message_ids=[-1])
    invalid_status, _ = request_json(f"{base}/internal/jobs/{job['id']}/complete", key, job["token"], invalid)
    if invalid_status != 422:
        raise RuntimeError(f"Evidência inválida recebeu HTTP {invalid_status}")
    complete_status, completed = request_json(f"{base}/internal/jobs/{job['id']}/complete", key, job["token"], result)
    if complete_status != 201 or completed.get("status") != "completed":
        raise RuntimeError(f"Conclusão falhou: {complete_status} {completed}")
    duplicate_status, _ = request_json(f"{base}/internal/jobs/{job['id']}/complete", key, job["token"], result)
    if duplicate_status != 409:
        raise RuntimeError(f"Conclusão repetida recebeu HTTP {duplicate_status}")
    print("OK: contexto correto; evidência inválida recusada; análise salva; repetição recusada.")


if __name__ == "__main__":
    try:
        main()
    except (RuntimeError, URLError, TimeoutError) as error:
        print(f"ERRO: {error}", file=sys.stderr)
        sys.exit(1)
