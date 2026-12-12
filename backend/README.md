# Backend de TraceGit en Colab

La API carga Gemma 4 E2B-it y el adaptador v2 actual en una GPU T4. El frontend Streamlit continúa ejecutándose en la laptop y llama al backend mediante un túnel HTTPS temporal.

## Inicio

1. Abre [`notebooks/backend_api_colab.ipynb`](../notebooks/backend_api_colab.ipynb) en Colab T4. La rama indicada en su configuración debe incluir el backend. Ejecuta las celdas y proporciona un token de Hugging Face con permiso de lectura para el modelo base y el adaptador privado.
2. Genera un token de API aleatorio localmente, por ejemplo con `python -c "import secrets; print(secrets.token_urlsafe(32))"`. Pégalo en el prompt oculto del notebook. El token no se guarda en el código.
3. Copia la URL temporal `trycloudflare.com` que imprime el notebook.
4. En la laptop, instala las dependencias de `requirements.txt`, copia `.env.example` a `.env` y completa `TRACEGIT_API_URL` y `TRACEGIT_API_TOKEN` con los valores del runtime. La aplicación carga ese archivo al iniciar. Después ejecuta:

   ```powershell
   streamlit run app.py
   ```

5. También puedes pegar la URL y el token directamente en la barra lateral de Streamlit; el token aparece como campo oculto. Usa **Comprobar conexión** para confirmar que `/health` informa que el modelo está listo antes de iniciar el análisis.

## API

- `GET /health`: confirma si el proceso y el modelo están listos.
- `POST /api/jobs` (Bearer token): inicia un análisis y devuelve un identificador de trabajo. El cuerpo usa `repo_url` y `cutoff`.
- `GET /api/jobs/{id}` (Bearer token): devuelve estado, fase, progreso y, al terminar, el paquete, informe y citas verificadas.

Las descripciones de commits se generan con el adaptador v2 y el idioma del repositorio explícito; la síntesis del informe y las preguntas se generan con el modelo base, sin adaptador. El proceso sigue la ingesta, los rasgos, la recuperación y el verificador existentes.

## Límites del prototipo

- Solo admite URLs HTTPS de repositorios públicos `github.com` y cortes `HEAD` o SHA de commit (7–40 caracteres).
- Analiza como máximo 300 commits, de acuerdo con la ingesta actual.
- Ejecuta un trabajo a la vez. Los trabajos viven en memoria y se pierden al reiniciar Colab.
- El frontend permite descargar el informe verificado en JSON para conservarlo fuera de la sesión temporal.
- El túnel de Cloudflare y la sesión GPU son temporales; no es un despliegue permanente.
- No sube los paquetes ni los resultados a Hugging Face. Los datos del análisis permanecen en la memoria del backend y se devuelven al frontend.
- El adaptador v3 todavía no se usa; el backend queda fijado al adaptador v2 que ya existe.
- El verificador comprueba que las citas sean trazables, no que las afirmaciones sean verdaderas. TraceGit no detecta IA, no atribuye autoría ni califica.

No publiques el token API ni el token de Hugging Face. Quien tenga el token API puede solicitar análisis mientras el runtime esté activo.
