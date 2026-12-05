"""Búsqueda híbrida local: e5-small (ONNX, exacta) + BM25, fusionadas con RRF (PLAN.md §4.4 y §4.5).

La versión mínima guarda el índice en memoria. Neon + pgvector queda como trabajo pendiente.
"""
import math
import re
from collections import Counter

import numpy as np
from huggingface_hub import hf_hub_download
from tokenizers import Tokenizer

from comun import CACHE_CLONES

EMBEDDINGS = {"repo": "intfloat/multilingual-e5-small", "revision": "614241f622f53c4eeff9890bdc4f31cfecc418b3"}
K_RRF = 60


class E5:
    def __init__(self):
        import onnxruntime as ort
        bajar = lambda f: hf_hub_download(EMBEDDINGS["repo"], f, revision=EMBEDDINGS["revision"],
                                          cache_dir=str(CACHE_CLONES / "modelos"))
        self.tok = Tokenizer.from_file(bajar("onnx/tokenizer.json"))
        self.tok.enable_truncation(512)
        self.sesion = ort.InferenceSession(bajar("onnx/model.onnx"), providers=["CPUExecutionProvider"])
        self.entradas = {e.name for e in self.sesion.get_inputs()}

    def __call__(self, textos: list[str], prefijo: str) -> np.ndarray:
        """`prefijo` es "query" o "passage", como exige la model card de e5."""
        salida = []
        for t in textos:                       # de a uno: sin relleno y con poca memoria
            e = self.tok.encode(f"{prefijo}: {t}")
            x = {"input_ids": np.array([e.ids], np.int64), "attention_mask": np.array([e.attention_mask], np.int64),
                 "token_type_ids": np.zeros((1, len(e.ids)), np.int64)}
            h = self.sesion.run(None, {k: v for k, v in x.items() if k in self.entradas})[0][0]
            v = h.mean(axis=0)
            salida.append(v / np.linalg.norm(v))
        return np.array(salida)


def palabras(texto: str) -> list[str]:
    # Parte identificadores: leerCommits y leer_commits dan "leer", "commits"
    texto = re.sub(r"([a-záéíóúñ])([A-Z])", r"\1 \2", texto)
    return [p for p in re.findall(r"[a-záéíóúñ0-9]+", texto.lower()) if len(p) > 1]


def bm25(consulta: str, docs: list[list[str]], k1=1.5, b=0.75) -> list[float]:
    n = len(docs)
    media = sum(map(len, docs)) / n if n else 0
    df = Counter(p for d in docs for p in set(d))
    puntajes = []
    for d in docs:
        tf, s = Counter(d), 0.0
        for p in set(palabras(consulta)):
            if tf[p]:
                idf = math.log(1 + (n - df[p] + 0.5) / (df[p] + 0.5))
                s += idf * tf[p] * (k1 + 1) / (tf[p] + k1 * (1 - b + b * len(d) / media))
        puntajes.append(s)
    return puntajes


def texto_commit(c: dict, descripcion: str = "") -> str:
    """Texto indexado de un commit: mensaje, descripción del modelo (si existe), rutas y líneas cambiadas."""
    cambios = [l[1:].strip() for a in c["archivos"] for l in a["diff"].splitlines()
               if l[:1] in "+-" and l[1:].strip()]
    return "\n".join([c["mensaje"], descripcion, " ".join(a["ruta"] for a in c["archivos"]), "\n".join(cambios)])


class Indice:
    def __init__(self, commits: list[dict], descripciones: dict | None = None, modelo: E5 | None = None):
        descripciones = descripciones or {}
        self.shas = [c["sha"] for c in commits]
        textos = [texto_commit(c, descripciones.get(c["sha"], "")) for c in commits]
        self.docs = [palabras(t) for t in textos]
        self.modelo = modelo or E5()
        self.vectores = self.modelo([t[:2000] for t in textos], "passage")

    def buscar(self, consulta: str, k: int = 8) -> list[str]:
        denso = self.vectores @ self.modelo([consulta], "query")[0]
        lexico = bm25(consulta, self.docs)
        fusion = np.zeros(len(self.shas))
        for puntajes, solo_positivos in ((denso, False), (lexico, True)):
            for rango, i in enumerate(sorted(range(len(self.shas)), key=lambda i: -puntajes[i])):
                if not solo_positivos or puntajes[i] > 0:
                    fusion[i] += 1 / (K_RRF + rango + 1)
        return [self.shas[i] for i in sorted(range(len(self.shas)), key=lambda i: -fusion[i])[:k]]
