"""Interfaz mínima de TraceGit.  Ejecutar:  streamlit run app.py"""
import json
import os
import sys
import time
from pathlib import Path

import pandas as pd
import requests
import streamlit as st
from dotenv import load_dotenv

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))
from tracegit import SALIDAS, rag  # noqa: E402
from tracegit.verificador import verificar_informe  # noqa: E402

load_dotenv(Path(__file__).resolve().parent / ".env")

ETIQUETAS = {"respaldada": ":green[cita verificada]", "sin_cita": ":red[sin cita]",
             "commit_inexistente": ":red[cita un commit que no existe]",
             "identificador_no_encontrado": ":orange[menciona algo que no está en los commits citados]"}

st.set_page_config(page_title="TraceGit", layout="wide")
st.markdown(
    """
    <style>
    :root {
        --trace-bg: #0b1220;
        --trace-panel: #121d30;
        --trace-panel-raised: #17243a;
        --trace-line: rgba(148, 163, 184, 0.18);
        --trace-text: #e8eef8;
        --trace-muted: #9aa9bd;
        --trace-accent: #50dfc0;
        --trace-accent-dark: #112e34;
    }

    .stApp {
        color: var(--trace-text);
        background:
            radial-gradient(ellipse at 82% 0%, rgba(32, 111, 124, 0.18), transparent 34rem),
            var(--trace-bg);
    }
    [data-testid="stAppViewContainer"] { background: transparent; }
    [data-testid="stHeader"] { background: transparent; }
    .block-container {
        max-width: 1360px;
        padding-top: 2.2rem;
        padding-bottom: 4rem;
    }
    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #111b2d 0%, #0c1422 100%);
        border-right: 1px solid var(--trace-line);
    }
    [data-testid="stSidebar"] .block-container { padding-top: 2rem; }
    [data-testid="stMetric"] {
        background: var(--trace-panel);
        border: 1px solid var(--trace-line);
        border-radius: 16px;
        padding: 16px 18px;
    }
    [data-testid="stMetricLabel"] { color: var(--trace-muted); }
    [data-testid="stForm"] {
        background: linear-gradient(145deg, rgba(23, 36, 58, 0.96), rgba(15, 25, 42, 0.96));
        border: 1px solid var(--trace-line);
        border-radius: 20px;
        padding: 24px;
    }
    .stTextInput input {
        background: #0b1423;
        border: 1px solid var(--trace-line);
        border-radius: 10px;
        color: var(--trace-text);
    }
    .stTextInput input:focus {
        border-color: var(--trace-accent);
        box-shadow: 0 0 0 1px var(--trace-accent);
    }
    .stButton > button, .stFormSubmitButton > button {
        border-radius: 10px;
        min-height: 2.8rem;
        font-weight: 650;
        transition: transform 120ms ease, border-color 120ms ease;
    }
    .stFormSubmitButton > button {
        background: var(--trace-accent);
        border: 1px solid var(--trace-accent);
        color: #07151a;
    }
    .stButton > button:hover, .stFormSubmitButton > button:hover {
        transform: translateY(-1px);
        border-color: var(--trace-accent);
    }
    [data-testid="stTabs"] button[role="tab"] { font-weight: 650; }
    [data-testid="stExpander"] {
        border: 1px solid var(--trace-line);
        border-radius: 14px;
        background: rgba(18, 29, 48, 0.62);
    }
    .trace-hero {
        position: relative;
        overflow: hidden;
        margin: 0 0 2rem;
        padding: clamp(1.5rem, 4vw, 3.2rem);
        border: 1px solid var(--trace-line);
        border-radius: 24px;
        background: linear-gradient(120deg, rgba(20, 36, 56, 0.98), rgba(13, 30, 43, 0.92));
        box-shadow: 0 24px 70px rgba(0, 0, 0, 0.18);
    }
    .trace-hero::after {
        position: absolute;
        top: -9rem;
        right: -5rem;
        width: 25rem;
        height: 25rem;
        border: 1px solid rgba(80, 223, 192, 0.2);
        border-radius: 50%;
        box-shadow: 0 0 0 36px rgba(80, 223, 192, 0.035), 0 0 0 72px rgba(80, 223, 192, 0.025);
        content: "";
        pointer-events: none;
    }
    .trace-brand {
        display: flex;
        align-items: center;
        gap: 0.7rem;
        margin-bottom: 2rem;
        color: var(--trace-text);
        font-size: 0.9rem;
        font-weight: 750;
        letter-spacing: 0.12em;
    }
    .trace-mark {
        display: grid;
        width: 2.25rem;
        height: 2.25rem;
        place-items: center;
        border-radius: 10px;
        background: var(--trace-accent);
        color: #07151a;
        font-size: 0.85rem;
        letter-spacing: 0;
    }
    .trace-kicker {
        margin: 0 0 0.65rem;
        color: var(--trace-accent);
        font-size: 0.76rem;
        font-weight: 750;
        letter-spacing: 0.14em;
        text-transform: uppercase;
    }
    .trace-hero h1 {
        max-width: 780px;
        margin: 0;
        color: #f3f7fc;
        font-size: clamp(2rem, 4.5vw, 3.5rem);
        line-height: 1.08;
        letter-spacing: -0.045em;
    }
    .trace-hero-copy {
        max-width: 700px;
        margin: 1rem 0 1.4rem;
        color: #b6c4d6;
        font-size: 1.05rem;
        line-height: 1.65;
    }
    .trace-tags { display: flex; flex-wrap: wrap; gap: 0.55rem; }
    .trace-tag {
        display: inline-block;
        padding: 0.4rem 0.7rem;
        border: 1px solid var(--trace-line);
        border-radius: 999px;
        background: rgba(9, 18, 31, 0.5);
        color: #cbd7e6;
        font-size: 0.78rem;
    }
    .trace-section-label {
        margin: 0 0 0.45rem;
        color: var(--trace-accent);
        font-size: 0.72rem;
        font-weight: 750;
        letter-spacing: 0.13em;
        text-transform: uppercase;
    }
    .trace-note {
        margin: 1rem 0 1.5rem;
        padding: 0.85rem 1rem;
        border-left: 3px solid var(--trace-accent);
        border-radius: 0 10px 10px 0;
        background: rgba(17, 46, 52, 0.72);
        color: #c8d8dc;
        font-size: 0.9rem;
    }
    @media (max-width: 640px) {
        .block-container { padding: 1.2rem 1rem 3rem; }
        [data-testid="stForm"] { padding: 16px; }
        .trace-hero { border-radius: 18px; }
        .trace-brand { margin-bottom: 1.5rem; }
    }
    </style>
    """,
    unsafe_allow_html=True,
)

st.markdown(
    """
    <section class="trace-hero">
      <div class="trace-brand"><span class="trace-mark">TG</span> TRACEGIT</div>
      <p class="trace-kicker">Evolución del software, con evidencia</p>
      <h1>Entiende cómo fue cambiando un proyecto.</h1>
      <p class="trace-hero-copy">
        Explora el historial de un repositorio público, revisa los cambios relevantes
        y obtén preguntas para conversar sobre las decisiones de desarrollo.
      </p>
      <div class="trace-tags">
        <span class="trace-tag">Evidencia vinculada a commits</span>
        <span class="trace-tag">Revisión humana</span>
        <span class="trace-tag">Sin atribución de autoría</span>
      </div>
    </section>
    """,
    unsafe_allow_html=True,
)
st.markdown(
    '<div class="trace-note"><strong>Uso responsable:</strong> el informe es una ayuda para '
    "la conversación docente; no determina quién escribió el código ni si se usó IA.</div>",
    unsafe_allow_html=True,
)


@st.cache_data
def cargar(ruta: str, _mtime: float):
    return json.loads(Path(ruta).read_text(encoding="utf-8"))


@st.cache_resource
def modelo_e5():
    return rag.E5()


@st.cache_resource
def indice(nombre: str, corte: str, _commits, _descripciones):
    return rag.Indice(_commits, _descripciones, modelo=modelo_e5())


def detalle_error(respuesta):
    try:
        return respuesta.json().get("detail", respuesta.text)
    except (AttributeError, ValueError):
        return respuesta.text


def esperar_trabajo(api_url: str, token: str, job_id: str):
    with st.status("Conectando con el backend de Colab...", expanded=True) as estado:
        while True:
            respuesta = requests.get(
                f"{api_url.rstrip('/')}/api/jobs/{job_id}",
                headers={"Authorization": f"Bearer {token}"},
                timeout=(10, 30),
            )
            respuesta.raise_for_status()
            trabajo = respuesta.json()
            if trabajo["status"] == "completed":
                st.session_state["tracegit_analisis_remoto"] = trabajo["analysis"]
                st.session_state.pop("tracegit_job_id", None)
                estado.update(label="Análisis completado.", state="complete")
                return
            if trabajo["status"] == "failed":
                st.session_state.pop("tracegit_job_id", None)
                estado.update(label="El análisis falló.", state="error")
                st.error(trabajo.get("error", "El backend informó un error sin detalle."))
                return
            fase = trabajo.get("phase", "En cola")
            actual, total = trabajo.get("current", 0), trabajo.get("total", 0)
            mensaje = f"{fase}: {actual}/{total}" if total else fase
            estado.update(label=mensaje, state="running")
            time.sleep(2)


def mostrar_analisis_remoto(analisis: dict):
    paquete = analisis["paquete"]
    resultado = analisis["resultado"]
    informe = analisis["informe_verificado"]
    commits = paquete["commits"]
    por_sha = {commit["sha"]: commit for commit in commits}
    descripciones = resultado["descripciones"]
    rasgos = paquete["rasgos"]

    st.success(f"Análisis de `{paquete['nombre']}` hasta `{paquete['corte'][:7]}`")
    st.caption(
        f"Modelo base: {resultado['modelo']['base']} · adaptador: {resultado['modelo']['adaptador']} · "
        f"generado en {resultado['segundos']} s"
    )
    st.download_button(
        "Descargar informe",
        data=json.dumps(
            {
                "repositorio": paquete["nombre"],
                "corte": paquete["corte"],
                "fecha": resultado["fecha"],
                "modelo": resultado["modelo"],
                "rasgos": rasgos,
                "informe_verificado": informe,
            },
            ensure_ascii=False,
            indent=2,
        ),
        file_name=f"tracegit-{paquete['nombre']}-{paquete['corte'][:7]}.json",
        mime="application/json",
    )
    metricas = st.columns(4)
    metricas[0].metric("Commits", rasgos["n_commits"])
    metricas[1].metric("Días activos", rasgos.get("dias_activos", 0))
    metricas[2].metric("Sesiones", rasgos.get("sesiones", 0))
    metricas[3].metric("Commit mayor", f"{rasgos.get('proporcion_commit_mayor', 0):.0%}")
    st.warning("Informe generado con IA; no detecta uso de IA, no atribuye autoría ni califica.")

    tabs = st.tabs(["Informe y preguntas", "Línea de tiempo", "Evidencia"])
    with tabs[0]:
        if not rasgos["evidencia_suficiente"]:
            st.error("Evidencia insuficiente: el historial es demasiado corto para describir un proceso.")
        if rasgos["senales_alerta"]:
            st.subheader("Señales para preguntar")
            st.caption("Son medidas del historial, no conclusiones sobre la autoría.")
            for señal in rasgos["senales_alerta"]:
                st.write(señal["texto"])

        met = informe["metricas"]
        if met["total"]:
            st.caption(
                f"Verificador: {met['respaldada']} de {met['total']} elementos tienen citas trazables. "
                "La verificación no confirma que la afirmación sea verdadera."
            )
        for seccion in informe["secciones"]:
            st.subheader(seccion["titulo"])
            if not seccion["afirmaciones"]:
                st.write("No se generaron afirmaciones para esta sección.")
            for afirmacion in seccion["afirmaciones"]:
                st.markdown(
                    f"- {afirmacion['texto']} — "
                    f"{ETIQUETAS[afirmacion['estado']]} "
                    f"({', '.join(sha[:7] for sha in afirmacion['commits']) or 'sin cita'})"
                )
        st.subheader("Preguntas orales")
        for pregunta in informe["preguntas"]:
            st.markdown(
                f"- {pregunta['texto']} — {ETIQUETAS[pregunta['estado']]} "
                f"({', '.join(sha[:7] for sha in pregunta['commits']) or 'sin cita'})"
            )
        if resultado["fallos"]:
            with st.expander(f"Respuestas con formato no válido ({len(resultado['fallos'])})"):
                for fallo in resultado["fallos"]:
                    st.write(f"**{fallo['donde']}**")
                    st.code(fallo["salida"])

    with tabs[1]:
        tabla = pd.DataFrame([
            {
                "orden": i + 1,
                "commit": commit["sha"][:7],
                "fecha": commit["fecha"][:16],
                "autor": commit["autor"],
                "agregadas": commit["mas"],
                "borradas": commit["menos"],
                "mensaje": commit["mensaje"].splitlines()[0] if commit["mensaje"] else "",
            }
            for i, commit in enumerate(commits)
        ])
        st.bar_chart(tabla, x="orden", y=["agregadas", "borradas"])
        st.dataframe(tabla, hide_index=True)

    with tabs[2]:
        shas = list(dict.fromkeys(
            [sha for señal in rasgos["senales_alerta"] for sha in señal["commits"]]
            + [
                sha
                for seccion in informe["secciones"]
                for afirmacion in seccion["afirmaciones"]
                for sha in afirmacion["commits"]
            ]
        ))
        shas.extend(
            sha for pregunta in informe["preguntas"] for sha in pregunta["commits"] if sha not in shas
        )
        if not shas:
            st.info("El informe no contiene commits citados.")
        for sha in shas:
            commit = por_sha[sha]
            titulo = commit["mensaje"].splitlines()[0] if commit["mensaje"] else ""
            with st.expander(f"{sha[:7]} · {commit['fecha'][:16]} · {titulo[:80]}"):
                st.caption(f"{commit['autor']} · +{commit['mas']} −{commit['menos']}")
                if descripciones.get(sha):
                    st.write("Descripción del modelo:", descripciones[sha])
                for archivo in commit["archivos"]:
                    st.text(
                        f"{archivo['tipo']} {archivo['ruta']} "
                        f"(+{archivo['mas']} −{archivo['menos']})"
                        + (" [omitido]" if archivo["excluido"] else "")
                    )
                    if archivo["diff"]:
                        st.code(archivo["diff"], language="diff")


with st.sidebar:
    st.markdown("### Conexión del modelo")
    st.caption("El modelo se ejecuta en una sesión temporal de Google Colab con GPU.")
    api_url = st.text_input(
        "URL HTTPS del backend",
        value=os.environ.get("TRACEGIT_API_URL", ""),
        key="tracegit_api_url",
        placeholder="https://....trycloudflare.com",
    )
    api_token = st.text_input(
        "Token temporal",
        value=os.environ.get("TRACEGIT_API_TOKEN", ""),
        type="password",
        key="tracegit_api_token",
    )
    if st.button("Comprobar conexión", use_container_width=True):
        if not api_url.strip():
            st.session_state["tracegit_backend_check"] = {
                "url": "",
                "ready": False,
                "message": "Pega primero la URL temporal del backend.",
            }
        else:
            try:
                respuesta_health = requests.get(
                    f"{api_url.rstrip('/')}/health",
                    timeout=(5, 15),
                )
                respuesta_health.raise_for_status()
                estado_health = respuesta_health.json()
                modelo_listo = (
                    isinstance(estado_health, dict)
                    and estado_health.get("status") == "ok"
                    and estado_health.get("model_ready") is True
                )
                st.session_state["tracegit_backend_check"] = {
                    "url": api_url.rstrip("/"),
                    "ready": bool(modelo_listo),
                    "message": (
                        "Backend conectado y modelo listo."
                        if modelo_listo
                        else "Backend encontrado, pero el modelo todavía no está listo."
                    ),
                }
            except (requests.RequestException, ValueError) as error:
                st.session_state["tracegit_backend_check"] = {
                    "url": api_url.rstrip("/"),
                    "ready": False,
                    "message": f"No se pudo comprobar el backend: {error}",
                }

    estado_conexion = st.session_state.get("tracegit_backend_check")
    if estado_conexion and estado_conexion.get("url") == api_url.rstrip("/"):
        if estado_conexion["ready"]:
            st.success(estado_conexion["message"])
        else:
            st.warning(estado_conexion["message"])

    with st.expander("Configurar Colab", expanded=False):
        st.markdown(
            "1. Abre el notebook `notebooks/backend_api_colab.ipynb` en Colab y selecciona una GPU T4.\n"
            "2. Ejecuta las celdas y proporciona el token de Hugging Face autorizado.\n"
            "3. Copia la URL HTTPS temporal y el token de API que configuraste.\n"
            "4. Pégalos aquí y comprueba la conexión."
        )
        st.caption("La URL y el token dejan de servir cuando se cierra o reinicia la sesión de Colab.")

st.markdown('<p class="trace-section-label">01 / Nuevo análisis</p>', unsafe_allow_html=True)
st.header("Analiza un repositorio")
st.caption("Usa un repositorio público de GitHub y define hasta qué commit quieres revisar.")
with st.form("nuevo_analisis", border=False):
    repo_col, corte_col = st.columns([3, 1])
    with repo_col:
        repo_url = st.text_input(
            "URL del repositorio",
            placeholder="https://github.com/propietario/repositorio",
        )
    with corte_col:
        corte = st.text_input("Commit de corte", value="HEAD", placeholder="HEAD o SHA")
    st.caption("`HEAD` usa la versión más reciente; también puedes indicar un SHA de 7 a 40 caracteres.")
    iniciar = st.form_submit_button("Iniciar análisis", type="primary", use_container_width=True)

with st.expander("¿Cómo funciona TraceGit?"):
    pasos = st.columns(4)
    pasos[0].markdown("**1 · Historial**\n\nLee hasta 300 commits previos al corte indicado.")
    pasos[1].markdown("**2 · Evidencia**\n\nResume cambios y calcula señales temporales del historial.")
    pasos[2].markdown("**3 · Informe**\n\nEl modelo redacta hallazgos y preguntas, citando commits.")
    pasos[3].markdown("**4 · Verificación**\n\nSe comprueba que las citas existan; la evaluación final sigue siendo humana.")

if iniciar:
    if not api_url.strip() or not api_token:
        st.error("Configura la URL y el token del backend Colab en la barra lateral.")
    else:
        try:
            respuesta = requests.post(
                f"{api_url.rstrip('/')}/api/jobs",
                json={"repo_url": repo_url.strip(), "cutoff": corte.strip()},
                headers={"Authorization": f"Bearer {api_token}"},
                timeout=(10, 30),
            )
            respuesta.raise_for_status()
            st.session_state["tracegit_job_id"] = respuesta.json()["id"]
        except requests.RequestException as error:
            detalle = detalle_error(error.response) if error.response is not None else str(error)
            st.error(f"No se pudo iniciar el análisis: {detalle}")

if st.session_state.get("tracegit_job_id") and not iniciar:
    if st.button("Continuar seguimiento del análisis"):
        try:
            esperar_trabajo(api_url, api_token, st.session_state["tracegit_job_id"])
        except requests.RequestException as error:
            detalle = detalle_error(error.response) if error.response is not None else str(error)
            st.error(f"No se pudo consultar el análisis: {detalle}")
elif iniciar and st.session_state.get("tracegit_job_id"):
    try:
        esperar_trabajo(api_url, api_token, st.session_state["tracegit_job_id"])
    except requests.RequestException as error:
        detalle = detalle_error(error.response) if error.response is not None else str(error)
        st.error(f"No se pudo consultar el análisis: {detalle}")

if st.session_state.get("tracegit_analisis_remoto"):
    mostrar_analisis_remoto(st.session_state["tracegit_analisis_remoto"])

repos = sorted(p.parent.name for p in SALIDAS.glob("*/paquete.json"))
if not repos:
    st.markdown('<p class="trace-section-label">02 / Historial local</p>', unsafe_allow_html=True)
    with st.container(border=True):
        st.subheader("Aún no hay informes locales")
        st.write(
            "Cuando tengas un paquete y su resultado guardados en este equipo, podrás abrirlos aquí. "
            "Para un análisis nuevo, conecta el backend de Colab desde la barra lateral."
        )
    st.stop()

st.sidebar.markdown("---")
st.sidebar.markdown("### Informes locales")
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
