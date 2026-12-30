"""La voz de un video a medias se guarda junto con el avance: al reanudar no se vuelve a grabar.
Así no se gasta dos veces el cupo de Gemini y las escenas ya hechas siguen encajando al segundo."""
import base64
import hashlib
import json
import os
import subprocess
import tempfile
from pathlib import Path

from . import config


def _huella(guion: dict) -> str:
    return hashlib.sha256("\n".join(e["voz"] for e in guion["escenas"]).encode()).hexdigest()[:16]


def _local(h: str) -> Path:
    return config.RAIZ / "salida" / f"voz_{h}.flac"


def _repo() -> str:
    return os.environ.get("GITHUB_REPOSITORY") or "{owner}/{repo}"


def conservar(avance: dict, guion: dict, tiempos: dict, publico: Path):
    from . import cuerpo
    h = _huella(guion); f = _local(h); f.parent.mkdir(parents=True, exist_ok=True)
    try:
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(publico / tiempos["A"]["audio"]), "-c:a", "flac", str(f)], check=True)
        avance["voz_3d"] = {"huella": h, "tiempos": {"A": tiempos["A"]}}
        with tempfile.TemporaryDirectory() as t:  # objeto suelto del repositorio: sirve a la siguiente tarea y no deja historial
            e = Path(t) / "e.json"
            e.write_text(json.dumps({"content": base64.b64encode(f.read_bytes()).decode(), "encoding": "base64"}), encoding="utf-8")
            avance["voz_3d"]["sha"] = json.loads(cuerpo._gh("api", f"repos/{_repo()}/git/blobs", "--input", str(e)))["sha"]
    except Exception as x:  # noqa: BLE001  (si no se puede guardar, el video sigue igual)
        print("No pude guardar la voz para reanudar:", str(x)[:200])


def recuperar(avance: dict, guion: dict, publico: Path) -> dict | None:
    from . import cuerpo
    v = avance.get("voz_3d") or {}
    if not v or v.get("huella") != _huella(guion):
        return None
    f = _local(v["huella"])
    try:
        if not f.exists():
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_bytes(base64.b64decode(json.loads(cuerpo._gh("api", f"repos/{_repo()}/git/blobs/{v['sha']}"))["content"]))
        publico.mkdir(parents=True, exist_ok=True)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(f), "-c:a", "pcm_s16le", str(publico / v["tiempos"]["A"]["audio"])], check=True)
    except Exception as x:  # noqa: BLE001
        print("No pude recuperar la voz guardada; la grabo de nuevo:", str(x)[:200])
        return None
    print("Uso la voz que ya estaba grabada")
    return v["tiempos"]
