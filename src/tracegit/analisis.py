"""Orquestación del análisis, reutilizando la ingesta y recuperación de TraceGit."""
import json
import re
import time
from collections.abc import Callable

from . import cli
from .modelo import ADAPTADOR_V2, MODELO_BASE
from .verificador import verificar_informe

SYSTEM_INFORME = (
    "Eres un asistente que ayuda a un docente a revisar cómo se desarrolló un proyecto de programación. "
    "Usas únicamente la evidencia entregada. No juzgas quién escribió el código ni mencionas el uso de IA. "
    "Respondes solo con JSON válido, en español."
)
INSTR_IDIOMA = {
    "es": "Escribe el mensaje de commit en español.",
    "en": "Escribe el mensaje de commit en inglés.",
}


def evidencia_texto(paquete: dict, shas: list[str], descripciones: dict[str, str]) -> str:
    por_sha = {commit["sha"]: commit for commit in paquete["commits"]}
    bloques = []
    for sha in shas:
        commit = por_sha[sha]
        rutas = ", ".join(archivo["ruta"] for archivo in commit["archivos"][:10])
        cambios = "\n".join(
            archivo["diff"][:300] for archivo in commit["archivos"][:3] if archivo["diff"]
        )
        bloques.append(
            f"[{sha[:7]}] {commit['fecha'][:16]} (+{commit['mas']} -{commit['menos']})\n"
            f"Mensaje del autor: {commit['mensaje'][:200]}\n"
            f"Descripción: {descripciones.get(sha, '')[:300]}\n"
            f"Archivos: {rutas}\nFragmento:\n{cambios[:600]}"
        )
    return "\n\n".join(bloques)


def pedir_lista(
    generar: Callable,
    pedido: str,
    clave: str,
    fallos: list[dict],
    donde: str,
    maximo: int,
) -> list[dict]:
    mensajes = [{"role": "system", "content": SYSTEM_INFORME}, {"role": "user", "content": pedido}]
    salida = ""
    for _ in range(2):
        salida = generar(mensajes, 700, False)
        coincidencia = re.search(r"\{.*\}", salida, re.S)
        try:
            datos = json.loads(coincidencia.group(0))
            items = datos[clave]
            if not isinstance(items, list):
                raise TypeError(f"El campo {clave} no es una lista.")
            return [
                {
                    "texto": str(item["texto"]).strip(),
                    "citas": [str(cita).strip(" []") for cita in (item.get("citas") or [])],
                }
                for item in items
                if isinstance(item, dict) and str(item.get("texto", "")).strip()
            ][:maximo]
        except (AttributeError, KeyError, TypeError, ValueError):
            mensajes = mensajes[:2] + [
                {"role": "assistant", "content": salida},
                {"role": "user", "content": "Eso no es un JSON válido con ese formato. Repite solo el JSON."},
            ]
    fallos.append({"donde": donde, "salida": salida[:1500]})
    return []


class Analizador:
    def __init__(self, modelo):
        self.modelo = modelo

    def analizar(self, repo_url: str, corte: str, avanzar: Callable[[str, int, int], None]) -> dict:
        inicio = time.time()
        avanzar("Leyendo commits e indexando evidencia", 0, 0)
        paquete = cli.preparar(repo_url, corte)
        descripciones = {}
        system = paquete["system_map"] + " " + INSTR_IDIOMA[paquete["idioma"]]
        total = len(paquete["commits"])

        for indice, commit in enumerate(paquete["commits"], 1):
            avanzar("Describiendo cambios del historial", indice, total)
            if commit["instruccion"]:
                descripciones[commit["sha"]] = self.modelo.generar(
                    [
                        {"role": "system", "content": system},
                        {"role": "user", "content": commit["instruccion"]},
                    ],
                    128,
                )

        fallos, secciones, preguntas = [], [], []
        if paquete["rasgos"]["evidencia_suficiente"]:
            for indice, evidencia in enumerate(paquete["evidencia"], 1):
                avanzar("Redactando informe", indice, len(paquete["evidencia"]) + 1)
                pedido = (
                    f"Sección del informe: {evidencia['titulo']}\n\nEvidencia:\n"
                    f"{evidencia_texto(paquete, evidencia['commits'], descripciones)}\n\n"
                    "Escribe de 2 a 4 afirmaciones cortas sobre lo que muestra la evidencia para esta sección. "
                    "Cada una cita entre corchetes de 1 a 3 identificadores de commit de la evidencia. "
                    "Si la evidencia no dice nada sobre la sección, devuelve la lista vacía.\n"
                    'Formato: {"afirmaciones": [{"texto": "...", "citas": ["abc1234"]}]}'
                )
                secciones.append({
                    "titulo": evidencia["titulo"],
                    "afirmaciones": pedir_lista(
                        self.modelo.generar, pedido, "afirmaciones", fallos, evidencia["titulo"], 4
                    ),
                })

            shas = [sha for señal in paquete["rasgos"]["senales_alerta"] for sha in señal["commits"][:2]]
            shas += [sha for evidencia in paquete["evidencia"] for sha in evidencia["commits"][-3:]]
            shas = list(dict.fromkeys(shas))[:10]
            senales = "\n".join(
                f"- {señal['texto']} Commits: {', '.join(sha[:7] for sha in señal['commits'][:3])}"
                for señal in paquete["rasgos"]["senales_alerta"]
            ) or "- ninguna"
            pedido = (
                f"Hechos medidos:\n{senales}\n\nEvidencia:\n"
                f"{evidencia_texto(paquete, shas, descripciones)}\n\n"
                "Escribe 5 preguntas orales para que el estudiante explique sus decisiones. Cada pregunta trata "
                "de un cambio concreto, sin tono acusatorio, y cita su commit.\n"
                'Formato: {"preguntas": [{"texto": "...", "citas": ["abc1234"]}]}'
            )
            avanzar("Redactando preguntas orales", 1, 1)
            preguntas = pedir_lista(self.modelo.generar, pedido, "preguntas", fallos, "preguntas", 5)

        resultado = {
            "corte": paquete["corte"],
            "fecha": time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime()),
            "modelo": {
                "base": f"{MODELO_BASE['repo']}@{MODELO_BASE['revision'][:7]}",
                "adaptador": f"{ADAPTADOR_V2['repo']}@{ADAPTADOR_V2['revision'][:7]}",
                "sintesis": "base, sin adaptador",
            },
            "segundos": round(time.time() - inicio, 1),
            "descripciones": descripciones,
            "informe": {"secciones": secciones, "preguntas": preguntas},
            "fallos": fallos,
        }
        avanzar("Verificando citas y preparando resultado", 1, 1)
        informe_verificado = verificar_informe(resultado["informe"], paquete["commits"])
        citados = {
            sha
            for seccion in informe_verificado["secciones"]
            for afirmacion in seccion["afirmaciones"]
            for sha in afirmacion["commits"]
        }
        citados.update(
            sha for pregunta in informe_verificado["preguntas"] for sha in pregunta["commits"]
        )
        citados.update(
            sha for señal in paquete["rasgos"]["senales_alerta"] for sha in señal["commits"]
        )
        commits_ui = []
        for commit in paquete["commits"]:
            archivos = []
            if commit["sha"] in citados:
                archivos = [
                    {
                        campo: archivo[campo]
                        for campo in ("ruta", "tipo", "mas", "menos", "excluido", "diff")
                    }
                    for archivo in commit["archivos"]
                ]
            commits_ui.append({
                campo: commit[campo]
                for campo in ("sha", "autor", "fecha", "mensaje", "mas", "menos")
            } | {"archivos": archivos})
        paquete_ui = {
            "nombre": paquete["nombre"],
            "corte": paquete["corte"],
            "commits_totales": paquete["commits_totales"],
            "commits": commits_ui,
            "rasgos": paquete["rasgos"],
        }
        resultado["descripciones"] = {
            sha: descripcion for sha, descripcion in descripciones.items() if sha in citados
        }
        return {
            "paquete": paquete_ui,
            "resultado": resultado,
            "informe_verificado": informe_verificado,
        }
