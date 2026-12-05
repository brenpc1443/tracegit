"""TraceGit: informe de proceso con evidencia citada a partir del historial git (versión mínima)."""
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
# El prompt del paso map debe ser idéntico al del entrenamiento: se reutiliza el código del dataset.
sys.path.insert(0, str(RAIZ / "dataset"))

SALIDAS = RAIZ / "outputs"          # ignorado por git: paquetes, resultados y sal de seudonimización
REPO_HUB = "brenpc/tracegit-demo"   # dataset PRIVADO para pasar paquete y resultado entre la laptop y Colab
