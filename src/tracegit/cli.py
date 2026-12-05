"""Línea de comandos.

  python -m tracegit.cli preparar <url o ruta> [--corte SHA]   lee el repo, recupera evidencia, crea el paquete
  python -m tracegit.cli enviar <nombre>                        sube el paquete al dataset privado de HF
  python -m tracegit.cli traer <nombre>                         baja el resultado generado en Colab
"""
import argparse
import json
import re
import shutil

from . import REPO_HUB, SALIDAS
from . import ingesta, rag, rasgos
from formatear import cargar_tokenizer, instruccion
from comun import SYSTEM

# Una consulta de recuperación por sección del informe
SECCIONES = [
    ("Inicio y estructura del proyecto", "creación inicial del proyecto, estructura de carpetas y configuración"),
    ("Desarrollo de funcionalidades", "nuevas funciones, clases y características agregadas"),
    ("Correcciones y reescrituras", "corrección de errores, arreglos, código borrado o reescrito"),
    ("Pruebas y documentación", "pruebas, tests, README y documentación"),
]
K = 8


def idioma_repo(commits) -> str:
    """Idioma predominante de los mensajes. Si no se puede decidir: español (notebooks/v2/README.md)."""
    es = set("de la el los las para con por se del una que en agrega actualiza corrige añade".split())
    en = set("the to of and for with add added fix fixed update remove from in is".split())
    p = [w for c in commits for w in re.findall(r"[a-záéíóúñ]+", c["mensaje"].lower())]
    return "en" if sum(w in en for w in p) > sum(w in es for w in p) else "es"


def preparar(origen: str, corte: str, modelo=None) -> dict:
    repo = ingesta.leer_commits(origen, corte)
    tok = cargar_tokenizer()
    for c in repo["commits"]:
        c["instruccion"] = instruccion(tok, c)[0] if any(a["diff"].strip() for a in c["archivos"]) else None
    indice = rag.Indice(repo["commits"], modelo=modelo)
    orden = {c["sha"]: i for i, c in enumerate(repo["commits"])}
    extra = rasgos.calcular(repo["commits"])
    evidencia = []
    for titulo, consulta in SECCIONES:
        shas = indice.buscar(consulta, K)
        evidencia.append({"titulo": titulo, "consulta": consulta, "commits": sorted(shas, key=orden.get)})
    return repo | {"idioma": idioma_repo(repo["commits"]), "system_map": SYSTEM,
                   "rasgos": extra, "evidencia": evidencia}


def main():
    ap = argparse.ArgumentParser(prog="tracegit")
    sub = ap.add_subparsers(dest="orden", required=True)
    p = sub.add_parser("preparar")
    p.add_argument("origen")
    p.add_argument("--corte", default="HEAD")
    for nombre in ("enviar", "traer"):
        sub.add_parser(nombre).add_argument("nombre")
    a = ap.parse_args()

    if a.orden == "preparar":
        paquete = preparar(a.origen, a.corte)
        destino = SALIDAS / paquete["nombre"]
        destino.mkdir(parents=True, exist_ok=True)
        (destino / "paquete.json").write_text(json.dumps(paquete, ensure_ascii=False), encoding="utf-8")
        print(f"{paquete['nombre']}: {len(paquete['commits'])} de {paquete['commits_totales']} commits, "
              f"corte {paquete['corte'][:7]}, idioma {paquete['idioma']}")
        print("Paquete:", destino / "paquete.json")
        return

    from huggingface_hub import HfApi, hf_hub_download
    carpeta = SALIDAS / a.nombre
    if a.orden == "enviar":
        api = HfApi()
        api.create_repo(REPO_HUB, repo_type="dataset", private=True, exist_ok=True)
        if not api.dataset_info(REPO_HUB).private:
            raise SystemExit(f"{REPO_HUB} es público: no se sube código de repositorios a un dataset público.")
        api.upload_file(path_or_fileobj=str(carpeta / "paquete.json"), path_in_repo=f"{a.nombre}/paquete.json",
                        repo_id=REPO_HUB, repo_type="dataset")
        print(f"Subido a {REPO_HUB}/{a.nombre}/paquete.json")
    else:
        ruta = hf_hub_download(REPO_HUB, f"{a.nombre}/resultado.json", repo_type="dataset", force_download=True)
        carpeta.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ruta, carpeta / "resultado.json")
        print("Guardado en", carpeta / "resultado.json")


if __name__ == "__main__":
    main()
