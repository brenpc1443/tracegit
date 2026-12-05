"""Lectura del repositorio hasta el commit de corte, con seudonimización (PLAN.md §5, pasos 1 y 2)."""
import hashlib
import hmac
import os
import re
import secrets
import subprocess
from pathlib import Path

from pydriller import Repository

from . import SALIDAS
from comun import CACHE_CLONES, MAX_CHARS_DIFF_ARCHIVO, archivo_excluido, depurar_privacidad, nfc

MAX_COMMITS = 300


def git(*args, cwd=None):
    r = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, encoding="utf-8",
                       errors="replace", timeout=600)
    if r.returncode != 0:
        raise RuntimeError(f"git {args[0]}: {r.stderr.strip()[:300]}")
    return r.stdout


def sal() -> bytes:
    """Sal local y secreta: sin ella no se puede revertir el seudónimo probando correos conocidos."""
    ruta = SALIDAS / ".sal"
    if not ruta.exists():
        ruta.parent.mkdir(parents=True, exist_ok=True)
        ruta.write_text(secrets.token_hex(32), encoding="ascii")
    return bytes.fromhex(ruta.read_text(encoding="ascii").strip())


def seudonimo(correo: str, clave: bytes) -> str:
    return "autor-" + hmac.new(clave, (correo or "").strip().lower().encode(), hashlib.sha256).hexdigest()[:6]


def preparar_clon(origen: str) -> Path:
    """Acepta una ruta local o una URL. Las URL se clonan (o actualizan) en D:."""
    if Path(origen).exists():
        return Path(origen)
    if not re.match(r"^https://[\w.-]+/[\w./-]+$", origen):
        raise ValueError("Se espera una ruta local o una URL https://")
    nombre = origen.rstrip("/").removesuffix(".git").split("/")[-2:]
    destino = CACHE_CLONES / "demo" / "__".join(nombre)
    if destino.exists():
        git("fetch", "--quiet", "origin", cwd=destino)
        git("reset", "--quiet", "--hard", "origin/HEAD", cwd=destino)
    else:
        destino.parent.mkdir(parents=True, exist_ok=True)
        git("clone", "--quiet", origen, str(destino))
    return destino


def leer_commits(origen: str, corte: str = "HEAD", maximo: int = MAX_COMMITS) -> dict:
    """Commits sin merge que son ancestros del corte (precedencia por el grafo de git, no por fechas)."""
    ruta = preparar_clon(origen)
    sha_corte = git("rev-parse", "--verify", "--end-of-options", f"{corte}^{{commit}}", cwd=ruta).strip()
    orden = git("rev-list", "--topo-order", "--reverse", "--no-merges", sha_corte, cwd=ruta).split()
    total = len(orden)
    orden = orden[-maximo:]
    posicion = {sha: i for i, sha in enumerate(orden)}
    clave = sal()
    commits = []
    for c in Repository(str(ruta), only_commits=orden).traverse_commits():
        archivos = []
        for mf in c.modified_files:
            ruta_arch = (mf.new_path or mf.old_path or mf.filename).replace("\\", "/")
            # .env y llaves nunca salen del equipo, aunque estén en el historial
            sensible = bool(re.search(r"(^|/)(\.env(\..*)?|id_rsa|id_ed25519|[^/]*\.(pem|key|p12))$", ruta_arch))
            excluido = sensible or archivo_excluido(ruta_arch)
            diff = "" if excluido else nfc(mf.diff or "")
            diff = depurar_privacidad(diff, menciones=False)
            archivos.append({"ruta": ruta_arch, "tipo": mf.change_type.name, "mas": mf.added_lines,
                             "menos": mf.deleted_lines, "excluido": excluido,
                             "diff": diff[:MAX_CHARS_DIFF_ARCHIVO],
                             "diff_recortado": len(diff) > MAX_CHARS_DIFF_ARCHIVO})
        commits.append({"sha": c.hash, "autor": seudonimo(c.author.email, clave),
                        "fecha": c.author_date.isoformat(), "fecha_commit": c.committer_date.isoformat(),
                        "mensaje": depurar_privacidad(nfc(c.msg).strip())[:600],
                        "mas": c.insertions, "menos": c.deletions, "archivos": archivos})
    commits.sort(key=lambda c: posicion[c["sha"]])
    nombre = origen.rstrip("/\\").replace("\\", "/").split("/")[-1].removesuffix(".git") or os.path.basename(ruta)
    return {"nombre": nombre, "origen": origen if origen.startswith("https://") else nombre,
            "corte": sha_corte, "commits_totales": total, "commits": commits}
