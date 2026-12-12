"""API de análisis para el runtime GPU temporal de Colab."""
import logging
import os
import re
import secrets
import threading
import time
from urllib.parse import urlsplit
from uuid import uuid4

from fastapi import BackgroundTasks, Depends, FastAPI, Header, HTTPException
from pydantic import BaseModel, Field, field_validator

from .analisis import Analizador
from .modelo import Gemma4

LOG = logging.getLogger("tracegit.api")
MAX_JOBS = 10


class AnalysisRequest(BaseModel):
    repo_url: str = Field(min_length=1, max_length=300)
    cutoff: str = Field(default="HEAD", min_length=1, max_length=40)

    @field_validator("repo_url")
    @classmethod
    def validar_repositorio_publico(cls, value: str) -> str:
        parsed = urlsplit(value.strip())
        partes = parsed.path.strip("/").removesuffix(".git").split("/")
        if (
            parsed.scheme != "https"
            or parsed.hostname != "github.com"
            or parsed.username is not None
            or parsed.password is not None
            or parsed.port is not None
            or parsed.query
            or parsed.fragment
            or len(partes) != 2
            or any(not re.fullmatch(r"[A-Za-z0-9_.-]+", parte) for parte in partes)
            or any(parte in {".", ".."} for parte in partes)
        ):
            raise ValueError("Ingresa la URL HTTPS de un repositorio público github.com/propietario/repositorio.")
        return f"https://github.com/{partes[0]}/{partes[1]}"

    @field_validator("cutoff")
    @classmethod
    def validar_corte(cls, value: str) -> str:
        value = value.strip()
        if value != "HEAD" and not re.fullmatch(r"[0-9a-fA-F]{7,40}", value):
            raise ValueError("El corte debe ser HEAD o un SHA de commit de 7 a 40 caracteres.")
        return value


def create_app(analizador: Analizador | None = None) -> FastAPI:
    app = FastAPI(
        title="TraceGit API",
        description="Analiza la evolución de un repositorio público y produce evidencia para revisión docente.",
        version="1.0.0",
    )
    app.state.analizador = analizador
    app.state.jobs = {}
    app.state.lock = threading.RLock()
    app.state.active_job = None

    def autorizar(authorization: str | None = Header(default=None)) -> None:
        esperado = os.environ.get("TRACEGIT_API_TOKEN", "")
        if not esperado:
            raise HTTPException(status_code=503, detail="El backend no tiene configurado TRACEGIT_API_TOKEN.")
        if not authorization or not authorization.startswith("Bearer "):
            raise HTTPException(status_code=401, detail="Se requiere un token Bearer.")
        recibido = authorization.removeprefix("Bearer ")
        if not secrets.compare_digest(recibido, esperado):
            raise HTTPException(status_code=401, detail="Token inválido.")

    @app.on_event("startup")
    def iniciar_modelo() -> None:
        if app.state.analizador is None:
            app.state.analizador = Analizador(Gemma4())

    @app.get("/health")
    def health() -> dict:
        return {"status": "ok", "model_ready": app.state.analizador is not None}

    def ejecutar_trabajo(job_id: str, peticion: AnalysisRequest) -> None:
        with app.state.lock:
            app.state.jobs[job_id]["status"] = "running"
            analizador = app.state.analizador

        def avanzar(fase: str, actual: int, total: int) -> None:
            with app.state.lock:
                job = app.state.jobs[job_id]
                job.update({"phase": fase, "current": actual, "total": total})

        try:
            analisis = analizador.analizar(peticion.repo_url, peticion.cutoff, avanzar)
        except Exception as error:
            LOG.exception("Falló el análisis TraceGit %s", job_id)
            with app.state.lock:
                app.state.jobs[job_id].update({
                    "status": "failed",
                    "error": f"{type(error).__name__}: {str(error)[:500]}",
                })
                app.state.active_job = None
            return

        with app.state.lock:
            app.state.jobs[job_id].update({"status": "completed", "analysis": analisis})
            app.state.active_job = None

    @app.post("/api/jobs", status_code=202, dependencies=[Depends(autorizar)])
    def crear_trabajo(peticion: AnalysisRequest, background_tasks: BackgroundTasks) -> dict:
        with app.state.lock:
            if app.state.analizador is None:
                raise HTTPException(status_code=503, detail="El modelo aún se está cargando.")
            if app.state.active_job is not None:
                raise HTTPException(status_code=409, detail="Ya hay un análisis ejecutándose en este runtime Colab.")

            ahora = time.time()
            app.state.jobs = {
                job_id: job
                for job_id, job in app.state.jobs.items()
                if ahora - job["created_at"] < 3600
            }
            if len(app.state.jobs) >= MAX_JOBS:
                raise HTTPException(status_code=429, detail="Se alcanzó el límite de análisis recientes; espera una hora.")

            job_id = str(uuid4())
            app.state.jobs[job_id] = {
                "id": job_id,
                "status": "queued",
                "phase": "En cola",
                "current": 0,
                "total": 0,
                "created_at": ahora,
                "repo_url": peticion.repo_url,
                "cutoff": peticion.cutoff,
            }
            app.state.active_job = job_id
            background_tasks.add_task(ejecutar_trabajo, job_id, peticion)
        return {"id": job_id, "status": "queued"}

    @app.get("/api/jobs/{job_id}", dependencies=[Depends(autorizar)])
    def obtener_trabajo(job_id: str) -> dict:
        with app.state.lock:
            job = app.state.jobs.get(job_id)
            if job is None:
                raise HTTPException(status_code=404, detail="No existe ese análisis en esta sesión de Colab.")
            return dict(job)

    return app


app = create_app()
