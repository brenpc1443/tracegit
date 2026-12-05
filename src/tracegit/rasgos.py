"""Rasgos temporales deterministas (PLAN.md §5). Se calculan con código; el modelo solo los interpreta."""
from datetime import datetime
from statistics import median

HUECO_SESION_H = 2        # más de 2 h sin commits abre otra sesión de trabajo
MIN_COMMITS = 3           # con menos: "evidencia insuficiente"
UMBRAL_CONCENTRACION = 0.5


def _f(texto):
    return datetime.fromisoformat(texto)


def calcular(commits: list[dict]) -> dict:
    """`commits` viene en orden del grafo de git (el más antiguo primero)."""
    if not commits:
        return {"n_commits": 0, "evidencia_suficiente": False, "senales_alerta": []}
    fechas = [_f(c["fecha"]) for c in commits]
    ordenadas = sorted(fechas)
    # Líneas propias: se ignoran los archivos excluidos (lockfiles, generados, binarios)
    lineas = [sum(a["mas"] + a["menos"] for a in c["archivos"] if not a["excluido"]) for c in commits]
    total = sum(lineas)
    mas = sum(a["mas"] for c in commits for a in c["archivos"] if not a["excluido"])
    menos = sum(a["menos"] for c in commits for a in c["archivos"] if not a["excluido"])
    sesiones = 1 + sum((b - a).total_seconds() > HUECO_SESION_H * 3600 for a, b in zip(ordenadas, ordenadas[1:]))
    i_mayor = max(range(len(commits)), key=lambda i: lineas[i])
    reescritos = [c["sha"] for c in commits
                  if abs((_f(c["fecha_commit"]) - _f(c["fecha"])).total_seconds()) > 3600]
    desordenados = [commits[i]["sha"] for i in range(1, len(commits)) if fechas[i] < fechas[i - 1]]
    autores = {}
    for c, n in zip(commits, lineas):
        a = autores.setdefault(c["autor"], {"commits": 0, "lineas": 0})
        a["commits"] += 1
        a["lineas"] += n

    r = {"n_commits": len(commits), "evidencia_suficiente": len(commits) >= MIN_COMMITS,
         "primer_commit": ordenadas[0].isoformat(), "ultimo_commit": ordenadas[-1].isoformat(),
         "dias_activos": len({f.date() for f in fechas}), "sesiones": sesiones,
         "lineas_agregadas": mas, "lineas_borradas": menos,
         "proporcion_borrado": round(menos / mas, 3) if mas else 0.0,
         "mediana_lineas_commit": median(lineas),
         "commit_mayor": commits[i_mayor]["sha"],
         "proporcion_commit_mayor": round(lineas[i_mayor] / total, 3) if total else 0.0,
         "commits_fecha_reescrita": reescritos, "commits_fecha_desordenada": desordenados, "autores": autores}

    # Señales: hechos medidos que conviene preguntar. No son un veredicto de autoría.
    senales = []
    if r["evidencia_suficiente"] and r["proporcion_commit_mayor"] > UMBRAL_CONCENTRACION:
        senales.append({"tipo": "concentracion", "commits": [r["commit_mayor"]],
                        "texto": f"Un solo commit reúne el {r['proporcion_commit_mayor']:.0%} de las líneas cambiadas."})
    if reescritos:
        senales.append({"tipo": "fecha_reescrita", "commits": reescritos[:10],
                        "texto": f"{len(reescritos)} commits tienen fecha de autor y de commit separadas por más de 1 h "
                                 "(ocurre con rebase, amend o cherry-pick)."})
    if desordenados:
        senales.append({"tipo": "fecha_desordenada", "commits": desordenados[:10],
                        "texto": f"{len(desordenados)} commits tienen una fecha anterior a la del commit previo."})
    r["senales_alerta"] = senales
    return r
