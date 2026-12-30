"""Videos terminados que esperan a que la página esté disponible: cada uno llega a Telegram con su encabezado, texto y hashtags
en un mensaje aparte (listo para copiar y pegar) y se guarda una copia en calidad completa en la release «por-subir»."""
import json
import re
import shutil
import subprocess
import tempfile
import unicodedata
from datetime import datetime, timezone
from pathlib import Path

from . import config, telegram

RELEASE = "por-subir"


def _ruta() -> Path:
    return config.DATOS_PRINCIPAL / "por_subir.json"


def lista() -> list:
    try:
        return json.loads(_ruta().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []


def texto(guion: dict, hashtags: list) -> str:
    """Encabezado, descripción, pregunta y hashtags, sin nada más: se copia entero."""
    tags = " ".join(dict.fromkeys("#" + re.sub(r"[^\w]", "", str(h)) for h in hashtags if re.sub(r"[^\w]", "", str(h))))
    return "\n\n".join(x for x in (str(guion.get("titulo", "")).strip(), str(guion.get("descripcion", "")).strip(),
                                   str(guion.get("pregunta_comentarios", "")).strip(), tags) if x)


def _nombre(titulo: str) -> str:
    s = "".join(c for c in unicodedata.normalize("NFD", titulo.lower()) if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")[:60] or "video"


def _copia(video: Path, nombre: str) -> bool:
    def gh(*a):
        return subprocess.run(["gh", *a], check=False, capture_output=True, text=True).returncode == 0
    try:
        if not gh("release", "view", RELEASE):
            gh("release", "create", RELEASE, "--title", "Videos por subir", "--notes", "Videos terminados, en calidad completa.", "--prerelease")
        with tempfile.TemporaryDirectory() as t:
            f = Path(t) / f"{nombre}.mp4"
            shutil.copyfile(video, f)
            return gh("release", "upload", RELEASE, str(f), "--clobber")
    except OSError:
        return False


def entregar(video: Path, guion: dict, hashtags: list, nota: str = ""):
    """Manda el video y, aparte, su texto para publicar."""
    t = texto(guion, hashtags)
    telegram.video(video, f"«{guion['titulo']}»{nota}\nNo está publicado. Abajo va el texto para subirlo.")
    telegram.aviso_seguro(t)
    nombre = f"{datetime.now(timezone.utc):%Y%m%d-%H%M}-{_nombre(guion['titulo'])}"
    items = [x for x in lista() if x["titulo"] != guion["titulo"]]
    items.append({"titulo": guion["titulo"], "texto": t, "archivo": nombre + ".mp4" if _copia(Path(video), nombre) else "",
                  "fecha": datetime.now(timezone.utc).isoformat(timespec="seconds"), "subido": False})
    _ruta().write_text(json.dumps(items, ensure_ascii=False, indent=1), encoding="utf-8")


def mandar_textos():
    """/textos en el chat: el encabezado y los hashtags de todos los videos que faltan por subir."""
    faltan = [x for x in lista() if not x.get("subido")]
    telegram.aviso_seguro(f"Tienes {len(faltan)} videos por subir. Van sus textos, cada uno en su mensaje:" if faltan else "No hay videos por subir.")
    for x in faltan:
        telegram.aviso_seguro(x["texto"])
