"""Deja en la rama «revision» una copia ligera de los últimos videos (video pequeño, lámina de tomas, guion, plan y código de las
escenas) para que quien supervisa el bot los vea y lo mejore. La rama se reescribe cada vez: el repositorio no crece.
Uso: python -m bot.revision"""
import json
import shutil
import subprocess
import tempfile
from pathlib import Path

from . import config

CUANTOS = 4


def _git(*a, en=None):
    return subprocess.run(["git", *a], cwd=en, capture_output=True, text=True)


def preparar(origen: Path, destino: Path) -> bool:
    """Copia ligera de un trabajo. False si todavía no hay nada que ver."""
    video, lamina = origen / "A.mp4", origen / "lamina.png"
    if not video.exists() and not lamina.exists():
        return False
    destino.mkdir(parents=True, exist_ok=True)
    if video.exists():
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(video), "-vf", "scale=432:-2", "-c:v", "libx264", "-crf", "29",
                        "-preset", "slow", "-c:a", "aac", "-b:a", "64k", "-movflags", "+faststart", str(destino / "video.mp4")], check=False)
    if lamina.exists():
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(lamina), "-q:v", "4", str(destino / "lamina.jpg")], check=False)
    if (origen / "guion.json").exists():
        shutil.copy(origen / "guion.json", destino / "guion.json")
    if (origen / "plan_cuerpo.json").exists():
        plan = json.loads((origen / "plan_cuerpo.json").read_text(encoding="utf-8")); codigo = plan.pop("codigo", {}); plan.pop("base", None)
        (destino / "plan.json").write_text(json.dumps(plan, ensure_ascii=False, indent=1), encoding="utf-8")
        (destino / "escenas").mkdir(exist_ok=True)
        for k, c in codigo.items():
            (destino / "escenas" / f"{k}.py").write_text(c, encoding="utf-8")
    return True


def subir() -> bool:
    trabajos = sorted((x for x in (config.RAIZ / "salida").glob("*") if x.is_dir()), key=lambda x: x.stat().st_mtime)[-CUANTOS:]
    with tempfile.TemporaryDirectory() as t:
        t = Path(t)
        url = _git("remote", "get-url", "origin", en=config.RAIZ).stdout.strip()
        auth = _git("config", "--get-regexp", r"^http\..*extraheader$", en=config.RAIZ).stdout.strip().split(" ", 1)
        extra = ["-c", f"{auth[0]}={auth[1]}"] if len(auth) == 2 else []  # las credenciales de actions/checkout
        if _git(*extra, "clone", "-q", "--depth", "1", "-b", "revision", url, str(t / "r")).returncode:
            (t / "r").mkdir(exist_ok=True)
        shutil.rmtree(t / "r" / ".git", ignore_errors=True)
        if not [1 for x in trabajos if preparar(x, t / "r" / x.name)]:
            print("Nada nuevo que revisar"); return False
        for viejo in sorted(x for x in (t / "r").iterdir() if x.is_dir())[:-CUANTOS]:
            shutil.rmtree(viejo)
        _git("init", "-q", "-b", "revision", en=t / "r"); _git("add", "-A", en=t / "r")
        _git("-c", "user.name=bot-cuerpo-humano", "-c", "user.email=bot@users.noreply.github.com", "commit", "-q", "-m", "Copia para revisar", en=t / "r")
        r = _git(*extra, "push", "-q", "-f", url, "revision", en=t / "r")
        print("Copia para revisar: " + ("subida" if r.returncode == 0 else "no se pudo subir " + r.stderr[-200:]))
        return r.returncode == 0


if __name__ == "__main__":
    subir()
