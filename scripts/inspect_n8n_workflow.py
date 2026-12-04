"""Print only the webhook auth configuration from an n8n workflow export."""

import json
import sys


def main() -> None:
    try:
        exported = json.load(sys.stdin)
    except json.JSONDecodeError:
        raise RuntimeError("A exportação do n8n não retornou JSON válido") from None
    workflows = exported if isinstance(exported, list) else [exported]
    found = False
    for workflow in workflows:
        if not isinstance(workflow, dict):
            continue
        for node in workflow.get("nodes", []):
            if node.get("type") != "n8n-nodes-base.webhook":
                continue
            if node.get("parameters", {}).get("path") != "leadflow-message":
                continue
            found = True
            credentials = node.get("credentials") or {}
            header_auth = credentials.get("httpHeaderAuth") or {}
            print("Workflow:", workflow.get("name"))
            print("Publicado/ativo:", workflow.get("active"))
            print("Nó:", node.get("name"))
            print("Path:", node.get("parameters", {}).get("path"))
            print("Authentication:", node.get("parameters", {}).get("authentication"))
            print("Tipo de credencial vinculado:", ", ".join(credentials) or "nenhum")
            print("Nome da credencial vinculada:", header_auth.get("name") or "nenhum")
    if not found:
        raise RuntimeError("Nenhum Webhook com path leadflow-message foi encontrado")


if __name__ == "__main__":
    try:
        main()
    except RuntimeError as error:
        print(f"ERRO: {error}", file=sys.stderr)
        sys.exit(1)
