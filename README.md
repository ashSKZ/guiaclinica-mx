# GuíaClínica MX

Copiloto de consulta sobre las Guías de Práctica Clínica (GPC) del Catálogo Maestro de CENETEC, para médicos y estudiantes de medicina. Responde citando la guía (clave, sección y nivel de evidencia), calcula escalas clínicas con herramientas deterministas y se niega a diagnosticar casos personales o a dar dosis.

> Herramienta de consulta para profesionales; no sustituye el juicio clínico.

**Alcance del MVP:** 10–15 GPC de enfermedades respiratorias de primer y segundo nivel.

**Datos:** CENETEC desapareció en 2025 y su catálogo ya no está en línea (el dominio `cenetec-difusion.com` ahora es de otro dueño). Las 12 guías de [data/gpc.csv](data/gpc.csv) se descargan de copias archivadas en la Wayback Machine (y una de gob.mx), y cada PDF se verifica con su sha256:

```
uv run python -m guiaclinica.descargar_gpc
```

## Roadmap

Tres ramas en secuencia, cada una dividida en commits. Se integran a `main` con merge commit o rebase (sin squash). Sin fechas fijas: una rama se cierra cuando se cumple su criterio de terminado.

Pendientes fuera del código:
- [ ] Activar Azure for Students (antes del 18 dic)
- [ ] Clave de la API de Gemini
- [ ] Conseguir a la persona con formación médica para la evaluación humana

### `main`
- [x] `chore: scaffold con uv (py3.12, ruff, pytest), .gitignore (data/, .env) y .env.example`

### Rama 1: `feat/rag-base` (Hito 1, RAG básico)
**Terminada cuando:** la CLI responde con una cita correcta (clave GPC y sección) y el CI pasa en verde.

- [x] `chore: docker-compose con postgres + pgvector`
- [x] `ci: github actions con ruff y pytest`
- [x] `data: catálogo de GPC respiratorias (csv: clave, título, año, nivel) + script de descarga`
- [ ] `feat(ingesta): extracción con pymupdf y división por secciones, con metadatos y tablas como texto`
- [ ] `feat(db): esquema de chunks (vector + tsvector) y carga de embeddings bge-m3`
- [ ] `feat(busqueda): semántica + palabras + RRF, filtrable por guía y nivel`
- [ ] `feat(busqueda): re-ranking con bge-reranker-v2-m3`
- [ ] `feat: CLI pregunta → respuesta con cita (Gemini)`

### Rama 2: `feat/agente-eval` (Hitos 2 y 3, agente, seguridad y evaluación)
**Terminada cuando:** `eval/results.json` tiene todas las métricas, incluida la comparación con la evaluación humana.

- [ ] `feat(tools): calcular_curb65 y calcular_qsofa + pytest` (criterios verificados contra la GPC)
- [ ] `data: carga del CNIS 2025 (solo medicamentos, sin dosis, con fecha de versión)`
- [ ] `feat(tools): consultar_cnis`
- [ ] `feat(agente): respuesta estructurada en Pydantic (texto, citas, evidencia, aviso)`
- [ ] `feat(agente): grafo LangGraph con las herramientas`
- [ ] `feat(seguridad): guardrail de entrada (dosis, diagnóstico personal, fuera de tema, injection, signos de alarma)`
- [ ] `eval: dataset de 60 preguntas (40 respondibles / 10 rechazos / 10 "no lo sé")`
- [ ] `eval: Recall@5 y MRR con y sin re-ranking`
- [ ] `eval: citas, rechazos, "no lo sé" y fidelidad con LLM juez → eval/results.json`
- [ ] `eval: plantilla de evaluación humana (20 respuestas) y comparación con el juez`

### Rama 3: `feat/produccion` (Hito 4, producción)
**Terminada cuando:** está desplegado en Azure, el MCP funciona en Claude Desktop y el README tiene los números reales.

- [ ] `feat(api): FastAPI /ask y /health`
- [ ] `feat(ui): demo en Gradio`
- [ ] `feat(mcp): servidor FastMCP con las mismas herramientas`
- [ ] `feat(obs): logs JSON de latencia, tokens y costo`
- [ ] `ci: evaluación rápida de 10 preguntas (3 de seguridad) en cada push`
- [ ] `build: Dockerfile + despliegue en Azure Container Apps`
- [ ] `docs: README en inglés (diagrama, métricas, GIF, limitaciones, aviso médico)`

### Riesgos conocidos
- **Memoria en Azure:** bge-m3 y el reranker pesan unos 2 GB cada uno. Medir el uso de RAM y el arranque en frío antes de la rama 3.
- **Límites del nivel gratuito de Gemini:** la evaluación completa y el CI pueden toparse con los límites de uso. Espaciar las llamadas y reintentar.
- **Evaluación humana:** depende de otra persona; es lo más probable que retrase el cierre de la rama 2.
