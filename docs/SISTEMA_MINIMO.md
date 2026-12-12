# Sistema mínimo (05-12-2026)

Versión reducida de `PLAN.md` §5 para la sustentación. El modelo no corre en la laptop: se genera antes en Colab T4.

```
laptop  preparar  leer commits hasta el corte → seudonimizar → rasgos → recuperar evidencia por sección → paquete.json
laptop  enviar    paquete.json → dataset privado brenpc/tracegit-demo
Colab   03        map (adaptador) por commit → síntesis y preguntas (modelo sin adaptador) → resultado.json
laptop  traer     resultado.json
laptop  app.py    verificador de citas → informe, línea de tiempo y búsqueda
```

## Qué hace cada módulo

| Archivo | Función |
|---|---|
| `src/tracegit/ingesta.py` | commits sin merge ancestros del corte (grafo de git); autor como HMAC con sal local; secretos y correos fuera; `.env` y llaves se omiten |
| `src/tracegit/rasgos.py` | cadencia, sesiones, concentración y fechas reescritas; señales por reglas, sin modelo |
| `src/tracegit/rag.py` | e5-small @ 614241f en ONNX (búsqueda exacta) + BM25, fusión RRF (k = 60), en memoria |
| `src/tracegit/verificador.py` | cada cita existe y los identificadores mencionados aparecen en los commits citados |
| `src/tracegit/cli.py` | `preparar`, `enviar`, `traer` |
| `app.py` | interfaz en Streamlit |

El prompt del paso *map* usa el mismo `dataset/formatear.py` del entrenamiento.

## Diferencias con el plan (declararlas en la sustentación)

- Informe **pregenerado** en Colab; no hay Ollama ni GGUF.
- Índice en memoria; no hay Neon ni pgvector.
- La recuperación por sección usa mensaje, rutas y diff; las descripciones del modelo solo entran en la búsqueda de la app.
- Streamlit; no hay web en Next.js.
- Sin ablaciones ni repositorios controlados.
- Máximo 300 commits por repositorio (los más recientes antes del corte).
- El verificador comprueba trazabilidad, no que la afirmación sea verdadera.
- `senales_alerta` sale de reglas deterministas, no del modelo.

## Uso (PowerShell, desde `tracegit/`)

```powershell
pip install -r requirements.txt
$env:PYTHONPATH = "src"
python -m tracegit.cli preparar https://github.com/usuario/repo      # opcional: --corte <SHA>
python -m tracegit.cli enviar repo
# Colab: notebooks/03_demo_informe.ipynb con NOMBRES = ["repo"]
python -m tracegit.cli traer repo
streamlit run app.py
python tests/test_sistema.py
```

A Hugging Face solo se suben repositorios públicos o de práctica.

## Backend API y frontend

La aplicación Streamlit conserva la vista de informes locales y permite iniciar un análisis nuevo por URL de GitHub y SHA de corte. El backend FastAPI carga Gemma 4 + el adaptador v2 en Colab T4; el análisis completo y sus límites están documentados en [`backend/README.md`](../backend/README.md). El notebook de conexión es [`notebooks/backend_api_colab.ipynb`](../notebooks/backend_api_colab.ipynb).

La API acepta únicamente repositorios públicos de GitHub, requiere un Bearer token temporal y procesa un análisis a la vez. El túnel es efímero; no constituye un servicio de producción.
La interfaz permite descargar el informe y sus citas verificadas en formato JSON antes de que termine la sesión temporal de Colab.
