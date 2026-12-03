"""Descarga los PDF de las GPC listadas en data/gpc.csv y verifica su sha256.

Uso: uv run python -m guiaclinica.descargar_gpc
"""

import csv
import hashlib
import sys
import urllib.request
from pathlib import Path

DATA = Path(__file__).resolve().parents[2] / "data"


def descargar(url: str, sha256: str, destino: Path) -> bool:
    """Guarda el PDF solo si su sha256 coincide. Devuelve False si ya estaba."""
    if destino.exists() and hashlib.sha256(destino.read_bytes()).hexdigest() == sha256:
        return False
    with urllib.request.urlopen(url, timeout=120) as r:
        datos = r.read()
    obtenido = hashlib.sha256(datos).hexdigest()
    if obtenido != sha256:
        # Las copias de la Wayback Machine a veces vienen cortadas.
        raise ValueError(f"sha256 no coincide (copia cortada o cambiada): {obtenido}")
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_bytes(datos)
    return True


def main() -> None:
    with open(DATA / "gpc.csv", encoding="utf-8") as f:
        guias = list(csv.DictReader(f))
    fallos = 0
    for g in guias:
        try:
            nuevo = descargar(g["url"], g["sha256"], DATA / "pdf" / f"{g['clave']}.pdf")
            print(("descargada " if nuevo else "ya estaba  ") + g["clave"])
        except (OSError, ValueError) as e:  # OSError cubre los errores de red de urllib
            fallos += 1
            print(f"ERROR {g['clave']}: {e}", file=sys.stderr)
    sys.exit(1 if fallos else 0)


if __name__ == "__main__":
    main()
