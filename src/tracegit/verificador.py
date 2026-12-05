"""Verificador de citas (PLAN.md §5, paso 8): el hash existe y su commit contiene los identificadores citados.

Comprueba que la cita sea trazable, no que la afirmación sea verdadera: eso lo revisa el docente.
"""
import re

# Identificadores: entre backticks, rutas o archivos, snake_case, camelCase y llamadas f()
RE_IDENTIFICADOR = re.compile(
    r"`([^`\n]{2,80})`"
    r"|\b([\w./-]+\.(?:py|js|jsx|ts|tsx|java|md|json|html|css|yml|yaml|toml|ipynb|sql|sh|txt|csv))\b"
    r"|\b([a-z0-9]+(?:_[a-z0-9]+)+)\b"
    r"|\b([a-z]+(?:[A-Z][a-z0-9]*)+)\b"
    r"|\b([A-Za-z_]\w+)\(\)")

ESTADOS = ("respaldada", "sin_cita", "commit_inexistente", "identificador_no_encontrado")


def identificadores(texto: str) -> list[str]:
    hallados = (next(g for g in m.groups() if g) for m in RE_IDENTIFICADOR.finditer(texto))
    return list(dict.fromkeys(i.strip().removesuffix("()") for i in hallados))


def resolver(cita: str, shas: list[str]) -> str | None:
    cita = str(cita).strip().lower()
    if len(cita) < 7:
        return None
    candidatos = [s for s in shas if s.startswith(cita)]
    return candidatos[0] if len(candidatos) == 1 else None


def contenido(c: dict) -> str:
    return "\n".join([c["mensaje"]] + [a["ruta"] + "\n" + a["diff"] for a in c["archivos"]]).lower()


def verificar(texto: str, citas: list, commits: list[dict]) -> dict:
    por_sha = {c["sha"]: c for c in commits}
    res = [resolver(x, list(por_sha)) for x in citas]
    validos = [s for s in res if s]
    inexistentes = [str(x) for x, s in zip(citas, res) if not s]
    base = {"commits": validos, "citas_invalidas": inexistentes, "faltantes": []}
    if not citas:
        return base | {"estado": "sin_cita"}
    if inexistentes:
        return base | {"estado": "commit_inexistente"}
    fuente = "\n".join(contenido(por_sha[s]) for s in validos)
    # Un hash escrito dentro del texto no es un identificador del código
    faltan = [i for i in identificadores(texto)
              if i.lower() not in fuente and not resolver(i, list(por_sha))]
    return base | {"faltantes": faltan, "estado": "identificador_no_encontrado" if faltan else "respaldada"}


def verificar_informe(informe: dict, commits: list[dict]) -> dict:
    """Anota cada afirmación y pregunta con su estado y devuelve las métricas de citas."""
    secciones = [{"titulo": s["titulo"], "afirmaciones": [
        a | verificar(a["texto"], a.get("citas", []), commits) for a in s["afirmaciones"]]}
        for s in informe.get("secciones", [])]
    preguntas = [p | verificar(p["texto"], p.get("citas", []), commits) for p in informe.get("preguntas", [])]
    items = [a for s in secciones for a in s["afirmaciones"]] + preguntas
    conteo = {e: sum(i["estado"] == e for i in items) for e in ESTADOS}
    return {"secciones": secciones, "preguntas": preguntas,
            "metricas": {"total": len(items), **conteo,
                         "precision_citas": round(conteo["respaldada"] / len(items), 3) if items else None}}
