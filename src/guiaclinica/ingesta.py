"""Divide los PDF de las GPC en secciones (según el índice de cada guía) y en trozos.

Uso: uv run python -m guiaclinica.ingesta  ->  data/chunks.jsonl
"""

import collections
import csv
import json
import re
from pathlib import Path

import pymupdf

DATA = Path(__file__).resolve().parents[2] / "data"
LIDER = re.compile(r"(?:[.…]\s*){3,}")  # puntos guía del índice
NUMERO = re.compile(r"^(?:(\d+(?:\.\d+)*)\.?)?\s*(.*)$")
# Secciones administrativas, y las tablas de medicamentos porque traen dosis (fuera de alcance).
OMITIR = re.compile(
    r"bibliograf|agradecim|comit[ée]|directorio|b[uú]squeda|autor[ií]a|coordinaci[oó]n|validaci[oó]n"
    r"|medicamentos|listados? de recursos",
    re.IGNORECASE,
)
MAX_CHARS = 1500


def leer_indice(texto: str) -> list[tuple[str, str, int | None]]:
    """Devuelve (número, título, página impresa) de cada entrada del índice."""
    t = " ".join(texto.split())
    t = re.sub(r"(\d)\.\s+(\d)", r"\1.\2", t)  # "3. 2." -> "3.2."
    partes = LIDER.split(t)
    entradas = []
    titulo = re.split(r"[ÍI]ndice:?", partes[0], flags=re.IGNORECASE)[-1]
    for resto in partes[1:]:
        m = re.match(r"\s*\.?\s*(\d{1,3})(?![\d.])\s*(.*)", resto)
        pagina, siguiente = (int(m.group(1)), m.group(2)) if m else (None, resto)
        num, nombre = NUMERO.match(titulo.strip()).groups()
        if nombre.strip():
            entradas.append((num or "", nombre.strip(), pagina))
        titulo = siguiente
    return entradas


def limpiar_paginas(paginas: list[str]) -> list[str]:
    """Quita números de página y encabezados o pies que se repiten en muchas páginas."""
    cuenta = collections.Counter(
        linea.strip() for p in paginas for linea in set(p.splitlines()) if linea.strip()
    )
    limite = max(3, len(paginas) * 0.3)
    repetidas = {lin for lin, n in cuenta.items() if n > limite and len(lin) > 3}
    return [
        "\n".join(
            lin
            for lin in p.splitlines()
            if lin.strip() and lin.strip() not in repetidas and not lin.strip().isdigit()
        )
        for p in paginas
    ]


def _sin_espacios(s: str) -> str:
    return re.sub(r"\s+", "", s).lower()


def _buscar(texto: str, titulo: str, desde: int = 0) -> int:
    """Posición de `titulo` en `texto[desde:]` sin importar espacios; -1 si no está."""
    objetivo = _sin_espacios(titulo)[:30]
    posiciones = [i for i, c in enumerate(texto) if not c.isspace() and i >= desde]
    i = "".join(texto[j] for j in posiciones).lower().find(objetivo)
    return posiciones[i] if i >= 0 else -1


def seccionar(paginas: list[str], indice: list[tuple[str, str, int | None]]):
    """Devuelve (número, título, página PDF 1-based, texto) por sección del índice."""
    # Las páginas impresas pueden no coincidir con las del PDF: se estima el desfase.
    desfases = collections.Counter()
    for _, titulo, pag in indice:
        for d in (0, 1, -1, 2, -2, 3, -3, 4, -4):  # solo el más cercano a 0 por título
            p = (pag or 0) - 1 + d
            if pag and 0 <= p < len(paginas) and _buscar(paginas[p], titulo) >= 0:
                desfases[d] += 1
                break
    desfase = desfases.most_common(1)[0][0] if desfases else 0

    inicios = []  # (página 0-based, posición en la página), siempre en orden
    ultima, ultima_pos = 0, 0
    for _, titulo, pag in indice:
        esperada = min(max((pag - 1 + desfase) if pag else ultima, ultima), len(paginas) - 1)
        # Primero cerca de la página del índice; si no, hacia adelante desde la sección anterior.
        candidatas = [esperada, esperada + 1, *range(ultima, len(paginas))]
        p, pos = esperada, 0
        for c in candidatas:
            if c < len(paginas):
                encontrada = _buscar(paginas[c], titulo, ultima_pos if c == ultima else 0)
                if encontrada >= 0:
                    p, pos = c, encontrada
                    break
        inicios.append((p, pos))
        ultima, ultima_pos = p, pos
    secciones = []
    for k, ((num, titulo, _), (p, pos)) in enumerate(zip(indice, inicios)):
        p2, pos2 = inicios[k + 1] if k + 1 < len(inicios) else (len(paginas) - 1, None)
        if p2 == p:
            texto = paginas[p][pos:pos2]
        else:
            texto = "\n".join([paginas[p][pos:], *paginas[p + 1 : p2], paginas[p2][:pos2]])
        secciones.append((num, titulo, p + 1, texto.strip()))
    return secciones


def trocear(texto: str, max_chars: int = MAX_CHARS) -> list[str]:
    """Parte el texto en trozos de hasta `max_chars`, cortando entre líneas."""
    trozos, actual = [], ""
    for linea in texto.splitlines():
        if actual and len(actual) + len(linea) + 1 > max_chars:
            trozos.append(actual)
            actual = ""
        actual = f"{actual}\n{linea}" if actual else linea
    if actual:
        trozos.append(actual)
    return trozos


def procesar(pdf: Path, guia: dict) -> list[dict]:
    doc = pymupdf.open(pdf)
    # Sin sort=True: reordenar desarma los títulos con letra capitular de las guías viejas.
    crudas = [p.get_text() for p in doc]
    pag_indice = [i for i, t in enumerate(crudas[:10]) if LIDER.search(t)]
    indice = leer_indice("\n".join(crudas[i] for i in pag_indice))
    paginas = limpiar_paginas(crudas)
    for i in pag_indice:
        paginas[i] = ""  # que el índice mismo no cuente como sección
    chunks = []
    for k, (num, titulo, pagina, texto) in enumerate(seccionar(paginas, indice)):
        if OMITIR.search(titulo):
            continue
        trozos = [t for t in trocear(texto) if len(t) >= 50]  # los más cortos son títulos sueltos
        for j, trozo in enumerate(trozos):
            chunks.append(
                {
                    "id": f"{guia['clave']}#{k}#{j}",
                    "clave": guia["clave"],
                    "guia": guia["titulo"],
                    "actualizacion": int(guia["actualizacion"]),
                    "nivel_atencion": guia["nivel_atencion"],
                    "poblacion": guia["poblacion"],
                    "seccion": f"{num} {titulo}".strip(),
                    "pagina": pagina,
                    "texto": trozo,
                }
            )
    return chunks


def main() -> None:
    with open(DATA / "gpc.csv", encoding="utf-8") as f:
        guias = list(csv.DictReader(f))
    with open(DATA / "chunks.jsonl", "w", encoding="utf-8") as out:
        for g in guias:
            chunks = procesar(DATA / "pdf" / f"{g['clave']}.pdf", g)
            secciones = len({c["seccion"] for c in chunks})
            print(f"{g['clave']:16} {secciones:3} secciones {len(chunks):4} trozos")
            out.writelines(json.dumps(c, ensure_ascii=False) + "\n" for c in chunks)


if __name__ == "__main__":
    main()
