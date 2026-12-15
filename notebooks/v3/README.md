# Experimento TraceGit v3: entrenamiento de 4 épocas

Este experimento entrena un adaptador independiente desde el modelo base Gemma 4 E2B-it con la configuración de datos v2: dataset v1.1, idioma explícito y sobremuestreo del español ×1,5. El notebook crea y publica el adaptador en el repositorio privado `brenpc/tracegit-gemma4-e2b-lora-v3`.

## Alcance

- Entrena durante **4 épocas**; no continúa ni reemplaza el adaptador v2.
- Evalúa el modelo con `eval_loss` sobre un subconjunto fijo de 120 ejemplos de validación, cada 50 pasos y al final de cada época.
- Conserva el checkpoint con menor pérdida de validación y registra el historial en `registro_entrenamiento.json`.
- No genera predicciones ni modifica la evaluación de salidas ya existente para v2. La evaluación de generaciones de v3 requeriría una configuración posterior.
- Guarda checkpoints locales y los sube a `last-checkpoint` del repositorio privado v3 para reanudar si se interrumpe.

## Memoria: entra en una GPU de 8 GB

La versión anterior necesitaba ~11 GB de VRAM (pico medido en la T4). En una GPU de 8 GB, Windows desbordaba a memoria compartida (~15-30 s por ejemplo) o daba OOM. Cambios, sin alterar la pérdida que se optimiza:

| Cambio | Efecto medido (RTX 5060 Laptop, 8 GB) |
|---|---|
| `embed_tokens_per_layer` (2.350 M parámetros, bitsandbytes no la cuantiza) en la RAM | VRAM del modelo: 6,3 → 1,9 GB |
| `logits_to_keep` = respuesta más larga + 1: las 20 capas con KV compartido y el `lm_head` (262k tokens) procesan solo la respuesta | pérdida idéntica (10,1502 frente a 10,1511, bf16); pico de entrenamiento ~5 GB con lotes de 4 |
| bf16 si la GPU lo soporta (fp16 en T4); atención `eager` (SDPA da NaN con relleno en fp16 y la torre de audio no la admite) | sin pasos saltados por el `GradScaler` |
| Lote 4 × acumulación 4 (efectivo 16, igual que antes), relleno a la izquierda, lotes agrupados por longitud | ~0,65 s por ejemplo |
| `adamw_bnb_8bit` en vez de `paged_adamw_8bit` (la memoria paginada de CUDA no va bien en Windows) | — |

Prueba de 30 pasos con el calendario real: pérdida de entrenamiento 7,25 → 2,64 y `eval_loss` 3,16 en el paso 30 (el v2 tenía 3,12 en el paso 50). La reanudación desde un checkpoint local funciona.

## Resultado (15-12-2026, RTX 5060 Laptop)

964 pasos en 6,45 h (0,66 ejemplos/s sostenidos, la mitad de lo medido en la prueba corta), bf16, pico de VRAM 5,1 GB. Registro completo en [`eval/resultados/entrenamiento_v3_2026-12-15.json`](../../eval/resultados/entrenamiento_v3_2026-12-15.json).

| Época | Pérdida de entrenamiento (media) | `eval_loss` al cierre |
|---|---|---|
| 1 | 2,92 | **3,080** (mejor; paso 241) |
| 2 | 1,83 | 3,518 |
| 3 | 1,00 | 4,232 |
| 4 | 0,51 | 5,220 |

**Conclusión:** las épocas 2 a 4 sobreajustan. El adaptador publicado en `brenpc/tracegit-gemma4-e2b-lora-v3` es el checkpoint de la primera época (`load_best_model_at_end`), con `eval_loss` 3,080, sin mejora frente al v2 (3,037). La demo sigue con el v2; el v3 no se evaluó en generación.

## Ejecución

**Local (GPU NVIDIA con ≥ 6 GB libres, p. ej. RTX 5060 Laptop):** se necesita el entorno de `requirements.txt` más `torch` con CUDA, `transformers==5.23.0`, `peft==0.21.3`, `bitsandbytes==0.50.2` y `accelerate==1.16.0` (la celda 2 los instala). Iniciar sesión una vez con `hf auth login` (token con permiso de escritura), cerrar otros notebooks o apps que usen la GPU y ejecutar *Run All* en [01_entrenamiento_qlora_v3_4_epocas.ipynb](./01_entrenamiento_qlora_v3_4_epocas.ipynb). Los checkpoints quedan en `checkpoints/adaptador_v3` (ignorado por git). Tiempo medido: **~6,5 h** para las 4 épocas (964 pasos). Mantener la laptop enchufada y desactivar la suspensión.

**Colab T4:** el mismo notebook detecta Colab, usa fp16 y guarda en `/content/adaptador_v3`.

Si la sesión se interrumpe, ejecutar *Run All* otra vez: retoma desde el último checkpoint local o, si no hay, desde el de Hub. Si aparece un OOM, bajar a `BATCH, GRAD_ACCUM = 2, 8` en la celda de configuración (no mezclar con checkpoints de otro tamaño de lote: el notebook lo detecta y se detiene).
