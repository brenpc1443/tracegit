"""Interfaz mínima de TraceGit.  Ejecutar:  streamlit run app.py"""
import json
import sys
from pathlib import Path

import pandas as pd
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))
from tracegit import SALIDAS, rag  # noqa: E402
from tracegit.verificador import verificar_informe  # noqa: E402

ETIQUETAS = {"respaldada": ":green[cita verificada]", "sin_cita": ":red[sin cita]",
             "commit_inexistente": ":red[cita un commit que no existe]",
             "identificador_no_encontrado": ":orange[menciona algo que no está en los commits citados]"}

st.set_page_config(page_title="TraceGit", layout="wide")
st.title("TraceGit")
st.warning("Informe de proceso generado con IA. **No es un dictamen de autoría**: la decisión es del docente.")


@st.cache_data
def cargar(ruta: str, _mtime: float):
    return json.loads(Path(ruta).read_text(encoding="utf-8"))


@st.cache_resource
def modelo_e5():
    return rag.E5()


@st.cache_resource
def indice(nombre: str, corte: str, _commits, _descripciones):
    return rag.Indice(_commits, _descripciones, modelo=modelo_e5())


repos = sorted(p.parent.name for p in SALIDAS.glob("*/paquete.json"))
if not repos:
    st.info("No hay repositorios preparados. Ejecuta:  python -m tracegit.cli preparar <url>")
    st.stop()

nombre = st.sidebar.selectbox("Repositorio", repos)
ruta = SALIDAS / nombre / "paquete.json"
paquete = cargar(str(ruta), ruta.stat().st_mtime)
ruta_res = SALIDAS / nombre / "resultado.json"
resultado = cargar(str(ruta_res), ruta_res.stat().st_mtime) if ruta_res.exists() else None
if resultado and resultado["corte"] != paquete["corte"]:
    st.sidebar.error("El resultado guardado es de otro commit de corte: no se muestra.")
    resultado = None

commits = paquete["commits"]
por_sha = {c["sha"]: c for c in commits}
descripciones = resultado["descripciones"] if resultado else {}
r = paquete["rasgos"]
st.sidebar.caption(f"Corte: `{paquete['corte'][:7]}` · {len(commits)} de {paquete['commits_totales']} commits")
if resultado:
    m = resultado["modelo"]
    st.sidebar.caption(f"Generado antes de esta sesión, en Colab ({resultado['fecha']}).\n\n"
                       f"Modelo: {m['base']} · adaptador: {m['adaptador']}")


def mostrar_commits(shas, clave):
    for sha in shas:
        c = por_sha[sha]
        with st.expander(f"{sha[:7]} · {c['fecha'][:16]} · {c['mensaje'].splitlines()[0][:80] if c['mensaje'] else ''}"):
            st.caption(f"{c['autor']} · +{c['mas']} −{c['menos']}")
            if descripciones.get(sha):
                st.write("Descripción del modelo:", descripciones[sha])
            for a in c["archivos"]:
                st.text(f"{a['tipo']} {a['ruta']} (+{a['mas']} −{a['menos']})" + (" [omitido]" if a["excluido"] else ""))
                if a["diff"]:
                    st.code(a["diff"], language="diff")


informe_tab, tiempo_tab, buscar_tab = st.tabs(["Informe", "Línea de tiempo", "Buscar evidencia"])

with informe_tab:
    columnas = st.columns(4)
    columnas[0].metric("Commits", r["n_commits"])
    columnas[1].metric("Días activos", r.get("dias_activos", 0))
    columnas[2].metric("Sesiones de trabajo", r.get("sesiones", 0))
    columnas[3].metric("Mayor commit (% de líneas)", f"{r.get('proporcion_commit_mayor', 0):.0%}")

    st.subheader("Señales para preguntar")
    st.caption("Calculadas con reglas sobre el historial, sin IA. Una señal no implica una falta.")
    if not r["senales_alerta"]:
        st.write("Ninguna.")
    for i, s in enumerate(r["senales_alerta"]):
        st.write(s["texto"])
        mostrar_commits(s["commits"][:3], f"senal{i}")

    if not r["evidencia_suficiente"]:
        st.error("Evidencia insuficiente: el historial es demasiado corto para describir un proceso.")
    elif not resultado:
        st.info("Falta el resultado del modelo. Genera el informe en Colab y ejecuta `tracegit.cli traer`.")
    else:
        informe = verificar_informe(resultado["informe"], commits)
        met = informe["metricas"]
        if met["total"]:
            st.caption(f"Verificador: {met['respaldada']} de {met['total']} elementos con cita verificada. "
                       "Se comprueba que la cita sea trazable, no que la frase sea correcta.")
        for i, s in enumerate(informe["secciones"]):
            st.subheader(s["titulo"])
            if not s["afirmaciones"]:
                st.write("El modelo no produjo afirmaciones para esta sección.")
            for j, a in enumerate(s["afirmaciones"]):
                st.markdown(f"- {a['texto']} — {ETIQUETAS[a['estado']]}")
                mostrar_commits(a["commits"], f"a{i}-{j}")
        st.subheader("Preguntas orales")
        for j, p in enumerate(informe["preguntas"]):
            st.markdown(f"{j + 1}. {p['texto']} — {ETIQUETAS[p['estado']]}")
            mostrar_commits(p["commits"], f"p{j}")
        st.subheader("Notas del docente")
        archivo_notas = SALIDAS / nombre / "notas.txt"
        notas = st.text_area("Se guardan solo en este equipo.",
                             archivo_notas.read_text(encoding="utf-8") if archivo_notas.exists() else "",
                             key=f"notas-{nombre}")
        if st.button("Guardar notas"):
            archivo_notas.write_text(notas, encoding="utf-8")
            st.success("Guardadas.")

with tiempo_tab:
    tabla = pd.DataFrame([{"orden": i + 1, "commit": c["sha"][:7], "fecha": c["fecha"][:16], "autor": c["autor"],
                           "agregadas": c["mas"], "borradas": c["menos"],
                           "mensaje": c["mensaje"].splitlines()[0] if c["mensaje"] else ""}
                          for i, c in enumerate(commits)])
    st.bar_chart(tabla, x="orden", y=["agregadas", "borradas"])
    st.dataframe(tabla, hide_index=True)

with buscar_tab:
    consulta = st.text_input("¿Qué quieres encontrar en el historial?", placeholder="manejo de errores")
    if consulta:
        with st.spinner("Buscando (la primera vez indexa el repositorio)..."):
            hallados = indice(nombre, paquete["corte"], commits, descripciones).buscar(consulta, 5)
        mostrar_commits(hallados, "busqueda")
