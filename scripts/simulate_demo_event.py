"""Simulate an end-to-end fictional message ingestion and rule-based analysis without external APIs."""

import argparse
import json
import os
import re
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


def read_integration_key() -> str:
    env_key = os.environ.get("INTEGRATION_KEY")
    if env_key:
        return env_key
    env_file = Path(__file__).resolve().parents[1] / ".env"
    if env_file.is_file():
        for line in env_file.read_text(encoding="utf-8").splitlines():
            if line.startswith("INTEGRATION_KEY="):
                return line.partition("=")[2].strip().strip('"').strip("'")
    raise RuntimeError("INTEGRATION_KEY não encontrada no ambiente nem em .env")


def classify_simulated(text: str) -> tuple[str, str, str, str]:
    normalized = text.lower()
    if re.search(r"\b(n[aã]o tenho interesse|sem interesse|n[aã]o quero)\b", normalized):
        return (
            "sem_interesse",
            "frio",
            "A última mensagem expressa desinteresse.",
            "Registrar o desinteresse e não insistir.",
        )
    if re.search(r"\b(agendar|agendamento|marcar hor[aá]rio|reservar)\b", normalized):
        return (
            "agendamento",
            "quente",
            "A última mensagem menciona agendamento.",
            "Confirmar data, horário e disponibilidade.",
        )
    if re.search(r"\b(pre[cç]o|valor|quanto custa|or[cç]amento)\b", normalized):
        return (
            "pedido_de_preco",
            "morno",
            "A última mensagem pergunta sobre preço ou orçamento.",
            "Esclarecer o serviço ou produto e informar o preço.",
        )
    if re.search(r"\b(comprar|quero|tenho interesse|gostaria)\b", normalized):
        return (
            "interesse_no_produto",
            "morno",
            "A última mensagem indica interesse.",
            "Perguntar o que o cliente procura.",
        )
    return (
        "indefinida",
        "indefinido",
        "Nenhuma regra determinística foi acionada.",
        "Revisar a conversa antes de responder.",
    )


def api_call(
    base: str,
    path: str,
    key: str,
    *,
    method: str = "GET",
    payload: dict | None = None,
    job_token: str | None = None,
) -> tuple[int, dict | None]:
    headers = {"X-Integration-Key": key}
    if job_token:
        headers["X-Job-Token"] = job_token
    data = None
    if payload is not None:
        headers["Content-Type"] = "application/json"
        data = json.dumps(payload).encode("utf-8")
    req = Request(f"{base.rstrip('/')}{path}", data=data, headers=headers, method=method)
    try:
        with urlopen(req, timeout=10) as resp:
            return resp.status, json.load(resp)
    except HTTPError as err:
        return err.code, json.loads(err.read().decode("utf-8") or "{}")


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Simula entrada + análise sem WhatsApp ou IA externos.")
    parser.add_argument("--base-url", default="http://127.0.0.1:8000", help="URL base da API LeadFlow.")
    parser.add_argument("--name", default="Visitante Demo", help="Nome fictício do cliente.")
    parser.add_argument(
        "--text",
        default="Olá! Gostaria de agendar banho e tosa completa para sábado.",
        help="Texto fictício da mensagem.",
    )
    args = parser.parse_args(argv)

    key = read_integration_key()
    suffix = uuid.uuid4().hex[:8]
    jid = f"demo-sim-{suffix}@s.whatsapp.net"

    status, ingested = api_call(
        args.base_url,
        "/internal/messages",
        key,
        method="POST",
        payload={
            "instance_id": "demo",
            "external_contact_id": jid,
            "external_conversation_id": jid,
            "external_message_id": f"demo-sim-msg-{suffix}",
            "display_name": args.name,
            "text": args.text,
            "provider_timestamp": datetime.now(timezone.utc).isoformat(),
        },
    )
    if status != 201 or not ingested or not ingested.get("created"):
        raise RuntimeError(f"Falha ao ingerir mensagem demo: HTTP {status} {ingested}")

    conv_id = ingested["conversation_id"]
    msg_id = ingested["message_id"]

    claim_status, job = api_call(
        args.base_url, f"/internal/jobs/claim?conversation_id={conv_id}", key, method="POST"
    )
    if claim_status != 200 or not job:
        raise RuntimeError(f"Falha ao reservar job demo: HTTP {claim_status} {job}")

    intent, temperature, rationale, next_step = classify_simulated(args.text)
    comp_status, completed = api_call(
        args.base_url,
        f"/internal/jobs/{job['id']}/complete",
        key,
        method="POST",
        payload={
            "token": job["token"],
            "intent": intent,
            "temperature": temperature,
            "rationale": rationale,
            "summary": f"[SIMULADO] {args.text[:200]}",
            "next_step": next_step,
            "evidence_message_ids": [msg_id],
            "model_name": "leadflow-rule-simulator",
            "prompt_version": "sim-v1",
        },
    )
    if comp_status != 201:
        raise RuntimeError(f"Falha ao concluir análise simulada: HTTP {comp_status} {completed}")

    print(
        f"OK [SIMULADO]: conversa #{conv_id} criada e analisada "
        f"(intent={intent}, temperature={temperature}, analysis_id={completed.get('analysis_id')})."
    )


if __name__ == "__main__":
    try:
        main()
    except (RuntimeError, URLError, TimeoutError) as error:
        print(f"ERRO: {error}", file=sys.stderr)
        sys.exit(1)
