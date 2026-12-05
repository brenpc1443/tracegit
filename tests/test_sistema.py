"""Pruebas de rasgos, verificador, BM25 e ingesta (sin descargar modelos).  python tests/test_sistema.py"""
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from tracegit import ingesta, rag, rasgos, verificador  # noqa: E402


def git(cwd, *args):
    subprocess.run(["git", "-c", "user.name=Ana", "-c", "user.email=ana@ejemplo.com", *args], cwd=cwd, check=True,
                   capture_output=True)


def repo_de_prueba(d):
    git(d, "init", "-q")
    pasos = [("calc.py", "def sumar(a, b):\n    return a + b\n", "agrega la función sumar"),
             (".env", "API_KEY=abcdef123456\n", "agrega configuración local"),
             ("calc.py", "def sumar(a, b):\n    return a + b\n\ndef restar(a, b):\n    return a - b\n# x@y.com\n",
              "agrega la función restar")]
    for archivo, texto, msg in pasos:
        Path(d, archivo).write_text(texto, encoding="utf-8")
        git(d, "add", "-A")
        git(d, "commit", "-q", "-m", msg)


def test_ingesta_corte_y_privacidad():
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
        repo_de_prueba(d)
        todo = ingesta.leer_commits(d)
        assert [c["mensaje"] for c in todo["commits"]][0] == "agrega la función sumar"
        assert len(todo["commits"]) == 3
        texto = str(todo)
        for secreto in ("ana@ejemplo.com", "Ana'", "abcdef123456", "x@y.com"):
            assert secreto not in texto, secreto
        assert todo["commits"][0]["autor"].startswith("autor-")
        assert len(ingesta.leer_commits(d, "HEAD~1")["commits"]) == 2    # nada posterior al corte


def commit(sha, mas, fecha="2026-01-01T10:00:00+00:00", diff="+def sumar(a, b):"):
    return {"sha": sha, "autor": "autor-1", "fecha": fecha, "fecha_commit": fecha, "mensaje": "cambio", "mas": mas,
            "menos": 0, "archivos": [{"ruta": "calc.py", "mas": mas, "menos": 0, "diff": diff, "excluido": False}]}


def test_rasgos():
    r = rasgos.calcular([commit("a" * 40, 5), commit("b" * 40, 5, "2026-01-02T10:00:00+00:00"),
                         commit("c" * 40, 90, "2026-01-02T10:30:00+00:00")])
    assert r["sesiones"] == 2 and r["dias_activos"] == 2
    assert r["proporcion_commit_mayor"] == 0.9
    assert [s["tipo"] for s in r["senales_alerta"]] == ["concentracion"]
    assert not rasgos.calcular([commit("a" * 40, 5)])["evidencia_suficiente"]


def test_verificador():
    commits = [commit("a" * 40, 5), commit("b" * 40, 5, diff="+def restar(a, b):")]
    estado = lambda t, c: verificador.verificar(t, c, commits)["estado"]
    assert estado("Se agregó `sumar` en calc.py", ["aaaaaaa"]) == "respaldada"
    assert estado("Se agregó `restar`", ["aaaaaaa"]) == "identificador_no_encontrado"
    assert estado("Algo", []) == "sin_cita"
    assert estado("Algo", ["1234567"]) == "commit_inexistente"
    assert estado("Algo", ["aaa"]) == "commit_inexistente"          # prefijo demasiado corto
    inf = verificador.verificar_informe(
        {"secciones": [{"titulo": "t", "afirmaciones": [{"texto": "Hay calc.py", "citas": ["bbbbbbb"]}]}],
         "preguntas": [{"texto": "¿Por qué?", "citas": []}]}, commits)
    assert inf["metricas"]["precision_citas"] == 0.5


def test_bm25():
    docs = [rag.palabras("def leerCommits(ruta)"), rag.palabras("estilos css")]
    p = rag.bm25("leer commits", docs)
    assert p[0] > 0 and p[1] == 0


if __name__ == "__main__":
    for nombre, f in list(globals().items()):
        if nombre.startswith("test_"):
            f()
            print("ok", nombre)
