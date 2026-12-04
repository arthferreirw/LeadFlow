"""Controlled data retention CLI for LeadFlow leads and linked records."""

import argparse
import os
import sys

import psycopg

from .logging_utils import log_event


def purge_leads(
    database_url: str,
    *,
    days: int | None = None,
    instance_prefix: str | None = None,
    apply: bool = False,
) -> dict[str, int | bool]:
    """Identify or delete leads matching retention criteria in a single transaction.

    Because foreign keys on conversations, messages, analysis_jobs, lead_analyses,
    reply_jobs, handoffs and conversation_profiles use ON DELETE CASCADE, deleting
    a lead removes all linked records atomically and prevents pending jobs from
    recreating deleted content.
    """
    if days is None and not instance_prefix:
        raise ValueError("Informe --days ou --instance-prefix para definir o critério de retenção.")
    if days is not None and days < 1:
        raise ValueError("--days deve ser um inteiro >= 1.")

    clauses: list[str] = []
    params: list[object] = []
    if days is not None:
        clauses.append("updated_at < now() - (%s * interval '1 day')")
        params.append(days)
    if instance_prefix:
        clauses.append("instance_id LIKE %s")
        params.append(f"{instance_prefix}%")

    where_sql = " AND ".join(clauses)

    with psycopg.connect(database_url, connect_timeout=5) as connection:
        with connection.cursor() as cursor:
            cursor.execute(f"SELECT id FROM leads WHERE {where_sql} ORDER BY id", params)
            lead_ids = [row[0] for row in cursor.fetchall()]

            if not apply or not lead_ids:
                result = {"matched_leads": len(lead_ids), "deleted_leads": 0, "dry_run": not apply}
                log_event("retention_run", deleted_leads=0, dry_run=not apply)
                return result

            cursor.execute("DELETE FROM leads WHERE id = ANY(%s)", (lead_ids,))
            deleted = cursor.rowcount

    log_event("retention_run", deleted_leads=deleted, dry_run=False)
    return {"matched_leads": len(lead_ids), "deleted_leads": deleted, "dry_run": False}


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(
        description="Aplica política de retenção em leads (dry-run por padrão)."
    )
    parser.add_argument("--days", type=int, default=None, help="Remove leads sem atualização há N dias.")
    parser.add_argument(
        "--instance-prefix",
        type=str,
        default=None,
        help="Filtra por prefixo de instance_id (ex.: smoke-, demo-).",
    )
    parser.add_argument(
        "--apply",
        action="store_true",
        help="Executa a exclusão de fato. Sem esta flag, apenas conta registros (dry-run).",
    )
    args = parser.parse_args(argv)

    database_url = os.environ.get("DATABASE_URL")
    if not database_url:
        print("ERRO: DATABASE_URL não definida.", file=sys.stderr)
        sys.exit(1)

    if args.days is None and not args.instance_prefix:
        env_days = os.environ.get("RETENTION_DAYS")
        if env_days and env_days.isdigit():
            args.days = int(env_days)

    try:
        result = purge_leads(
            database_url,
            days=args.days,
            instance_prefix=args.instance_prefix,
            apply=args.apply,
        )
    except (ValueError, psycopg.Error) as error:
        print(f"ERRO: {error}", file=sys.stderr)
        sys.exit(1)

    mode = "DRY-RUN" if result["dry_run"] else "APLICADO"
    print(
        f"[{mode}] leads elegíveis={result['matched_leads']}, "
        f"leads removidos={result['deleted_leads']}"
    )


if __name__ == "__main__":
    main()
