# Experimento TraceGit v3: entrenamiento de 4 épocas

Este experimento entrena un adaptador independiente desde el modelo base Gemma 4 E2B-it con la configuración de datos v2: dataset v1.1, idioma explícito y sobremuestreo del español ×1,5. El notebook crea y publica el adaptador en el repositorio privado `brenpc/tracegit-gemma4-e2b-lora-v3`.

## Alcance

- Entrena durante **4 épocas**; no continúa ni reemplaza el adaptador v2.
- Evalúa el modelo con `eval_loss` sobre un subconjunto fijo de 120 ejemplos de validación, cada 50 pasos y al final de cada época.
- Conserva el checkpoint con menor pérdida de validación y registra el historial en `registro_entrenamiento.json`.
- No genera predicciones ni modifica la evaluación de salidas ya existente para v2. La evaluación de generaciones de v3 requeriría una configuración posterior.
- Usa `last-checkpoint` en el repositorio privado v3 para reanudar el entrenamiento si Colab se interrumpe.

Una época del entrenamiento v2 tomó aproximadamente 1,7 horas; cuatro épocas podrían requerir unas 6,8 horas. El tiempo real depende de Colab.

## Ejecución

Abrir [01_entrenamiento_qlora_v3_4_epocas.ipynb](./01_entrenamiento_qlora_v3_4_epocas.ipynb) con un runtime Colab T4, iniciar sesión en Hugging Face con permiso de escritura y ejecutar todas las celdas. Si la sesión se interrumpe, reconectar y ejecutar el notebook de nuevo para retomar desde el último checkpoint del repositorio v3.
