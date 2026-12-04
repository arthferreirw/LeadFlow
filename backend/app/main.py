import os
import secrets
import hashlib
import time
import uuid
from datetime import datetime

import psycopg
from fastapi import FastAPI, Header, HTTPException, Query, Request
from pydantic import BaseModel, Field
from typing import Literal

from .analysis import process_one_analysis
from .crm import router as crm_router
from .logging_utils import log_event, request_id_var
from .replies import process_one_reply

app = FastAPI(title="LeadFlow API", version="0.1.0")
app.include_router(crm_router)


@app.middleware("http")
async def correlation_middleware(request: Request, call_next):
    incoming_id = request.headers.get("X-Request-ID", "").strip()
    req_id = incoming_id[:64] if incoming_id else uuid.uuid4().hex[:12]
    token = request_id_var.set(req_id)
    started = time.monotonic()
    try:
        response = await call_next(request)
        duration_ms = int((time.monotonic() - started) * 1000)
        response.headers["X-Request-ID"] = req_id
        if request.url.path != "/health/live":
            log_event(
                "http_request",
                method=request.method,
                path=request.url.path,
                status_code=response.status_code,
                duration_ms=duration_ms,
            )
        return response
    finally:
        request_id_var.reset(token)


class IncomingMessage(BaseModel):
    instance_id: str = Field(min_length=1, max_length=100)
    external_contact_id: str = Field(min_length=1, max_length=200)
    external_conversation_id: str = Field(min_length=1, max_length=200)
    external_message_id: str = Field(min_length=1, max_length=200)
    display_name: str | None = Field(default=None, max_length=200)
    text: str = Field(min_length=1, max_length=10000)
    provider_timestamp: datetime


class JobResolution(BaseModel):
    token: str = Field(min_length=20)
    outcome: str = Field(pattern="^(retry_wait|failed)$")


class AnalysisResult(BaseModel):
    token: str = Field(min_length=20)
    intent: Literal["pedido_de_preco", "interesse_no_produto", "agendamento", "duvida", "suporte", "sem_interesse", "indefinida"]
    temperature: Literal["frio", "morno", "quente", "indefinido"]
    rationale: str = Field(min_length=1, max_length=1000)
    summary: str = Field(min_length=1, max_length=1500)
    next_step: str = Field(min_length=1, max_length=500)
    evidence_message_ids: list[int] = Field(default_factory=list, max_length=30)
    model_name: str = Field(min_length=1, max_length=100)
    prompt_version: str = Field(min_length=1, max_length=50)


def require_integration_key(provided: str | None) -> None:
    expected = os.environ.get("INTEGRATION_KEY")
    if not expected or not provided or not secrets.compare_digest(provided, expected):
        raise HTTPException(status_code=401, detail="Unauthorized")


@app.post("/internal/analysis/process-one")
def process_analysis(x_integration_key: str | None = Header(default=None)) -> dict[str, str | int]:
    require_integration_key(x_integration_key)
    try:
        result = process_one_analysis()
        if result["status"] == "configuration_missing":
            raise HTTPException(status_code=503, detail="Analysis provider not configured")
        return result
    except psycopg.Error:
        raise HTTPException(status_code=503, detail="Database unavailable") from None


@app.get("/internal/analysis/jobs")
def list_analysis_jobs(x_integration_key: str | None = Header(default=None)) -> list[dict[str, str | int | None]]:
    require_integration_key(x_integration_key)
    try:
        with psycopg.connect(os.environ["DATABASE_URL"], connect_timeout=2) as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    """SELECT id, conversation_id, conversation_revision, status, attempts,
                              last_error_code FROM analysis_jobs ORDER BY id DESC LIMIT 20"""
                )
                return [
                    {"id": row[0], "conversation_id": row[1], "conversation_revision": row[2],
                     "status": row[3], "attempts": row[4], "last_error_code": row[5]}
                    for row in cursor.fetchall()
                ]
    except psycopg.Error:
        raise HTTPException(status_code=503, detail="Database unavailable") from None


@app.post("/internal/replies/process-one")
def process_reply(x_integration_key: str | None = Header(default=None)) -> dict[str, str | int]:
    require_integration_key(x_integration_key)
    try:
        result = process_one_reply()
        if result["status"] == "configuration_missing":
            raise HTTPException(status_code=503, detail="Reply provider not configured")
        return result
    except psycopg.Error:
        raise HTTPException(status_code=503, detail="Database unavailable") from None


@app.get("/internal/replies/jobs")
def list_reply_jobs(x_integration_key: str | None = Header(default=None)) -> list[dict[str, str | int | None]]:
    require_integration_key(x_integration_key)
    try:
        with psycopg.connect(os.environ["DATABASE_URL"], connect_timeout=2) as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    """SELECT id, conversation_id, conversation_revision, status, attempts,
                              last_error_code FROM reply_jobs ORDER BY id DESC LIMIT 20"""
                )
                return [
                    {"id": row[0], "conversation_id": row[1], "conversation_revision": row[2],
                     "status": row[3], "attempts": row[4], "last_error_code": row[5]}
                    for row in cursor.fetchall()
                ]
    except psycopg.Error:
        raise HTTPException(status_code=503, detail="Database unavailable") from None


@app.get("/health/live")
def liveness() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/health/ready")
def readiness() -> dict[str, str]:
    database_url = os.environ.get("DATABASE_URL")
    if not database_url:
        raise HTTPException(status_code=503, detail="Database not configured")
    try:
        with psycopg.connect(database_url, connect_timeout=2) as connection:
            connection.execute("SELECT 1")
    except psycopg.Error:
        raise HTTPException(status_code=503, detail="Database unavailable") from None
    return {"status": "ok"}


@app.post("/internal/messages", status_code=201)
def ingest_message(
    message: IncomingMessage, x_integration_key: str | None = Header(default=None)
) -> dict[str, int | bool]:
    require_integration_key(x_integration_key)
    if message.provider_timestamp.tzinfo is None:
        raise HTTPException(status_code=422, detail="provider_timestamp must include timezone")
    database_url = os.environ["DATABASE_URL"]
    try:
        with psycopg.connect(database_url) as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    """INSERT INTO leads (instance_id, external_contact_id, display_name)
                       VALUES (%s, %s, %s)
                       ON CONFLICT (instance_id, external_contact_id)
                       DO UPDATE SET display_name = COALESCE(leads.display_name, EXCLUDED.display_name)
                       RETURNING id""",
                    (message.instance_id, message.external_contact_id, message.display_name),
                )
                lead_id = cursor.fetchone()[0]
                cursor.execute(
                    """INSERT INTO conversations
                       (lead_id, instance_id, external_conversation_id)
                       VALUES (%s, %s, %s)
                       ON CONFLICT (instance_id, external_conversation_id)
                       DO UPDATE SET external_conversation_id = EXCLUDED.external_conversation_id
                       WHERE conversations.lead_id = EXCLUDED.lead_id
                       RETURNING id""",
                    (lead_id, message.instance_id, message.external_conversation_id),
                )
                row = cursor.fetchone()
                if row is None:
                    raise HTTPException(status_code=409, detail="Conversation belongs to another lead")
                conversation_id = row[0]
                cursor.execute(
                    """INSERT INTO messages
                       (conversation_id, instance_id, external_conversation_id,
                        external_message_id, direction, text, provider_timestamp)
                       VALUES (%s, %s, %s, %s, 'inbound', %s, %s)
                       ON CONFLICT (instance_id, external_conversation_id, external_message_id)
                       DO NOTHING RETURNING id""",
                    (conversation_id, message.instance_id, message.external_conversation_id,
                     message.external_message_id, message.text, message.provider_timestamp),
                )
                inserted = cursor.fetchone()
                if inserted is None:
                    cursor.execute(
                        """SELECT id FROM messages WHERE instance_id = %s
                           AND external_conversation_id = %s AND external_message_id = %s""",
                        (message.instance_id, message.external_conversation_id,
                         message.external_message_id),
                    )
                    message_id = cursor.fetchone()[0]
                else:
                    message_id = inserted[0]
                    cursor.execute(
                        "UPDATE conversations SET revision = revision + 1 WHERE id = %s RETURNING revision",
                        (conversation_id,),
                    )
                    revision = cursor.fetchone()[0]
                    cursor.execute(
                        """INSERT INTO analysis_jobs (conversation_id, conversation_revision)
                           VALUES (%s, %s)""",
                        (conversation_id, revision),
                    )
                    cursor.execute(
                        "UPDATE leads SET updated_at = now() WHERE id = %s", (lead_id,)
                    )
                    allowed_jids = {
                        jid.strip() for jid in os.environ.get("AUTO_REPLY_ALLOWED_JIDS", "").split(",")
                        if jid.strip()
                    }
                    if os.environ.get("AUTO_REPLY_ENABLED") == "true" and (
                        not allowed_jids or message.external_conversation_id in allowed_jids
                    ):
                        cursor.execute(
                            """INSERT INTO reply_jobs
                               (conversation_id, inbound_message_id, conversation_revision)
                               VALUES (%s, %s, %s)""",
                            (conversation_id, message_id, revision),
                        )
        log_event(
            "message_ingested",
            lead_id=lead_id,
            conversation_id=conversation_id,
            message_id=message_id,
            created=inserted is not None,
        )
        return {"lead_id": lead_id, "conversation_id": conversation_id,
                "message_id": message_id, "created": inserted is not None}
    except psycopg.Error:
        raise HTTPException(status_code=503, detail="Database unavailable") from None


@app.get("/internal/conversations/{conversation_id}/jobs")
def list_conversation_jobs(
    conversation_id: int, x_integration_key: str | None = Header(default=None)
) -> list[dict[str, int | str]]:
    require_integration_key(x_integration_key)
    try:
        with psycopg.connect(os.environ["DATABASE_URL"], connect_timeout=2) as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    """SELECT id, conversation_revision, status FROM analysis_jobs
                       WHERE conversation_id = %s ORDER BY conversation_revision""",
                    (conversation_id,),
                )
                return [
                    {"id": row[0], "conversation_revision": row[1], "status": row[2]}
                    for row in cursor.fetchall()
                ]
    except psycopg.Error:
        raise HTTPException(status_code=503, detail="Database unavailable") from None


@app.post("/internal/jobs/claim")
def claim_job(
    x_integration_key: str | None = Header(default=None),
    conversation_id: int | None = Query(default=None, gt=0),
) -> dict[str, int | str] | None:
    require_integration_key(x_integration_key)
    token = secrets.token_urlsafe(32)
    token_hash = hashlib.sha256(token.encode()).hexdigest()
    try:
        with psycopg.connect(os.environ["DATABASE_URL"], connect_timeout=2) as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    """SELECT id FROM analysis_jobs
                       WHERE (%s::bigint IS NULL OR conversation_id = %s)
                         AND ((status IN ('pending', 'retry_wait') AND next_attempt_at <= now())
                          OR (status = 'processing' AND lease_expires_at < now()))
                       ORDER BY next_attempt_at, id
                       LIMIT 1 FOR UPDATE SKIP LOCKED""",
                    (conversation_id, conversation_id),
                )
                row = cursor.fetchone()
                if row is None:
                    return None
                cursor.execute(
                    """UPDATE analysis_jobs
                       SET status = 'processing', attempts = attempts + 1,
                           claim_token_hash = %s, lease_expires_at = now() + interval '5 minutes',
                           updated_at = now()
                       WHERE id = %s RETURNING conversation_id, conversation_revision, attempts""",
                    (token_hash, row[0]),
                )
                conversation_id, revision, attempts = cursor.fetchone()
                return {"id": row[0], "conversation_id": conversation_id,
                        "conversation_revision": revision, "attempts": attempts, "token": token}
    except psycopg.Error:
        raise HTTPException(status_code=503, detail="Database unavailable") from None


@app.post("/internal/jobs/{job_id}/resolve")
def resolve_job(
    job_id: int, resolution: JobResolution,
    x_integration_key: str | None = Header(default=None),
) -> dict[str, str]:
    require_integration_key(x_integration_key)
    token_hash = hashlib.sha256(resolution.token.encode()).hexdigest()
    try:
        with psycopg.connect(os.environ["DATABASE_URL"], connect_timeout=2) as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    """UPDATE analysis_jobs
                       SET status = %s, claim_token_hash = NULL, lease_expires_at = NULL,
                           next_attempt_at = CASE WHEN %s = 'retry_wait'
                               THEN now() + interval '1 minute' ELSE next_attempt_at END,
                           updated_at = now()
                       WHERE id = %s AND status = 'processing'
                         AND claim_token_hash = %s AND lease_expires_at > now()
                       RETURNING id""",
                    (resolution.outcome, resolution.outcome, job_id, token_hash),
                )
                if cursor.fetchone() is None:
                    raise HTTPException(status_code=409, detail="Job claim is no longer valid")
        return {"status": resolution.outcome}
    except psycopg.Error:
        raise HTTPException(status_code=503, detail="Database unavailable") from None


@app.get("/internal/jobs/{job_id}/context")
def job_context(
    job_id: int, x_job_token: str | None = Header(default=None),
    x_integration_key: str | None = Header(default=None),
) -> dict:
    require_integration_key(x_integration_key)
    if not x_job_token or len(x_job_token) < 20:
        raise HTTPException(status_code=409, detail="Job claim is no longer valid")
    token_hash = hashlib.sha256(x_job_token.encode()).hexdigest()
    try:
        with psycopg.connect(os.environ["DATABASE_URL"], connect_timeout=2) as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    """SELECT j.conversation_id, j.conversation_revision
                       FROM analysis_jobs j JOIN conversations c ON c.id = j.conversation_id
                       WHERE j.id = %s AND j.status = 'processing'
                         AND j.conversation_revision = c.revision
                         AND j.claim_token_hash = %s AND j.lease_expires_at > now()""",
                    (job_id, token_hash),
                )
                job = cursor.fetchone()
                if job is None:
                    raise HTTPException(status_code=409, detail="Job claim is no longer valid")
                cursor.execute(
                    """SELECT id, text, provider_timestamp FROM messages
                       WHERE conversation_id = %s AND direction = 'inbound'
                       ORDER BY provider_timestamp DESC, id DESC LIMIT 30""",
                    (job[0],),
                )
                messages = cursor.fetchall()
                return {
                    "conversation_id": job[0], "conversation_revision": job[1],
                    "messages": [
                        {"id": row[0], "text": row[1], "provider_timestamp": row[2].isoformat()}
                        for row in reversed(messages)
                    ],
                }
    except psycopg.Error:
        raise HTTPException(status_code=503, detail="Database unavailable") from None


@app.post("/internal/jobs/{job_id}/complete", status_code=201)
def complete_job(
    job_id: int, result: AnalysisResult,
    x_integration_key: str | None = Header(default=None),
) -> dict[str, int | str]:
    require_integration_key(x_integration_key)
    token_hash = hashlib.sha256(result.token.encode()).hexdigest()
    try:
        with psycopg.connect(os.environ["DATABASE_URL"], connect_timeout=2) as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    """SELECT j.conversation_id, j.conversation_revision, c.revision
                       FROM analysis_jobs j JOIN conversations c ON c.id = j.conversation_id
                       WHERE j.id = %s AND j.status = 'processing'
                         AND j.claim_token_hash = %s AND j.lease_expires_at > now()
                       FOR UPDATE OF j, c""",
                    (job_id, token_hash),
                )
                job = cursor.fetchone()
                if job is None:
                    raise HTTPException(status_code=409, detail="Job claim is no longer valid")
                conversation_id, job_revision, current_revision = job
                if job_revision != current_revision:
                    cursor.execute(
                        """UPDATE analysis_jobs SET status = 'superseded',
                           claim_token_hash = NULL, lease_expires_at = NULL, updated_at = now()
                           WHERE id = %s""", (job_id,),
                    )
                    return {"status": "superseded", "conversation_revision": job_revision}
                evidence = list(dict.fromkeys(result.evidence_message_ids))
                if evidence:
                    cursor.execute(
                        """SELECT id FROM (
                               SELECT id FROM messages
                               WHERE conversation_id = %s AND direction = 'inbound'
                               ORDER BY provider_timestamp DESC, id DESC LIMIT 30
                           ) AS context_messages WHERE id = ANY(%s)""",
                        (conversation_id, evidence),
                    )
                    found = {row[0] for row in cursor.fetchall()}
                    if found != set(evidence):
                        raise HTTPException(status_code=422, detail="Evidence references unknown messages")
                cursor.execute(
                    """INSERT INTO lead_analyses
                       (job_id, conversation_id, conversation_revision, intent, temperature,
                        rationale, summary, next_step, evidence_message_ids, model_name, prompt_version)
                       VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                       RETURNING id""",
                    (job_id, conversation_id, job_revision, result.intent, result.temperature,
                     result.rationale, result.summary, result.next_step, evidence,
                     result.model_name, result.prompt_version),
                )
                analysis_id = cursor.fetchone()[0]
                cursor.execute(
                    """UPDATE analysis_jobs SET status = 'completed',
                       claim_token_hash = NULL, lease_expires_at = NULL, updated_at = now()
                       WHERE id = %s""", (job_id,),
                )
                return {"status": "completed", "analysis_id": analysis_id,
                        "conversation_revision": job_revision}
    except psycopg.Error:
        raise HTTPException(status_code=503, detail="Database unavailable") from None


@app.get("/internal/ops/summary")
def ops_summary(x_integration_key: str | None = Header(default=None)) -> dict[str, object]:
    """Return aggregated operational counters without exposing conversation text or JIDs."""
    require_integration_key(x_integration_key)
    try:
        with psycopg.connect(os.environ["DATABASE_URL"], connect_timeout=2) as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    "SELECT status, COUNT(*) FROM analysis_jobs GROUP BY status"
                )
                analysis_counts = {row[0]: row[1] for row in cursor.fetchall()}
                cursor.execute(
                    "SELECT status, COUNT(*) FROM reply_jobs GROUP BY status"
                )
                reply_counts = {row[0]: row[1] for row in cursor.fetchall()}
                cursor.execute(
                    "SELECT COUNT(*) FROM handoffs WHERE status = 'open'"
                )
                open_handoffs = cursor.fetchone()[0]
                cursor.execute("SELECT COUNT(*) FROM leads")
                total_leads = cursor.fetchone()[0]
        return {
            "total_leads": total_leads,
            "open_handoffs": open_handoffs,
            "analysis_jobs": analysis_counts,
            "reply_jobs": reply_counts,
        }
    except psycopg.Error:
        raise HTTPException(status_code=503, detail="Database unavailable") from None


@app.post("/internal/conversations/{conversation_id}/reprocess", status_code=201)
def reprocess_conversation(
    conversation_id: int,
    x_integration_key: str | None = Header(default=None),
) -> dict[str, int | str]:
    """Queue a new analysis job for the current conversation revision with rate limiting."""
    require_integration_key(x_integration_key)
    try:
        with psycopg.connect(os.environ["DATABASE_URL"], connect_timeout=2) as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    "SELECT revision FROM conversations WHERE id = %s FOR UPDATE",
                    (conversation_id,),
                )
                conv = cursor.fetchone()
                if conv is None:
                    raise HTTPException(status_code=404, detail="Conversation not found")
                revision = conv[0]

                cursor.execute(
                    """SELECT id FROM analysis_jobs
                       WHERE conversation_id = %s
                         AND (
                           status IN ('pending', 'processing')
                           OR created_at > now() - interval '60 seconds'
                         )
                       LIMIT 1""",
                    (conversation_id,),
                )
                if cursor.fetchone() is not None:
                    raise HTTPException(
                        status_code=409,
                        detail="Reprocessamento já em andamento ou solicitado recentemente",
                    )

                cursor.execute(
                    """INSERT INTO analysis_jobs (conversation_id, conversation_revision)
                       VALUES (%s, %s)
                       RETURNING id""",
                    (conversation_id, revision),
                )
                job_id = cursor.fetchone()[0]
        log_event(
            "analysis_reprocess_queued",
            conversation_id=conversation_id,
            job_id=job_id,
            status="pending",
        )
        return {
            "status": "pending",
            "job_id": job_id,
            "conversation_id": conversation_id,
            "conversation_revision": revision,
        }
    except psycopg.Error:
        raise HTTPException(status_code=503, detail="Database unavailable") from None
