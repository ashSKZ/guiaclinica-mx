from guiaclinica.ingesta import leer_indice, limpiar_paginas, seccionar, trocear


def test_leer_indice_con_lideres_numeros_partidos_y_sin_pagina():
    texto = """Encabezado de la guía
ÍNDICE
1. Clasificación ................................ 5
3. 2.
Actualización del año 2010 al 2016 .............. 10
4. Evidencias y recomendaciones ……………………………… .
4.1. Diagnóstico ................... 12
Glosario ........................ 30
"""
    assert leer_indice(texto) == [
        ("1", "Clasificación", 5),
        ("3.2", "Actualización del año 2010 al 2016", 10),
        ("4", "Evidencias y recomendaciones", None),
        ("4.1", "Diagnóstico", 12),
        ("", "Glosario", 30),
    ]


def test_limpiar_quita_encabezados_repetidos_y_numeros_de_pagina():
    paginas = [f"Título de la guía\n{i}\ncontenido {i}\nE" for i in range(10)]
    limpias = limpiar_paginas(paginas)
    assert limpias[3] == "contenido 3\nE"  # "E" (marcador de evidencia) se conserva


def test_seccionar_corta_donde_empieza_cada_titulo():
    paginas = ["", "1 Intro\ntexto a\n2 Diagnóstico\ntexto b", "más b", "3 Tratamiento\ntexto c"]
    indice = [("1", "Intro", 2), ("2", "Diagnóstico", 2), ("3", "Tratamiento", None)]
    secciones = seccionar(paginas, indice)
    assert [(s[0], s[2]) for s in secciones] == [("1", 2), ("2", 2), ("3", 4)]
    assert "texto a" in secciones[0][3] and "Diagnóstico" not in secciones[0][3]
    assert "texto b" in secciones[1][3] and "más b" in secciones[1][3]
    assert "texto c" in secciones[2][3]


def test_trocear_respeta_el_maximo_y_no_pierde_texto():
    texto = "\n".join(f"línea {i:03d}" for i in range(200))
    trozos = trocear(texto, max_chars=100)
    assert all(len(t) <= 100 for t in trozos)
    assert "\n".join(trozos) == texto
