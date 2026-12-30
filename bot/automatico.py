"""Videos solos, todos los días, a Telegram y sin publicar, hasta que el dueño los pare.

- produccion.videos_al_dia (canales/principal.yaml) dice cuántos; se reparten a lo largo del día (hora de RD).
- En el chat del bot: /parar, /seguir, /estado y /textos (encabezado y hashtags de lo que falta por subir). También lo entiende sin la barra.
- Si un video se queda a medias, primero se termina ese. Tras 3 fallos seguidos se para y avisa, para no gastar Claude a lo loco.
"""
import json
import subprocess
from datetime import datetime, timedelta, timezone

from . import config, telegram

RD = timezone(timedelta(hours=-4))
FALLOS_MAXIMOS = 3


def _ruta(nombre):
    return config.DATOS_PRINCIPAL / f"{nombre}.json"


def _leer(nombre) -> dict:
    try:
        return json.loads(_ruta(nombre).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _guardar(nombre, d):
    _ruta(nombre).parent.mkdir(parents=True, exist_ok=True)
    _ruta(nombre).write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")


def ahora() -> datetime:
    return datetime.now(RD)


def al_dia() -> int:
    return int(config.cargar_config(config.PRINCIPAL)["produccion"].get("videos_al_dia", 0) or 0)


def parado() -> bool:
    return bool(_leer("orden").get("parado"))


def activo() -> bool:
    return al_dia() > 0 and config.pausada(config.PRINCIPAL) and not parado()


def _hoy() -> dict:
    d, hoy = _leer("automatico"), ahora().strftime("%Y-%m-%d")
    return d if d.get("dia") == hoy else {**d, "dia": hoy, "empezados": 0}


def toca() -> bool:
    """¿Hay que hacer un video ahora? Uno a medias va primero; si no, los que ya deberían haber empezado a esta hora."""
    if not activo():
        return False
    d, t = _hoy(), ahora()
    if d.get("hasta") and t < datetime.fromisoformat(d["hasta"]):
        return False  # el límite de Claude todavía no se renueva
    if _ruta("en_curso").exists():
        return True
    n = al_dia()
    return d["empezados"] < min(n, 1 + int((t.hour + t.minute / 60) / (24 / n)))


def lanzar_si_toca():
    """Lo llama la revisión periódica: pone en marcha la tarea que hace el video."""
    v, t = _leer("vigia"), ahora()
    if not toca() or (v.get("lanzado") and t - datetime.fromisoformat(v["lanzado"]) < timedelta(minutes=100)):
        return
    r = subprocess.run(["gh", "workflow", "run", "bot.yml", "-f", "tarea=producir"], check=False, capture_output=True, text=True)
    print("Toca video: tarea lanzada" if r.returncode == 0 else "No pude lanzar la tarea: " + r.stderr[-200:])
    if r.returncode == 0:
        _guardar("vigia", {"lanzado": t.isoformat(timespec="seconds")})


def turno(hacer):
    """Dentro de la tarea de producción. `hacer` produce (o termina) un video."""
    if not toca():
        print("Videos automáticos:", "parados" if parado() else "ahora no toca")
        return None
    d = _hoy()
    if not _ruta("en_curso").exists():
        d["empezados"] += 1
    d.pop("hasta", None)
    _guardar("automatico", d)
    return hacer()


def bien():
    d = _hoy()
    d["fallos"] = 0
    _guardar("automatico", d)


def fallo(a_medias: bool):
    d = _hoy()
    d["fallos"] = int(d.get("fallos", 0)) + 1
    if not a_medias:
        d["empezados"] = max(0, d["empezados"] - 1)  # no llegó a empezar: no cuenta
    if d["fallos"] >= FALLOS_MAXIMOS:
        d["fallos"] = 0
        _guardar("orden", {"parado": True, "desde": ahora().isoformat(timespec="seconds"), "por": "fallos"})
        telegram.aviso_seguro(f"Paré los videos automáticos: fallaron {FALLOS_MAXIMOS} veces seguidas y no quiero gastar tu plan. "
                              "Cuando esté arreglado, escribe /seguir.")
    _guardar("automatico", d)


def esperar_hasta(cuando: datetime):
    d = _hoy()
    d["hasta"] = cuando.astimezone(RD).isoformat(timespec="seconds")
    _guardar("automatico", d)


def cupo_de_voz(cfg: dict) -> datetime:
    """Cuándo vuelve a haber voz: la primera clave que se libera (las inválidas no cuentan). Si no se sabe, en una hora."""
    import time
    from . import gemini_claves as g
    ambitos = ["https://generativelanguage.googleapis.com/v1beta/interactions#" + m for m in cfg["produccion"].get("modelos_voz_gemini", ["gemini-3.8-flash-tts"])]
    faltan = []
    for k in g.claves():
        b = [x[0] - time.monotonic() for a in ambitos if (x := g.bloqueo(k, a))]
        if b and max(b) < 3 * 86400:
            faltan.append(max(b))
    return datetime.now(timezone.utc) + timedelta(seconds=max(900, min(faltan)) + 300 if faltan else 3600)


def orden(texto: str) -> bool:
    """Órdenes del chat. Devuelve True si era una."""
    o = texto.strip().lower().lstrip("/").split("@")[0].strip(" .!")
    if o not in ("parar", "para", "seguir", "sigue", "estado", "textos"):
        return False
    if o == "textos":
        from . import por_subir
        por_subir.mandar_textos()
    elif o in ("parar", "para"):
        _guardar("orden", {"parado": True, "desde": ahora().isoformat(timespec="seconds"), "por": "dueño"})
        telegram.aviso_seguro("Listo: no empiezo más videos. Si hay uno haciéndose ahora mismo, puede que llegue a terminar. Para volver, escribe /seguir.")
    elif o in ("seguir", "sigue"):
        _guardar("orden", {"parado": False})
        telegram.aviso_seguro(f"Listo: sigo haciendo {al_dia()} videos al día. Para detenerme, escribe /parar.")
    else:
        d = _hoy()
        telegram.aviso_seguro(f"Videos automáticos: {'parados' if parado() else 'en marcha'}. Hoy empecé {d['empezados']} de {al_dia()}."
                              + (" Hay uno a medias." if _ruta("en_curso").exists() else ""))
    return True


# ---- temas ya hechos (los videos sin publicar no salen en la memoria del canal)
def temas_hechos() -> list:
    try:
        return json.loads((config.DATOS / "temas_hechos.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []


def apuntar_tema(tema: str):
    (config.DATOS / "temas_hechos.json").write_text(json.dumps((temas_hechos() + [tema])[-300:], ensure_ascii=False, indent=1), encoding="utf-8")
