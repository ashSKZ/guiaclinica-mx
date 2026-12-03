"""Embeddings con BAAI/bge-m3 (local, multilingüe, 1024 dimensiones)."""

from functools import cache

MODELO = "BAAI/bge-m3"
DIM = 1024


@cache
def _modelo():
    # Import lento (carga torch): solo cuando de verdad se necesita el modelo.
    from sentence_transformers import SentenceTransformer

    return SentenceTransformer(MODELO)


def embeber(textos: list[str], mostrar_progreso: bool = False) -> list[list[float]]:
    """Vectores normalizados, para comparar con distancia coseno."""
    return _modelo().encode(
        textos, normalize_embeddings=True, show_progress_bar=mostrar_progreso, batch_size=8
    )
