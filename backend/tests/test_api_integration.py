"""Integration tests for ingestion, analysis jobs, ops endpoints, CRM auth and retention."""

import base64
import uuid
from datetime import datetime, timezone

from app.retention import purge_leads

AUTH_HEADER = {"X-Integration-Key": "test-integration-key-1234567890"}


def _basic_auth(user: str, password: str) -> dict[str, str]:
    token = base64.b64encode(f"{user}:{password}".encode("utf-8")).decode("ascii")
    return {"Authorization": f"Basic {token}"}


def _sample_message(suffix: str, *, instance: str = "pytest-inst") -> dict:
    return {
        "instance_id": instance,
        "external_contact_id": f"contact-{suffix}@s.whatsapp.net",
        "external_conversation_id": f"contact-{suffix}@s.whatsapp.net",
        "external_message_id": f"msg-{suffix}",
        "display_name": "Cliente Teste",
        "text": "Quanto custa o banho?",
        "provider_timestamp": datetime.now(timezone.utc).isoformat(),
    }


def test_ingestion_deduplication_and_auth(client) -> None:
    suffix = uuid.uuid4().hex[:8]
    payload = _sample_message(suffix)

    unauth = client.post("/internal/messages", json=payload)
    assert unauth.status_code == 401

    first = client.post("/internal/messages", json=payload, headers=AUTH_HEADER)
    assert first.status_code == 201
    assert first.headers.get("X-Request-ID")
    body1 = first.json()
    assert body1["created"] is True

    second = client.post("/internal/messages", json=payload, headers=AUTH_HEADER)
    assert second.status_code == 201
    body2 = second.json()
    assert body2["created"] is False
    assert body2["message_id"] == body1["message_id"]


def test_analysis_job_lifecycle_and_reprocess_rate_limit(client) -> None:
    suffix = uuid.uuid4().hex[:8]
    ingested = client.post(
        "/internal/messages", json=_sample_message(suffix), headers=AUTH_HEADER
    ).json()
    conv_id = ingested["conversation_id"]
    msg_id = ingested["message_id"]

    # Rate limit: job pendente já existe -> 409
    reproc_blocked = client.post(f"/internal/conversations/{conv_id}/reprocess", headers=AUTH_HEADER)
    assert reproc_blocked.status_code == 409

    # Claim exclusivo
    claimed = client.post(
        f"/internal/jobs/claim?conversation_id={conv_id}", headers=AUTH_HEADER
    )
    assert claimed.status_code == 200
    job = claimed.json()
    assert job is not None
    assert client.post(f"/internal/jobs/claim?conversation_id={conv_id}", headers=AUTH_HEADER).json() is None

    # Evidência inválida -> 422
    bad = {
        "token": job["token"],
        "intent": "pedido_de_preco",
        "temperature": "morno",
        "rationale": "Perguntou preço.",
        "summary": "Pedido de preço.",
        "next_step": "Informar tabela.",
        "evidence_message_ids": [-999],
        "model_name": "pytest-sim",
        "prompt_version": "test-v1",
    }
    assert client.post(f"/internal/jobs/{job['id']}/complete", json=bad, headers=AUTH_HEADER).status_code == 422

    # Conclusão válida -> 201 e repetição -> 409
    good = dict(bad, evidence_message_ids=[msg_id])
    done = client.post(f"/internal/jobs/{job['id']}/complete", json=good, headers=AUTH_HEADER)
    assert done.status_code == 201
    assert done.json()["status"] == "completed"
    assert client.post(f"/internal/jobs/{job['id']}/complete", json=good, headers=AUTH_HEADER).status_code == 409


def test_ops_summary_crm_auth_and_retention(client, test_database_url: str) -> None:
    # /internal/ops/summary exige chave e não vaza textos/JIDs
    assert client.get("/internal/ops/summary").status_code == 401
    ops = client.get("/internal/ops/summary", headers=AUTH_HEADER)
    assert ops.status_code == 200
    data = ops.json()
    assert {"total_leads", "open_handoffs", "analysis_jobs", "reply_jobs"} <= set(data.keys())

    # /crm exige HTTP Basic
    assert client.get("/crm").status_code == 401
    crm_ok = client.get("/crm", headers=_basic_auth("admin", "test-crm-pass-123456"))
    assert crm_ok.status_code == 200

    # Retenção por prefixo de instância (dry-run e apply)
    suffix = uuid.uuid4().hex[:8]
    prefix = f"ret-{suffix}"
    client.post("/internal/messages", json=_sample_message(suffix, instance=prefix), headers=AUTH_HEADER)

    dry = purge_leads(test_database_url, instance_prefix=prefix, apply=False)
    assert dry["dry_run"] is True
    assert dry["matched_leads"] == 1
    assert dry["deleted_leads"] == 0

    applied = purge_leads(test_database_url, instance_prefix=prefix, apply=True)
    assert applied["dry_run"] is False
    assert applied["deleted_leads"] == 1
