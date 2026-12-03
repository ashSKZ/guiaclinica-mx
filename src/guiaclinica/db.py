"""Esquema en Postgres + pgvector y carga de data/chunks.jsonl con sus embeddings.

Uso: uv run python -m guiaclinica.db   (con `docker compose up -d` corriendo)
"""

import json
import os
from pathlib import Path

import psycopg
from pgvector.psycopg import register_vector

from guiaclinica.embeddings import DIM, embeber

DATA = Path(__file__).resolve().parents[2] / "data"
URL_LOCAL = "postgresql://guia:guia@localhost:5432/guiaclinica"  # la de docker-compose

ESQUEMA = f"""
CREATE EXTENSION IF NOT EXISTS vector;
CREATE EXTENSION IF NOT EXISTS unaccent;

-- Español sin acentos: "neumonia" encuentra "neumonía".
DO $$ BEGIN
  IF NOT EXISTS (SELECT 1 FROM pg_ts_config WHERE cfgname = 'es') THEN
    CREATE TEXT SEARCH CONFIGURATION es (COPY = spanish);
    ALTER TEXT SEARCH CONFIGURATION es
      ALTER MAPPING FOR hword, hword_part, word WITH unaccent, spanish_stem;
  END IF;
END $$;

CREATE TABLE IF NOT EXISTS chunks (
  id             text PRIMARY KEY,
  clave          text NOT NULL,
  guia           text NOT NULL,
  actualizacion  int  NOT NULL,
  nivel_atencion int[] NOT NULL,
  poblacion      text NOT NULL,
  seccion        text NOT NULL,
  pagina         int  NOT NULL,
  texto          text NOT NULL,
  embedding      vector({DIM}) NOT NULL,
  tsv tsvector GENERATED ALWAYS AS (to_tsvector('es', seccion || ' ' || texto)) STORED
);
CREATE INDEX IF NOT EXISTS chunks_tsv ON chunks USING gin (tsv);
-- shortcut: sin índice HNSW, la búsqueda vectorial es exacta; agregarlo con >50k trozos.
"""


def conectar() -> psycopg.Connection:
    conn = psycopg.connect(os.environ.get("DATABASE_URL", URL_LOCAL))
    conn.execute("CREATE EXTENSION IF NOT EXISTS vector")
    register_vector(conn)
    return conn


def texto_para_embeber(c: dict) -> str:
    # La guía y la sección dan contexto a trozos que por sí solos son ambiguos.
    return f"{c['guia']} | {c['seccion']}\n{c['texto']}"


def cargar() -> None:
    with open(DATA / "chunks.jsonl", encoding="utf-8") as f:
        chunks = [json.loads(linea) for linea in f]
    print(f"Calculando embeddings de {len(chunks)} trozos (CPU, tarda unos minutos)...")
    vectores = embeber([texto_para_embeber(c) for c in chunks], mostrar_progreso=True)
    with conectar() as conn:
        conn.execute(ESQUEMA)
        conn.execute("TRUNCATE chunks")  # recarga completa: los trozos se regeneran desde los PDF
        with conn.cursor() as cur:
            cur.executemany(
                "INSERT INTO chunks (id, clave, guia, actualizacion, nivel_atencion, poblacion,"
                " seccion, pagina, texto, embedding)"
                " VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)",
                [
                    (
                        c["id"],
                        c["clave"],
                        c["guia"],
                        c["actualizacion"],
                        [int(n) for n in c["nivel_atencion"].split(";")],
                        c["poblacion"],
                        c["seccion"],
                        c["pagina"],
                        c["texto"],
                        v,
                    )
                    for c, v in zip(chunks, vectores, strict=True)
                ],
            )
        total = conn.execute("SELECT count(*) FROM chunks").fetchone()[0]
    print(f"Cargados {total} trozos en Postgres.")


if __name__ == "__main__":
    cargar()
