import hashlib

import pytest

from guiaclinica.descargar_gpc import descargar


def test_guarda_si_el_hash_coincide_y_no_repite(tmp_path):
    origen = tmp_path / "origen.pdf"
    origen.write_bytes(b"%PDF-contenido")
    sha = hashlib.sha256(b"%PDF-contenido").hexdigest()
    destino = tmp_path / "pdf" / "X.pdf"

    assert descargar(origen.as_uri(), sha, destino) is True
    assert destino.read_bytes() == b"%PDF-contenido"
    assert descargar(origen.as_uri(), sha, destino) is False


def test_rechaza_hash_distinto_sin_guardar(tmp_path):
    origen = tmp_path / "origen.pdf"
    origen.write_bytes(b"%PDF-cortado")
    destino = tmp_path / "X.pdf"

    with pytest.raises(ValueError, match="sha256"):
        descargar(origen.as_uri(), "0" * 64, destino)
    assert not destino.exists()
