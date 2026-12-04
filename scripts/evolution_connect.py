"""Save a local Evolution API QR code without printing API credentials."""

import base64
import binascii
import json
import sys
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


def api_key() -> str:
    env_file = Path(__file__).resolve().parents[1] / ".env"
    for line in env_file.read_text().splitlines():
        if line.startswith("EVOLUTION_API_KEY="):
            return line.partition("=")[2].strip().strip('"').strip("'")
    raise RuntimeError("EVOLUTION_API_KEY ausente em .env")


def main() -> None:
    key = api_key()
    if not key:
        raise RuntimeError("EVOLUTION_API_KEY vazia")
    request = Request(
        "http://localhost:8080/instance/connect/leadflow-teste",
        headers={"apikey": key},
    )
    try:
        with urlopen(request, timeout=15) as response:
            data = json.load(response)
    except HTTPError as error:
        raise RuntimeError(f"Evolution retornou HTTP {error.code}; consulte os logs do container") from None
    qr_data = data.get("qrcode")
    image = data.get("base64") or (qr_data.get("base64") if isinstance(qr_data, dict) else None)
    if not isinstance(image, str) or not image:
        raise RuntimeError("A API respondeu sem imagem do QR Code; tente novamente após alguns segundos")
    encoded = image.partition(",")[2] if image.startswith("data:") else image
    try:
        png = base64.b64decode(encoded, validate=True)
    except (ValueError, binascii.Error):
        raise RuntimeError("QR Code retornado não é Base64 válido") from None
    if not png.startswith(b"\x89PNG\r\n\x1a\n"):
        raise RuntimeError("QR Code retornado não é uma imagem PNG")
    destination = Path("/tmp/leadflow-qr.png")
    destination.write_bytes(png)
    destination.chmod(0o600)
    print(f"QR Code salvo em {destination}. Abra a imagem localmente e escaneie com o WhatsApp.")


if __name__ == "__main__":
    try:
        main()
    except (RuntimeError, FileNotFoundError, URLError, TimeoutError) as error:
        print(f"ERRO: {error}", file=sys.stderr)
        sys.exit(1)
