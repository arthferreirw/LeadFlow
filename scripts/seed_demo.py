"""Idempotent fictional seed for LeadFlow demo mode (no real WhatsApp or AI required)."""

import argparse
import os
import sys
from datetime import datetime, timedelta, timezone
from urllib.parse import urlparse

import psycopg


DEMO_LEADS = [
    {
        "slug": "demo-cliente-1",
        "display_name": "Ana Silva (Demo)",
        "stage": "novo",
        "text": "Oi, vocês fazem banho em cachorro pequeno?",
        "intent": "duvida",
        "temperature": "morno",
        "rationale": "Cliente perguntou sobre serviço de banho para porte pequeno.",
        "summary": "Busca informações sobre banho para cão de porte pequeno.",
        "next_step": "Confirmar raça/peso do pet e informar tabela de banho.",
        "profile": {
            "customer_name": "Ana Silva",
            "pet_name": None,
            "pet_species": "Cachorro",
            "pet_size": "Pequeno",
            "service_name": "Banho",
            "service_price": None,
            "preferred_schedule": None,
            "notes": "Lead fictício de demonstração.",
            "ai_summary": "Perguntou sobre banho para cão pequeno.",
        },
        "handoff": False,
    },
    {
        "slug": "demo-cliente-2",
        "display_name": "Bruno Costa (Demo)",
        "stage": "em_atendimento",
        "text": "Quanto custa banho e tosa higiênica para um Shih Tzu de 6kg?",
        "intent": "pedido_de_preco",
        "temperature": "morno",
        "rationale": "Cliente pediu preço específico para banho e tosa higiênica.",
        "summary": "Consulta de preço para Shih Tzu (porte pequeno).",
        "next_step": "Informar valor de referência e sugerir horários disponíveis.",
        "profile": {
            "customer_name": "Bruno Costa",
            "pet_name": "Thor",
            "pet_species": "Shih Tzu",
            "pet_size": "Pequeno",
            "service_name": "Banho e tosa higiênica",
            "service_price": "R$ 80",
            "preferred_schedule": "Sábado de manhã",
            "notes": "Lead fictício de demonstração.",
            "ai_summary": "Pediu preço de banho e tosa higiênica para Shih Tzu.",
        },
        "handoff": False,
    },
    {
        "slug": "demo-cliente-3",
        "display_name": "Carla Mendes (Demo)",
        "stage": "acompanhamento",
        "text": "Quero agendar banho e tosa completa para a Mel amanhã às 10h!",
        "intent": "agendamento",
        "temperature": "quente",
        "rationale": "Cliente solicitou agendamento com data e horário definidos.",
        "summary": "Solicitação de agendamento para banho e tosa completa amanhã às 10h.",
        "next_step": "Confirmar disponibilidade na agenda humana e responder no WhatsApp.",
        "profile": {
            "customer_name": "Carla Mendes",
            "pet_name": "Mel",
            "pet_species": "Poodle",
            "pet_size": "Médio",
            "service_name": "Banho e tosa completa",
            "service_price": "R$ 120",
            "preferred_schedule": "Amanhã às 10h",
            "notes": "Aguardando confirmação humana de agenda.",
            "ai_summary": "Lead quente pedindo agendamento para amanhã às 10h.",
        },
        "handoff": True,
    },
    {
        "slug": "demo-cliente-4",
        "display_name": "Diego Rocha (Demo)",
        "stage": "acompanhamento",
        "text": "Meu cachorro está com uma alergia na pele, vocês usam shampoo hipoalergênico?",
        "intent": "suporte",
        "temperature": "morno",
        "rationale": "Cliente relata condição de pele que exige orientação cuidadosa.",
        "summary": "Dúvida sobre shampoo hipoalergênico devido a alergia de pele.",
        "next_step": "Avaliar necessidade de recomendação veterinária antes do banho.",
        "profile": {
            "customer_name": "Diego Rocha",
            "pet_name": "Bob",
            "pet_species": "Golden Retriever",
            "pet_size": "Grande",
            "service_name": "Banho terapêutico",
            "service_price": None,
            "preferred_schedule": None,
            "notes": "Cuidado especial: alergia na pele.",
            "ai_summary": "Pergunta sobre shampoo hipoalergênico; requer avaliação humana.",
        },
        "handoff": True,
    },
    {
        "slug": "demo-cliente-5",
        "display_name": "Elena Souza (Demo)",
        "stage": "concluido",
        "text": "Obrigado, já fechei com outro pet shop perto de casa, não tenho interesse agora.",
        "intent": "sem_interesse",
        "temperature": "frio",
        "rationale": "Cliente declarou explicitamente que não tem interesse no momento.",
        "summary": "Desistiu do atendimento pois optou por outro estabelecimento.",
        "next_step": "Encerrar atendimento sem insistir.",
        "profile": {
            "customer_name": "Elena Souza",
            "pet_name": "Luna",
            "pet_species": "SRD",
            "pet_size": "Pequeno",
            "service_name": "Banho",
            "service_price": None,
            "preferred_schedule": None,
            "notes": "Encerrado sem interesse.",
            "ai_summary": "Cliente sem interesse no momento.",
        },
        "handoff": False,
    },
    {
        "slug": "demo-cliente-6",
        "display_name": "Felipe Lima (Demo)",
        "stage": "novo",
        "text": "Olá, bom dia!",
        "intent": "indefinida",
        "temperature": "indefinido",
        "rationale": "Mensagem contém apenas saudação sem contexto comercial.",
        "summary": "Saudação inicial sem pedido específico.",
        "next_step": "Responder saudação e perguntar qual serviço deseja para o pet.",
        "profile": {
            "customer_name": "Felipe Lima",
            "pet_name": None,
            "pet_species": None,
            "pet_size": None,
            "service_name": None,
            "service_price": None,
            "preferred_schedule": None,
            "notes": "Lead fictício de demonstração.",
            "ai_summary": "Apenas saudação inicial.",
        },
        "handoff": False,
    },
]


def _is_demo_database(database_url: str) -> bool:
    db_name = urlparse(database_url).path.lstrip("/").lower()
    return "demo" in db_name or "test" in db_name


def seed(database_url: str, *, reset: bool = False) -> dict[str, int]:
    if reset and not _is_demo_database(database_url):
        raise RuntimeError(
            "Recusado: --reset só é permitido em bancos cujo nome contenha 'demo' ou 'test'."
        )

    created_messages = 0
    now = datetime.now(timezone.utc)

    with psycopg.connect(database_url, connect_timeout=5) as connection:
        with connection.cursor() as cursor:
            if reset:
                cursor.execute("DELETE FROM leads WHERE instance_id = 'demo'")

            for idx, item in enumerate(DEMO_LEADS, start=1):
                jid = f"{item['slug']}@s.whatsapp.net"
                msg_ext_id = f"demo-msg-{idx}"
                ts = now - timedelta(minutes=30 * (len(DEMO_LEADS) - idx + 1))

                cursor.execute(
                    """INSERT INTO leads (instance_id, external_contact_id, display_name)
                       VALUES ('demo', %s, %s)
                       ON CONFLICT (instance_id, external_contact_id)
                       DO UPDATE SET display_name = EXCLUDED.display_name
                       RETURNING id""",
                    (jid, item["display_name"]),
                )
                lead_id = cursor.fetchone()[0]

                cursor.execute(
                    """INSERT INTO conversations
                       (lead_id, instance_id, external_conversation_id, crm_stage)
                       VALUES (%s, 'demo', %s, %s)
                       ON CONFLICT (instance_id, external_conversation_id)
                       DO UPDATE SET crm_stage = EXCLUDED.crm_stage
                       RETURNING id, revision""",
                    (lead_id, jid, item["stage"]),
                )
                conversation_id, revision = cursor.fetchone()

                cursor.execute(
                    """INSERT INTO messages
                       (conversation_id, instance_id, external_conversation_id,
                        external_message_id, direction, text, provider_timestamp)
                       VALUES (%s, 'demo', %s, %s, 'inbound', %s, %s)
                       ON CONFLICT (instance_id, external_conversation_id, external_message_id)
                       DO NOTHING RETURNING id""",
                    (conversation_id, jid, msg_ext_id, item["text"], ts),
                )
                inserted = cursor.fetchone()
                if inserted is not None:
                    created_messages += 1
                    message_id = inserted[0]
                    cursor.execute(
                        "UPDATE conversations SET revision = revision + 1 WHERE id = %s RETURNING revision",
                        (conversation_id,),
                    )
                    revision = cursor.fetchone()[0]
                    cursor.execute(
                        """INSERT INTO analysis_jobs (conversation_id, conversation_revision, status, attempts)
                           VALUES (%s, %s, 'completed', 1)
                           RETURNING id""",
                        (conversation_id, revision),
                    )
                    job_id = cursor.fetchone()[0]
                    cursor.execute(
                        """INSERT INTO lead_analyses
                           (job_id, conversation_id, conversation_revision, intent, temperature,
                            rationale, summary, next_step, evidence_message_ids, model_name, prompt_version)
                           VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, 'demo-seed', 'demo-v1')
                           ON CONFLICT (conversation_id, conversation_revision) DO NOTHING""",
                        (
                            job_id,
                            conversation_id,
                            revision,
                            item["intent"],
                            item["temperature"],
                            item["rationale"],
                            item["summary"],
                            item["next_step"],
                            [message_id],
                        ),
                    )

                prof = item["profile"]
                cursor.execute(
                    """INSERT INTO conversation_profiles
                       (conversation_id, customer_name, pet_name, pet_species, pet_size,
                        service_name, service_price, preferred_schedule, notes, ai_summary)
                       VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                       ON CONFLICT (conversation_id) DO UPDATE SET
                         customer_name = EXCLUDED.customer_name,
                         pet_name = EXCLUDED.pet_name,
                         pet_species = EXCLUDED.pet_species,
                         pet_size = EXCLUDED.pet_size,
                         service_name = EXCLUDED.service_name,
                         service_price = EXCLUDED.service_price,
                         preferred_schedule = EXCLUDED.preferred_schedule,
                         notes = EXCLUDED.notes,
                         ai_summary = EXCLUDED.ai_summary,
                         updated_at = now()""",
                    (
                        conversation_id,
                        prof["customer_name"],
                        prof["pet_name"],
                        prof["pet_species"],
                        prof["pet_size"],
                        prof["service_name"],
                        prof["service_price"],
                        prof["preferred_schedule"],
                        prof["notes"],
                        prof["ai_summary"],
                    ),
                )

                if item["handoff"]:
                    cursor.execute(
                        """INSERT INTO handoffs (conversation_id, reason, status)
                           SELECT %s, 'scheduling', 'open'
                           WHERE NOT EXISTS (
                             SELECT 1 FROM handoffs
                             WHERE conversation_id = %s AND status = 'open'
                           )""",
                        (conversation_id, conversation_id),
                    )

    return {"total_demo_leads": len(DEMO_LEADS), "created_messages": created_messages}


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Popula dados fictícios de demonstração no LeadFlow.")
    parser.add_argument("--reset", action="store_true", help="Remove leads demo antes de popular (apenas banco demo/test).")
    args = parser.parse_args(argv)

    database_url = os.environ.get("DATABASE_URL")
    if not database_url:
        print("ERRO: defina DATABASE_URL antes de rodar seed_demo.py.", file=sys.stderr)
        sys.exit(1)

    try:
        summary = seed(database_url, reset=args.reset)
    except (RuntimeError, psycopg.Error) as error:
        print(f"ERRO: {error}", file=sys.stderr)
        sys.exit(1)

    print(
        f"OK [MODO DEMO]: {summary['total_demo_leads']} leads demo garantidos "
        f"({summary['created_messages']} novas mensagens criadas)."
    )


if __name__ == "__main__":
    main()
