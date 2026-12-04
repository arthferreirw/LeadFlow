"""Authenticated Kanban CRM desk for tracking AI and customer conversations."""

import hashlib
import hmac
import html
import os
import re
from urllib.parse import parse_qs

import psycopg
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
from fastapi.security import HTTPBasic, HTTPBasicCredentials

from .replies import PROFILE_LIMITS, ReplyError, classify_conversation


router = APIRouter()
basic = HTTPBasic(auto_error=False)

STAGES = [
    ("novo", "Novo contato"),
    ("em_atendimento", "Em atendimento (IA)"),
    ("acompanhamento", "Acompanhamento"),
    ("concluido", "Concluído"),
]
STAGE_KEYS = {key for key, _ in STAGES}
STAGE_LABELS = dict(STAGES)

STAGE_ORIGIN_LABELS = {
    "ai": "Classificado pela IA",
    "human": "Movido manualmente",
    "system": "Automático",
}

REASONS = {
    "scheduling": "Agendamento",
    "quote": "Orçamento",
    "human_request": "Pediu humano",
    "health_concern": "Saúde do pet",
    "send_uncertain": "Conferir envio",
    "generation_failed": "IA indisponível",
    "too_old": "Sem resposta",
    "unsupported_recipient": "Contato externo",
    "other": "Atendimento",
}

INTENT_LABELS = {
    "pedido_de_preco": "Pedido de preço",
    "interesse_no_produto": "Interesse",
    "agendamento": "Agendamento",
    "duvida": "Dúvida",
    "suporte": "Suporte",
    "sem_interesse": "Sem interesse",
    "indefinida": "Indefinida",
}

TEMP_BADGES = {
    "quente": ("🔥 Quente", "temp-hot"),
    "morno": ("🌤 Morno", "temp-warm"),
    "frio": ("❄️ Frio", "temp-cold"),
    "indefinido": ("Indefinido", ""),
}

REVIEW_LABELS = {
    "pending": "Aguardando revisão",
    "approved": "Revisada ✓",
    "rejected": "Descartada",
}

EDITABLE_FIELDS = (
    "customer_name",
    "pet_name",
    "pet_species",
    "pet_size",
    "service_name",
    "service_price",
    "preferred_schedule",
    "notes",
)

STYLE = """
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Fraunces:opsz,wght@9..144,600;9..144,700&display=swap');
:root{--ink:#1e332c;--muted:#5d7469;--paper:#f4f1e8;--card:#fffdf7;--col:#ece9de;--line:#d9dfd3;--leaf:#b7d35c;--deep:#254b37;--warn:#ca7048}
*{box-sizing:border-box}
body{margin:0;background:var(--paper);color:var(--ink);font:15px/1.45 'DM Sans',sans-serif}
header{background:var(--deep);color:var(--card);padding:1rem max(1.5rem,calc((100vw - 1380px)/2));display:flex;align-items:center;justify-content:space-between;gap:1rem}
.brand{font:700 1.35rem 'Fraunces',serif;letter-spacing:-.02em}.brand span{color:var(--leaf)}
nav a{color:var(--card);text-decoration:none;font-weight:700}
main{max-width:1380px;margin:auto;padding:2rem 1.5rem 4rem}
main.narrow{max-width:920px}
.eyebrow{text-transform:uppercase;letter-spacing:.18em;font-size:.72rem;font-weight:700;color:var(--muted);margin:0}
h1{font:700 clamp(1.9rem,3.5vw,3rem)/1.1 'Fraunces',serif;letter-spacing:-.03em;margin:.35rem 0 .6rem}
.intro{color:var(--muted);max-width:52rem;margin:0 0 1.8rem}
.count{background:var(--leaf);color:var(--ink);border-radius:999px;display:inline-flex;align-items:center;justify-content:center;font:700 .95rem 'DM Sans',sans-serif;min-width:1.9rem;height:1.9rem;padding:0 .5rem;vertical-align:middle}
.board{display:grid;grid-template-columns:repeat(4,minmax(260px,1fr));gap:1rem;align-items:start;overflow-x:auto;padding-bottom:.5rem}
.col{background:var(--col);border:1px solid var(--line);border-radius:1rem;padding:.85rem;min-height:420px;display:flex;flex-direction:column;gap:.7rem;transition:border-color .15s,background .15s}
.col.drag-over{border-color:var(--deep);background:#e3ead9}
.col-head{display:flex;align-items:center;justify-content:space-between;gap:.5rem;padding:.15rem .25rem .45rem;border-bottom:1px solid var(--line)}
.col-title{font:700 1rem 'Fraunces',serif;margin:0}
.col-body{display:flex;flex-direction:column;gap:.65rem;flex:1}
.card{background:var(--card);border:1px solid var(--line);border-radius:.85rem;padding:.95rem;box-shadow:0 2px 0 #dfe5d4;cursor:pointer;display:flex;flex-direction:column;gap:.5rem;transition:transform .12s,border-color .12s,box-shadow .12s}
.card:hover{border-color:var(--deep);box-shadow:0 4px 12px rgba(30,51,44,.08);transform:translateY(-1px)}
.card:active{cursor:grabbing}
.card.dragging{opacity:.45}
.card-top{display:flex;align-items:flex-start;justify-content:space-between;gap:.5rem}
.name{font:600 1.05rem 'Fraunces',serif;margin:0;line-height:1.25}
.phone{color:var(--muted);font-size:.8rem;margin:.1rem 0 0}
.badges{display:flex;flex-wrap:wrap;gap:.35rem;justify-content:flex-end}
.tag{background:#e9efda;color:var(--deep);border-radius:50px;padding:.18rem .55rem;font-size:.68rem;font-weight:700;white-space:nowrap}
.tag.ai{background:#254b37;color:#f4f1e8}
.tag.price{background:#f5e6d8;color:#7a3b1e}
.tag.temp-hot{background:#fce2d8;color:#a33616}
.tag.temp-warm{background:#fbf0d0;color:#855809}
.tag.temp-cold{background:#e1edf4;color:#245473}
.analysis-box{background:#f8f5ec;border:1px solid var(--line);border-radius:.75rem;padding:.85rem 1rem;font-size:.86rem;display:flex;flex-direction:column;gap:.45rem}
.analysis-head{display:flex;align-items:center;justify-content:space-between;gap:.5rem;flex-wrap:wrap}
.analysis-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:.5rem}
.analysis-box p{margin:0}
.review-bar{display:flex;align-items:center;justify-content:space-between;gap:.5rem;flex-wrap:wrap;padding-top:.45rem;border-top:1px solid var(--line);margin-top:.2rem}
.btn-xs{padding:.3rem .65rem;font-size:.78rem;border-radius:.45rem}
.chips{display:flex;flex-wrap:wrap;gap:.35rem}
.chip{background:var(--paper);border:1px solid var(--line);border-radius:.45rem;padding:.18rem .5rem;font-size:.76rem;color:var(--ink);font-weight:500}
.meta{color:var(--muted);font-size:.76rem;display:flex;flex-wrap:wrap;gap:.45rem;align-items:center}
.preview{margin:0;font-size:.86rem;color:var(--ink);overflow-wrap:anywhere;display:-webkit-box;-webkit-line-clamp:3;-webkit-box-orient:vertical;overflow:hidden}
.card-foot{display:flex;align-items:center;justify-content:space-between;gap:.5rem;margin-top:.2rem;padding-top:.55rem;border-top:1px solid #ecefe5}
.link{color:var(--deep);font-weight:700;font-size:.84rem;text-decoration:none}
.link:hover{text-decoration:underline;text-underline-offset:3px}
select,input,textarea{font:500 .88rem 'DM Sans',sans-serif;padding:.45rem .6rem;border-radius:.5rem;border:1px solid var(--line);background:var(--paper);color:var(--ink)}
.card select{font-size:.78rem;padding:.28rem .4rem;max-width:132px}
.empty{border:1.5px dashed var(--line);border-radius:.75rem;padding:1.4rem .8rem;text-align:center;color:var(--muted);font-size:.85rem}
.client-box{background:var(--card);border:1px solid var(--line);border-radius:1rem;padding:1.25rem;display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:1rem;margin:1.2rem 0 1.8rem}
.client-box dt{font-size:.72rem;text-transform:uppercase;letter-spacing:.12em;color:var(--muted);font-weight:700}
.client-box dd{margin:.2rem 0 0;font-weight:600;overflow-wrap:anywhere}
.client-box .wide{grid-column:1 / -1}
.stage-form{display:flex;align-items:center;gap:.5rem;flex-wrap:wrap}
.stage-form select{max-width:none;font-size:.9rem;padding:.45rem .65rem}
.history{display:grid;gap:.85rem;margin:1.5rem 0}
.bubble{max-width:min(44rem,90%);padding:.9rem 1.1rem;border-radius:1rem;background:var(--card);border:1px solid var(--line);overflow-wrap:anywhere}
.bubble.outbound{justify-self:end;background:#e7efd8}
.speaker{font-size:.72rem;font-weight:700;text-transform:uppercase;letter-spacing:.1em;color:var(--muted);margin:0 0 .3rem}
.bubble p:last-child{margin:0}
button,.btn{border:0;background:var(--deep);color:white;padding:.55rem 1rem;border-radius:.55rem;font:700 .88rem 'DM Sans',sans-serif;cursor:pointer;text-decoration:none;display:inline-flex;align-items:center;gap:.4rem}
button:hover,.btn:hover{background:var(--ink)}
button:disabled{opacity:.6;cursor:wait}
.btn-secondary{background:var(--col);color:var(--ink);border:1px solid var(--line)}
.btn-secondary:hover{background:#e1e5d6}
.btn-ghost{background:transparent;color:var(--muted);padding:.35rem .55rem;font-size:1.25rem;line-height:1}
.btn-ghost:hover{background:var(--col);color:var(--ink)}
dialog.modal{border:1px solid var(--line);border-radius:1.15rem;padding:0;max-width:680px;width:calc(100vw - 2rem);background:var(--card);color:var(--ink);box-shadow:0 24px 60px rgba(30,51,44,.25)}
dialog.modal::backdrop{background:rgba(30,51,44,.48);backdrop-filter:blur(2px)}
.modal-head{padding:1.2rem 1.4rem;border-bottom:1px solid var(--line);display:flex;align-items:flex-start;justify-content:space-between;gap:1rem;background:var(--paper)}
.modal-title{font:700 1.35rem 'Fraunces',serif;margin:0}
.modal-sub{color:var(--muted);font-size:.86rem;margin:.2rem 0 0}
.modal-body{padding:1.25rem 1.4rem;display:flex;flex-direction:column;gap:1rem;max-height:72vh;overflow-y:auto}
.ai-banner{background:#eef4e2;border:1px solid #d2e0b6;border-radius:.75rem;padding:.8rem 1rem;font-size:.88rem}
.ai-banner strong{color:var(--deep)}
.ai-banner p{margin:.25rem 0 0}
.form-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:.85rem}
.field{display:flex;flex-direction:column;gap:.25rem}
.field.full{grid-column:1 / -1}
.field label{font-size:.72rem;text-transform:uppercase;letter-spacing:.1em;color:var(--muted);font-weight:700}
.field input,.field textarea,.field select{width:100%}
.field textarea{min-height:68px;resize:vertical}
.modal-foot{padding:1rem 1.4rem;border-top:1px solid var(--line);display:flex;align-items:center;justify-content:space-between;gap:.75rem;flex-wrap:wrap;background:var(--paper)}
.modal-actions{display:flex;align-items:center;gap:.55rem;flex-wrap:wrap}
.status-msg{font-size:.84rem;color:var(--deep);font-weight:600;min-height:1.2rem}
.status-msg.err{color:var(--warn)}
a:focus-visible,button:focus-visible,select:focus-visible,input:focus-visible,textarea:focus-visible,.card:focus-visible{outline:3px solid var(--warn);outline-offset:2px}
@media(max-width:1080px){.board{grid-template-columns:repeat(2,minmax(260px,1fr))}}
@media(max-width:620px){main{padding:1.5rem 1rem 3rem}.board{grid-template-columns:1fr}.form-grid{grid-template-columns:1fr}}
"""

BOARD_SCRIPT = """
<script>
const cards = document.querySelectorAll('.card[draggable="true"]');
const cols = document.querySelectorAll('.col');
const modal = document.getElementById('client-modal');
const form = document.getElementById('profile-form');
const statusEl = document.getElementById('modal-status');
const classifyBtn = document.getElementById('btn-classify');
const saveBtn = document.getElementById('btn-save');
const stageSelect = document.getElementById('modal-stage');
let dragged = null;
let activeConv = null;

async function moveCard(convId, stage, token) {
  const res = await fetch(`/crm/conversations/${convId}/stage`, {
    method: 'POST',
    headers: {'Content-Type': 'application/x-www-form-urlencoded', 'Accept': 'application/json'},
    body: new URLSearchParams({stage, token})
  });
  if (res.ok) window.location.reload();
}

function setStatus(msg, isErr = false) {
  statusEl.textContent = msg || '';
  statusEl.className = isErr ? 'status-msg err' : 'status-msg';
}

function fillModal(data) {
  activeConv = data;
  document.getElementById('modal-name').textContent = data.display_title;
  document.getElementById('modal-phone').textContent = data.phone;
  document.getElementById('modal-origin').textContent = data.stage_origin_label;
  document.getElementById('modal-conv-link').href = `/crm/conversations/${data.id}`;

  const banner = document.getElementById('modal-ai-banner');
  const summaryEl = document.getElementById('modal-ai-summary');
  const reasonEl = document.getElementById('modal-stage-reason');
  if (data.ai_summary || data.stage_reason) {
    banner.hidden = false;
    summaryEl.textContent = data.ai_summary || 'Sem resumo da IA ainda.';
    reasonEl.textContent = data.stage_reason ? `Motivo da etapa: ${data.stage_reason}` : '';
  } else {
    banner.hidden = true;
  }

  const analysisBox = document.getElementById('modal-analysis-box');
  if (data.analysis_id) {
    analysisBox.hidden = false;
    document.getElementById('modal-an-temp').textContent = data.analysis_temp_label;
    document.getElementById('modal-an-intent').textContent = data.analysis_intent_label;
    document.getElementById('modal-an-model').textContent = data.analysis_model || '';
    document.getElementById('modal-an-summary').textContent = data.analysis_summary || '';
    document.getElementById('modal-an-rationale').textContent = data.analysis_rationale || '';
    document.getElementById('modal-an-next').textContent = data.analysis_next_step || '';
    document.getElementById('modal-an-review-status').textContent = data.analysis_review_label;
  } else {
    analysisBox.hidden = true;
  }

  stageSelect.value = data.stage;
  for (const field of ['customer_name', 'pet_name', 'pet_species', 'pet_size', 'service_name', 'service_price', 'preferred_schedule', 'notes']) {
    const input = form.elements.namedItem(field);
    if (input) input.value = data[field] || '';
  }
  setStatus('');
}

async function openClientModal(convId) {
  setStatus('Carregando ficha do cliente...');
  try {
    const res = await fetch(`/crm/conversations/${convId}/profile.json`, {headers: {'Accept': 'application/json'}});
    if (!res.ok) throw new Error('Falha ao carregar dados');
    const data = await res.json();
    fillModal(data);
    if (!modal.open) modal.showModal();
  } catch (err) {
    alert('Não foi possível abrir a ficha do cliente.');
  }
}

cards.forEach(card => {
  card.addEventListener('dragstart', () => { dragged = card; card.classList.add('dragging'); });
  card.addEventListener('dragend', () => { card.classList.remove('dragging'); dragged = null; });
  card.addEventListener('click', e => {
    if (e.target.closest('select, a, button')) return;
    openClientModal(card.dataset.id);
  });
  card.addEventListener('keydown', e => {
    if (e.target !== card) return;
    if (e.key === 'Enter' || e.key === ' ') {
      e.preventDefault();
      openClientModal(card.dataset.id);
    }
  });
});

cols.forEach(col => {
  col.addEventListener('dragover', e => { e.preventDefault(); col.classList.add('drag-over'); });
  col.addEventListener('dragleave', () => col.classList.remove('drag-over'));
  col.addEventListener('drop', e => {
    e.preventDefault();
    col.classList.remove('drag-over');
    if (!dragged) return;
    const targetStage = col.dataset.stage;
    if (dragged.dataset.stage === targetStage) return;
    moveCard(dragged.dataset.id, targetStage, dragged.dataset.token);
  });
});

document.querySelectorAll('.stage-select').forEach(sel => {
  sel.addEventListener('change', () => {
    const card = sel.closest('.card');
    moveCard(card.dataset.id, sel.value, card.dataset.token);
  });
});

document.getElementById('modal-close').addEventListener('click', () => modal.close());
modal.addEventListener('click', e => {
  if (e.target === modal) modal.close();
});

form.addEventListener('submit', async e => {
  e.preventDefault();
  if (!activeConv) return;
  saveBtn.disabled = true;
  setStatus('Salvando alterações...');
  try {
    const params = new URLSearchParams();
    params.set('token', activeConv.token);
    params.set('stage', stageSelect.value);
    for (const field of ['customer_name', 'pet_name', 'pet_species', 'pet_size', 'service_name', 'service_price', 'preferred_schedule', 'notes']) {
      params.set(field, form.elements.namedItem(field).value);
    }
    const res = await fetch(`/crm/conversations/${activeConv.id}/profile`, {
      method: 'POST',
      headers: {'Content-Type': 'application/x-www-form-urlencoded', 'Accept': 'application/json'},
      body: params
    });
    if (!res.ok) throw new Error('Erro ao salvar');
    window.location.reload();
  } catch (err) {
    setStatus('Não foi possível salvar a ficha.', true);
    saveBtn.disabled = false;
  }
});

classifyBtn.addEventListener('click', async () => {
  if (!activeConv) return;
  classifyBtn.disabled = true;
  setStatus('Consultando IA para classificar conversa e extrair dados...');
  try {
    const res = await fetch(`/crm/conversations/${activeConv.id}/classify`, {
      method: 'POST',
      headers: {'Content-Type': 'application/x-www-form-urlencoded', 'Accept': 'application/json'},
      body: new URLSearchParams({token: activeConv.token})
    });
    if (!res.ok) {
      const errBody = await res.json().catch(() => ({}));
      throw new Error(errBody.detail || 'Erro na classificação com IA');
    }
    window.location.reload();
  } catch (err) {
    setStatus(err.message || 'Falha ao classificar com IA.', true);
    classifyBtn.disabled = false;
  }
});

async function submitAnalysisReview(decision) {
  if (!activeConv || !activeConv.analysis_id) return;
  setStatus('Salvando revisão da análise...');
  try {
    const res = await fetch(`/crm/analyses/${activeConv.analysis_id}/review`, {
      method: 'POST',
      headers: {'Content-Type': 'application/x-www-form-urlencoded', 'Accept': 'application/json'},
      body: new URLSearchParams({token: activeConv.analysis_review_token, decision})
    });
    if (!res.ok) throw new Error('Falha ao registrar revisão');
    const data = await res.json();
    document.getElementById('modal-an-review-status').textContent = data.review_label;
    setStatus('Revisão registrada com sucesso.');
  } catch (err) {
    setStatus(err.message || 'Erro ao revisar análise.', true);
  }
}

document.getElementById('btn-review-approve').addEventListener('click', () => submitAnalysisReview('approved'));
document.getElementById('btn-review-reject').addEventListener('click', () => submitAnalysisReview('rejected'));
</script>
"""


def _require_crm(credentials: HTTPBasicCredentials | None = Depends(basic)) -> None:
    username = os.environ.get("CRM_USERNAME", "admin")
    password = os.environ.get("CRM_PASSWORD", "")
    if not password:
        raise HTTPException(status_code=503, detail="CRM password not configured")
    if not credentials or not (
        hmac.compare_digest(credentials.username, username)
        and hmac.compare_digest(credentials.password, password)
    ):
        raise HTTPException(status_code=401, headers={"WWW-Authenticate": "Basic"})


def _page(title: str, content: str, narrow: bool = False, script: str = "") -> HTMLResponse:
    main_class = ' class="narrow"' if narrow else ""
    document = (
        '<!doctype html><html lang="pt-BR"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        f'<title>{html.escape(title)} · PataDesk</title><style>{STYLE}</style></head><body>'
        '<header><div class="brand">Pata<span>Desk</span></div>'
        '<nav><a href="/crm">Quadro Kanban</a></nav></header>'
        f'<main{main_class}>{content}</main>{script}</body></html>'
    )
    return HTMLResponse(
        document,
        headers={
            "Cache-Control": "no-store",
            "Referrer-Policy": "no-referrer",
            "X-Content-Type-Options": "nosniff",
        },
    )


def _token(conversation_id: int) -> str:
    password = os.environ["CRM_PASSWORD"].encode()
    return hmac.new(password, f"stage:{conversation_id}".encode(), hashlib.sha256).hexdigest()


def _review_token(analysis_id: int) -> str:
    password = os.environ["CRM_PASSWORD"].encode()
    return hmac.new(password, f"review:{analysis_id}".encode(), hashlib.sha256).hexdigest()


def _format_phone(contact_id: str) -> str:
    digits = re.sub(r"\D", "", contact_id.split("@")[0])
    if len(digits) == 13 and digits.startswith("55"):
        return f"+55 ({digits[2:4]}) {digits[4:9]}-{digits[9:]}"
    if len(digits) == 12 and digits.startswith("55"):
        return f"+55 ({digits[2:4]}) {digits[4:8]}-{digits[8:]}"
    return contact_id.split("@")[0]


def _clean_form_field(form: dict[str, list[str]], field: str) -> str | None:
    raw = form.get(field, [""])[0]
    cleaned = " ".join(raw.split()).strip()
    if not cleaned:
        return None
    return cleaned[:PROFILE_LIMITS[field]]


def _list_board_conversations() -> list[tuple]:
    with psycopg.connect(os.environ["DATABASE_URL"], connect_timeout=2) as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """SELECT c.id, c.stage, c.stage_updated_by,
                          l.display_name, l.external_contact_id,
                          h.reason,
                          p.customer_name, p.pet_name, p.pet_species, p.pet_size,
                          p.service_name, p.service_price, p.preferred_schedule,
                          p.ai_summary, p.stage_reason,
                          a.temperature, a.intent, a.summary, a.review_status,
                          (SELECT text FROM messages m WHERE m.conversation_id = c.id
                           ORDER BY m.provider_timestamp DESC, m.id DESC LIMIT 1) AS last_text,
                          (SELECT provider_timestamp FROM messages m WHERE m.conversation_id = c.id
                           ORDER BY m.provider_timestamp DESC, m.id DESC LIMIT 1) AS last_at,
                          (SELECT COUNT(*) FROM messages m WHERE m.conversation_id = c.id) AS msg_count
                   FROM conversations c
                   JOIN leads l ON l.id = c.lead_id
                   LEFT JOIN handoffs h ON h.conversation_id = c.id
                   LEFT JOIN conversation_profiles p ON p.conversation_id = c.id
                   LEFT JOIN LATERAL (
                       SELECT temperature, intent, summary, review_status
                       FROM lead_analyses
                       WHERE conversation_id = c.id
                       ORDER BY conversation_revision DESC, id DESC
                       LIMIT 1
                   ) a ON TRUE
                   ORDER BY last_at DESC NULLS LAST, c.id DESC
                   LIMIT 200"""
            )
            return cursor.fetchall()


def _fetch_conversation_profile(conversation_id: int) -> dict | None:
    with psycopg.connect(os.environ["DATABASE_URL"], connect_timeout=2) as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """SELECT c.id, c.stage, c.stage_updated_by, c.instance_id,
                          l.display_name, l.external_contact_id, h.reason,
                          p.customer_name, p.pet_name, p.pet_species, p.pet_size,
                          p.service_name, p.service_price, p.preferred_schedule,
                          p.notes, p.ai_summary, p.stage_reason,
                          a.id, a.intent, a.temperature, a.rationale, a.summary,
                          a.next_step, a.model_name, a.review_status
                   FROM conversations c
                   JOIN leads l ON l.id = c.lead_id
                   LEFT JOIN handoffs h ON h.conversation_id = c.id
                   LEFT JOIN conversation_profiles p ON p.conversation_id = c.id
                   LEFT JOIN LATERAL (
                       SELECT id, intent, temperature, rationale, summary,
                              next_step, model_name, review_status
                       FROM lead_analyses
                       WHERE conversation_id = c.id
                       ORDER BY conversation_revision DESC, id DESC
                       LIMIT 1
                   ) a ON TRUE
                   WHERE c.id = %s""",
                (conversation_id,),
            )
            row = cursor.fetchone()
            if row is None:
                return None
    (
        conv_id, stage, stage_updated_by, instance_id,
        lead_name, contact, reason,
        customer_name, pet_name, pet_species, pet_size,
        service_name, service_price, preferred_schedule,
        notes, ai_summary, stage_reason,
        analysis_id, analysis_intent, analysis_temp, analysis_rationale,
        analysis_summary, analysis_next_step, analysis_model, analysis_review_status,
    ) = row
    phone = _format_phone(contact)
    stage_key = stage if stage in STAGE_KEYS else "novo"
    display_title = customer_name or lead_name or phone
    temp_label, _ = TEMP_BADGES.get(analysis_temp or "", ("", ""))
    return {
        "id": conv_id,
        "stage": stage_key,
        "stage_label": STAGE_LABELS[stage_key],
        "stage_updated_by": stage_updated_by or "system",
        "stage_origin_label": STAGE_ORIGIN_LABELS.get(stage_updated_by or "system", "Automático"),
        "instance_id": instance_id,
        "display_title": display_title,
        "lead_name": lead_name,
        "phone": phone,
        "reason": reason,
        "customer_name": customer_name or lead_name or "",
        "pet_name": pet_name or "",
        "pet_species": pet_species or "",
        "pet_size": pet_size or "",
        "service_name": service_name or "",
        "service_price": service_price or "",
        "preferred_schedule": preferred_schedule or "",
        "notes": notes or "",
        "ai_summary": ai_summary or "",
        "stage_reason": stage_reason or "",
        "analysis_id": analysis_id,
        "analysis_intent": analysis_intent or "",
        "analysis_intent_label": INTENT_LABELS.get(analysis_intent or "", ""),
        "analysis_temp": analysis_temp or "",
        "analysis_temp_label": temp_label,
        "analysis_rationale": analysis_rationale or "",
        "analysis_summary": analysis_summary or "",
        "analysis_next_step": analysis_next_step or "",
        "analysis_model": analysis_model or "",
        "analysis_review_status": analysis_review_status or "pending",
        "analysis_review_label": REVIEW_LABELS.get(analysis_review_status or "pending", "Aguardando revisão"),
        "analysis_review_token": _review_token(analysis_id) if analysis_id else "",
        "token": _token(conv_id),
    }


def _render_modal() -> str:
    stage_options = "".join(
        f'<option value="{k}">{html.escape(lbl)}</option>'
        for k, lbl in STAGES
    )
    return (
        '<dialog id="client-modal" class="modal" aria-labelledby="modal-name">'
        '<div class="modal-head">'
        '<div><p class="eyebrow" id="modal-origin">Classificado pela IA</p>'
        '<h2 class="modal-title" id="modal-name">Cliente</h2>'
        '<p class="modal-sub" id="modal-phone"></p></div>'
        '<button type="button" id="modal-close" class="btn-ghost" aria-label="Fechar">×</button>'
        '</div>'
        '<form id="profile-form">'
        '<div class="modal-body">'
        '<div id="modal-ai-banner" class="ai-banner" hidden>'
        '<strong>Resumo da IA</strong>'
        '<p id="modal-ai-summary"></p>'
        '<p id="modal-stage-reason" class="modal-sub"></p>'
        '</div>'
        '<div id="modal-analysis-box" class="analysis-box" hidden>'
        '<div class="analysis-head">'
        '<strong>Análise Comercial (IA)</strong>'
        '<div class="badges"><span id="modal-an-temp" class="tag"></span>'
        '<span id="modal-an-intent" class="tag"></span>'
        '<span id="modal-an-model" class="tag"></span></div></div>'
        '<p id="modal-an-summary"></p>'
        '<div class="analysis-grid">'
        '<div><strong>Justificativa:</strong> <span id="modal-an-rationale"></span></div>'
        '<div><strong>Próximo passo:</strong> <span id="modal-an-next"></span></div>'
        '</div>'
        '<div class="review-bar">'
        '<span id="modal-an-review-status" class="modal-sub"></span>'
        '<div class="modal-actions">'
        '<button type="button" id="btn-review-approve" class="btn-secondary btn-xs">Confirmar análise</button>'
        '<button type="button" id="btn-review-reject" class="btn-secondary btn-xs">Descartar</button>'
        '</div></div></div>'
        '<div class="form-grid">'
        '<div class="field"><label for="f-customer">Nome do cliente</label>'
        '<input id="f-customer" name="customer_name" maxlength="120" placeholder="Ex.: Maria Silva"></div>'
        '<div class="field"><label for="modal-stage">Etapa no Kanban</label>'
        f'<select id="modal-stage" name="stage">{stage_options}</select></div>'
        '<div class="field"><label for="f-pet">Nome do pet</label>'
        '<input id="f-pet" name="pet_name" maxlength="80" placeholder="Ex.: Thor"></div>'
        '<div class="field"><label for="f-species">Espécie / Raça</label>'
        '<input id="f-species" name="pet_species" maxlength="80" placeholder="Ex.: Cachorro · Golden"></div>'
        '<div class="field"><label for="f-size">Porte do pet</label>'
        '<input id="f-size" name="pet_size" maxlength="40" placeholder="Pequeno, Médio ou Grande"></div>'
        '<div class="field"><label for="f-service">Serviço</label>'
        '<input id="f-service" name="service_name" maxlength="140" placeholder="Ex.: Banho e tosa completa"></div>'
        '<div class="field"><label for="f-price">Valor do serviço</label>'
        '<input id="f-price" name="service_price" maxlength="60" placeholder="Ex.: R$ 95,00"></div>'
        '<div class="field"><label for="f-schedule">Dia / horário preferido</label>'
        '<input id="f-schedule" name="preferred_schedule" maxlength="140" placeholder="Ex.: Sábado de manhã"></div>'
        '<div class="field full"><label for="f-notes">Observações</label>'
        '<textarea id="f-notes" name="notes" maxlength="400" placeholder="Alergias, comportamento, detalhes do atendimento..."></textarea></div>'
        '</div>'
        '<div id="modal-status" class="status-msg" aria-live="polite"></div>'
        '</div>'
        '<div class="modal-foot">'
        '<a id="modal-conv-link" class="link" href="/crm">Ver conversa completa →</a>'
        '<div class="modal-actions">'
        '<button type="button" id="btn-classify" class="btn-secondary">Atualizar com IA</button>'
        '<button type="submit" id="btn-save">Salvar ficha</button>'
        '</div></div></form></dialog>'
    )


@router.get("/crm", response_class=HTMLResponse, dependencies=[Depends(_require_crm)])
def kanban_board() -> HTMLResponse:
    try:
        rows = _list_board_conversations()
    except psycopg.Error:
        raise HTTPException(status_code=503, detail="Database unavailable") from None

    grouped: dict[str, list[str]] = {key: [] for key, _ in STAGES}
    for (
        conv_id, stage, stage_updated_by,
        lead_name, contact, reason,
        customer_name, pet_name, pet_species, pet_size,
        service_name, service_price, preferred_schedule,
        ai_summary, stage_reason,
        analysis_temp, analysis_intent, analysis_summary, analysis_review_status,
        last_text, last_at, msg_count,
    ) in rows:
        col_key = stage if stage in STAGE_KEYS else "novo"
        phone = _format_phone(contact)
        title = customer_name or lead_name or phone
        token = _token(conv_id)

        badges = []
        if analysis_temp in TEMP_BADGES and analysis_temp != "indefinido":
            t_label, t_cls = TEMP_BADGES[analysis_temp]
            badges.append(f'<span class="tag {t_cls}">{html.escape(t_label)}</span>')
        if stage_updated_by == "ai":
            badges.append('<span class="tag ai" title="Classificado automaticamente pela IA">IA</span>')
        if service_price:
            badges.append(f'<span class="tag price">{html.escape(service_price)}</span>')
        elif reason:
            badges.append(f'<span class="tag">{html.escape(REASONS.get(reason, "Atendimento"))}</span>')
        badges_html = f'<div class="badges">{"".join(badges)}</div>' if badges else ""

        chips = []
        if pet_name or pet_size or pet_species:
            pet_parts = [p for p in (pet_name, pet_size or pet_species) if p]
            chips.append(f'<span class="chip">🐾 {html.escape(" · ".join(pet_parts))}</span>')
        if service_name:
            chips.append(f'<span class="chip">✂️ {html.escape(service_name)}</span>')
        if preferred_schedule:
            chips.append(f'<span class="chip">📅 {html.escape(preferred_schedule)}</span>')
        chips_html = f'<div class="chips">{"".join(chips)}</div>' if chips else ""

        preview_text = ai_summary or analysis_summary or last_text or "Sem mensagens ainda"
        time_str = f"{last_at:%d/%m %H:%M}" if last_at else "—"
        options = "".join(
            f'<option value="{k}"{" selected" if k == col_key else ""}>{html.escape(lbl)}</option>'
            for k, lbl in STAGES
        )
        card = (
            f'<article class="card" draggable="true" tabindex="0" role="button" '
            f'aria-label="Abrir ficha de {html.escape(title)}" '
            f'data-id="{conv_id}" data-stage="{col_key}" data-token="{token}">'
            f'<div class="card-top"><div><h3 class="name">{html.escape(title)}</h3>'
            f'<p class="phone">{html.escape(phone)}</p></div>{badges_html}</div>'
            f'{chips_html}'
            f'<p class="preview">{html.escape(preview_text[:170])}</p>'
            f'<div class="meta"><span>{msg_count} msg</span><span>·</span><span>{time_str}</span></div>'
            f'<div class="card-foot">'
            f'<a class="link" href="/crm/conversations/{conv_id}">Ver conversa →</a>'
            f'<select class="stage-select" aria-label="Mover etapa">{options}</select>'
            f'</div></article>'
        )
        grouped[col_key].append(card)

    columns_html = []
    for key, label in STAGES:
        items = grouped[key]
        body = "".join(items) if items else '<div class="empty">Nenhum cliente aqui.</div>'
        columns_html.append(
            f'<section class="col" data-stage="{key}">'
            f'<div class="col-head"><h2 class="col-title">{html.escape(label)}</h2>'
            f'<span class="count">{len(items)}</span></div>'
            f'<div class="col-body">{body}</div></section>'
        )

    content = (
        '<p class="eyebrow">Acompanhamento automático pela IA</p>'
        f'<h1>Quadro Kanban <span class="count">{len(rows)}</span></h1>'
        '<p class="intro">A IA classifica cada cliente automaticamente conforme a conversa evolui. Clique em um card para abrir a ficha completa (pet, serviço e valor) ou arraste para mover manualmente.</p>'
        f'<div class="board">{"".join(columns_html)}</div>'
        f'{_render_modal()}'
    )
    return _page("Quadro Kanban", content, script=BOARD_SCRIPT)


@router.get("/crm/conversations/{conversation_id}/profile.json", dependencies=[Depends(_require_crm)])
def conversation_profile_json(conversation_id: int) -> JSONResponse:
    try:
        profile = _fetch_conversation_profile(conversation_id)
    except psycopg.Error:
        raise HTTPException(status_code=503, detail="Database unavailable") from None
    if profile is None:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return JSONResponse(profile)


@router.get("/crm/conversations/{conversation_id}", response_class=HTMLResponse, dependencies=[Depends(_require_crm)])
def conversation_detail(conversation_id: int) -> HTMLResponse:
    try:
        profile = _fetch_conversation_profile(conversation_id)
        if profile is None:
            raise HTTPException(status_code=404, detail="Conversation not found")
        with psycopg.connect(os.environ["DATABASE_URL"], connect_timeout=2) as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    """SELECT direction, text, provider_timestamp FROM messages
                       WHERE conversation_id = %s ORDER BY provider_timestamp DESC, id DESC LIMIT 40""",
                    (conversation_id,),
                )
                messages = list(reversed(cursor.fetchall()))
    except psycopg.Error:
        raise HTTPException(status_code=503, detail="Database unavailable") from None

    stage_key = profile["stage"]
    options = "".join(
        f'<option value="{k}"{" selected" if k == stage_key else ""}>{html.escape(lbl)}</option>'
        for k, lbl in STAGES
    )
    bubbles = "".join(
        f'<article class="bubble {"outbound" if direction == "outbound" else ""}">'
        f'<p class="speaker">{"IA · Pet shop" if direction == "outbound" else "Cliente"} · {timestamp:%d/%m %H:%M}</p>'
        f'<p>{html.escape(text)}</p></article>'
        for direction, text, timestamp in messages
    )
    pet_summary = " · ".join(
        p for p in (profile["pet_name"], profile["pet_species"], profile["pet_size"]) if p
    ) or "Não informado"

    ai_block = ""
    if profile["ai_summary"] or profile["stage_reason"]:
        ai_block = (
            f'<div class="wide"><dt>Resumo da IA</dt>'
            f'<dd>{html.escape(profile["ai_summary"] or "—")}'
            f'{(" · " + html.escape(profile["stage_reason"])) if profile["stage_reason"] else ""}</dd></div>'
        )

    client_info = (
        '<dl class="client-box">'
        f'<div><dt>Cliente</dt><dd>{html.escape(profile["customer_name"] or "Não informado")}</dd></div>'
        f'<div><dt>WhatsApp</dt><dd>{html.escape(profile["phone"])}</dd></div>'
        f'<div><dt>Pet</dt><dd>{html.escape(pet_summary)}</dd></div>'
        f'<div><dt>Serviço</dt><dd>{html.escape(profile["service_name"] or "Não informado")}</dd></div>'
        f'<div><dt>Valor</dt><dd>{html.escape(profile["service_price"] or "A definir")}</dd></div>'
        f'<div><dt>Preferência</dt><dd>{html.escape(profile["preferred_schedule"] or "Não informado")}</dd></div>'
        f'<div><dt>Origem da etapa</dt><dd>{html.escape(profile["stage_origin_label"])}</dd></div>'
        f'<div><dt>Etapa atual</dt><dd>'
        f'<form class="stage-form" method="post" action="/crm/conversations/{conversation_id}/stage">'
        f'<input type="hidden" name="token" value="{profile["token"]}">'
        f'<select name="stage">{options}</select>'
        f'<button type="submit">Salvar</button></form></dd></div>'
        f'{ai_block}'
        + (f'<div class="wide"><dt>Observações</dt><dd>{html.escape(profile["notes"])}</dd></div>' if profile["notes"] else "")
        + '</dl>'
    )
    classify_form = (
        f'<form method="post" action="/crm/conversations/{conversation_id}/classify" style="margin-bottom:1rem">'
        f'<input type="hidden" name="token" value="{profile["token"]}">'
        '<button type="submit" class="btn-secondary">Atualizar ficha e etapa com IA</button></form>'
    )
    analysis_section = ""
    if profile["analysis_id"]:
        t_label, t_cls = TEMP_BADGES.get(profile["analysis_temp"], ("", ""))
        analysis_section = (
            '<section class="analysis-box" style="margin-bottom:1.4rem">'
            '<div class="analysis-head"><strong>Análise Comercial (IA)</strong>'
            f'<div class="badges"><span class="tag {t_cls}">{html.escape(t_label)}</span>'
            f'<span class="tag">{html.escape(profile["analysis_intent_label"])}</span>'
            f'<span class="tag">{html.escape(profile["analysis_model"])}</span></div></div>'
            f'<p>{html.escape(profile["analysis_summary"])}</p>'
            '<div class="analysis-grid">'
            f'<div><strong>Justificativa:</strong> {html.escape(profile["analysis_rationale"])}</div>'
            f'<div><strong>Próximo passo:</strong> {html.escape(profile["analysis_next_step"])}</div>'
            '</div>'
            '<div class="review-bar">'
            f'<span class="modal-sub">Revisão humana: {html.escape(profile["analysis_review_label"])}</span>'
            '<div class="modal-actions">'
            f'<form method="post" action="/crm/analyses/{profile["analysis_id"]}/review">'
            f'<input type="hidden" name="token" value="{profile["analysis_review_token"]}">'
            '<input type="hidden" name="decision" value="approved">'
            '<button type="submit" class="btn-secondary btn-xs">Confirmar análise</button></form>'
            f'<form method="post" action="/crm/analyses/{profile["analysis_id"]}/review">'
            f'<input type="hidden" name="token" value="{profile["analysis_review_token"]}">'
            '<input type="hidden" name="decision" value="rejected">'
            '<button type="submit" class="btn-secondary btn-xs">Descartar</button></form>'
            '</div></div></section>'
        )
    eyebrow = REASONS.get(profile["reason"], profile["stage_origin_label"]) if profile["reason"] else profile["stage_origin_label"]
    content = (
        '<p><a class="link" href="/crm">← Voltar ao Kanban</a></p>'
        f'<p class="eyebrow">{html.escape(eyebrow)}</p>'
        f'<h1>{html.escape(profile["display_title"])}</h1>'
        f'{client_info}'
        f'{analysis_section}'
        f'{classify_form}'
        f'<section class="history">{bubbles if bubbles else "<div class=\"empty\">Nenhuma mensagem registrada.</div>"}</section>'
    )
    return _page(profile["display_title"], content, narrow=True)


@router.post("/crm/conversations/{conversation_id}/stage", dependencies=[Depends(_require_crm)])
async def update_stage(conversation_id: int, request: Request):
    form = parse_qs((await request.body()).decode("utf-8"))
    provided = form.get("token", [""])[0]
    stage = form.get("stage", [""])[0]
    if not hmac.compare_digest(provided, _token(conversation_id)):
        raise HTTPException(status_code=403, detail="Invalid action token")
    if stage not in STAGE_KEYS:
        raise HTTPException(status_code=422, detail="Invalid stage")
    try:
        with psycopg.connect(os.environ["DATABASE_URL"], connect_timeout=2) as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    """UPDATE conversations
                       SET stage = %s, stage_updated_by = 'human', stage_updated_at = now()
                       WHERE id = %s RETURNING id""",
                    (stage, conversation_id),
                )
                if cursor.fetchone() is None:
                    raise HTTPException(status_code=404, detail="Conversation not found")
    except psycopg.Error:
        raise HTTPException(status_code=503, detail="Database unavailable") from None
    if "application/json" in request.headers.get("accept", ""):
        return JSONResponse({"ok": True, "stage": stage})
    return RedirectResponse(url=f"/crm/conversations/{conversation_id}", status_code=303)


@router.post("/crm/conversations/{conversation_id}/profile", dependencies=[Depends(_require_crm)])
async def update_profile(conversation_id: int, request: Request):
    form = parse_qs((await request.body()).decode("utf-8"))
    provided = form.get("token", [""])[0]
    if not hmac.compare_digest(provided, _token(conversation_id)):
        raise HTTPException(status_code=403, detail="Invalid action token")

    stage = form.get("stage", [""])[0]
    if stage and stage not in STAGE_KEYS:
        raise HTTPException(status_code=422, detail="Invalid stage")

    values = {field: _clean_form_field(form, field) for field in EDITABLE_FIELDS}
    try:
        with psycopg.connect(os.environ["DATABASE_URL"], connect_timeout=2) as connection:
            with connection.cursor() as cursor:
                cursor.execute("SELECT stage FROM conversations WHERE id = %s", (conversation_id,))
                row = cursor.fetchone()
                if row is None:
                    raise HTTPException(status_code=404, detail="Conversation not found")
                if stage and stage != row[0]:
                    cursor.execute(
                        """UPDATE conversations
                           SET stage = %s, stage_updated_by = 'human', stage_updated_at = now()
                           WHERE id = %s""",
                        (stage, conversation_id),
                    )
                cursor.execute(
                    """INSERT INTO conversation_profiles (
                           conversation_id, customer_name, pet_name, pet_species, pet_size,
                           service_name, service_price, preferred_schedule, notes,
                           updated_by, updated_at
                       )
                       VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, 'human', now())
                       ON CONFLICT (conversation_id) DO UPDATE SET
                           customer_name = EXCLUDED.customer_name,
                           pet_name = EXCLUDED.pet_name,
                           pet_species = EXCLUDED.pet_species,
                           pet_size = EXCLUDED.pet_size,
                           service_name = EXCLUDED.service_name,
                           service_price = EXCLUDED.service_price,
                           preferred_schedule = EXCLUDED.preferred_schedule,
                           notes = EXCLUDED.notes,
                           updated_by = 'human',
                           updated_at = now()""",
                    (
                        conversation_id,
                        values["customer_name"],
                        values["pet_name"],
                        values["pet_species"],
                        values["pet_size"],
                        values["service_name"],
                        values["service_price"],
                        values["preferred_schedule"],
                        values["notes"],
                    ),
                )
    except psycopg.Error:
        raise HTTPException(status_code=503, detail="Database unavailable") from None
    if "application/json" in request.headers.get("accept", ""):
        return JSONResponse({"ok": True})
    return RedirectResponse(url=f"/crm/conversations/{conversation_id}", status_code=303)


@router.post("/crm/conversations/{conversation_id}/classify", dependencies=[Depends(_require_crm)])
async def reclassify_conversation(conversation_id: int, request: Request):
    form = parse_qs((await request.body()).decode("utf-8"))
    provided = form.get("token", [""])[0]
    if not hmac.compare_digest(provided, _token(conversation_id)):
        raise HTTPException(status_code=403, detail="Invalid action token")
    try:
        result = classify_conversation(conversation_id)
    except ReplyError as error:
        status_code = 503 if error.code == "configuration_missing" else 502
        raise HTTPException(status_code=status_code, detail=f"AI classification failed: {error.code}") from None
    except psycopg.Error:
        raise HTTPException(status_code=503, detail="Database unavailable") from None

    if result["status"] == "not_found":
        raise HTTPException(status_code=404, detail="Conversation not found")
    if "application/json" in request.headers.get("accept", ""):
        return JSONResponse(result)
    return RedirectResponse(url=f"/crm/conversations/{conversation_id}", status_code=303)


@router.post("/crm/analyses/{analysis_id}/review", dependencies=[Depends(_require_crm)])
async def review_analysis(analysis_id: int, request: Request):
    form = parse_qs((await request.body()).decode("utf-8"))
    provided = form.get("token", [""])[0]
    decision = form.get("decision", [""])[0]
    if not hmac.compare_digest(provided, _review_token(analysis_id)):
        raise HTTPException(status_code=403, detail="Invalid action token")
    if decision not in {"approved", "rejected"}:
        raise HTTPException(status_code=422, detail="Invalid review decision")
    try:
        with psycopg.connect(os.environ["DATABASE_URL"], connect_timeout=2) as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    """UPDATE lead_analyses
                       SET review_status = %s, reviewed_at = now()
                       WHERE id = %s
                       RETURNING conversation_id""",
                    (decision, analysis_id),
                )
                row = cursor.fetchone()
                if row is None:
                    raise HTTPException(status_code=404, detail="Analysis not found")
                conversation_id = row[0]
    except psycopg.Error:
        raise HTTPException(status_code=503, detail="Database unavailable") from None
    if "application/json" in request.headers.get("accept", ""):
        return JSONResponse({
            "ok": True,
            "review_status": decision,
            "review_label": REVIEW_LABELS[decision],
        })
    return RedirectResponse(url=f"/crm/conversations/{conversation_id}", status_code=303)
