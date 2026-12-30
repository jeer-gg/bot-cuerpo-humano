"""Casting a ciegas de las voces de Gemini: ¿cuál detiene y retiene más a la gente en un video corto del cuerpo humano?

1. Las 30 voces de estudio y las mejores de la biblioteca en español latino dicen la misma frase, con la misma dirección.
2. Un jurado (Gemini escuchando, sin saber qué voz es) las puntúa dos veces en grupos distintos. Se suma lo que se mide en el audio:
   variación del tono, velocidad y brillo (lo que los estudios de videos cortos relacionan con la atención).
3. Las 8 mejores dicen el arranque de un video real y compiten entre sí en varios órdenes. La ganadora prueba tres formas de actuar.
4. La ganadora queda en data/voz.json para todos los videos y las 5 finalistas llegan a Telegram con botones para cambiarla.
Los audios se guardan en la rama «voces»: si se acaba el cupo de Gemini, la siguiente vez sigue donde quedó.
Uso: python -m bot.casting_voces"""
import base64
import json
import random
import re
import shutil
import statistics
import subprocess
import tempfile
import time
import wave
from pathlib import Path

import numpy as np

from . import config, telegram
from . import gemini_claves as _gestor
from .gemini_claves import ClavesNoDisponibles, claves, post
from .voz_gemini import VOCES_HOMBRE, VOCES_MUJER

API = "https://generativelanguage.googleapis.com/v1beta"
CARPETA = config.RAIZ / "salida" / "casting"
FRASE = ("¡No muevas la mano! Justo ahora, debajo de tu piel, hay un músculo más fino que un hilo… y está a punto de levantarte un pelo. "
         "¿Por qué? Porque tu cuerpo todavía cree que tienes pelaje.")
ARRANQUE = ("¡Pum! Antes de que sepas qué fue, tu cuerpo ya reaccionó. El ruido entra por el oído y sacude miles de pelitos microscópicos. "
            "Ellos lanzan una chispa eléctrica, y no espera a que pienses: toma un atajo. En unas cuarenta milésimas de segundo, ya cerraste los ojos. "
            "El corazón se acelera. Las pupilas se abren. Y todo eso… por un globo.")
DIRECCION = ("A real person telling a friend something unbelievable, not an announcer. Neutral Latin American Spanish. Grabs attention on the very first word, "
             "genuine curiosity, clear contrast between fast tense phrases and slower reveals, emphasis on the key word, tiny pauses before the surprise.")
FORMAS = {"amigo": DIRECCION,
          "suspenso": "Like telling a secret in a thriller: close to the microphone, low and tense at first, small silences, then the reveal opens up with amazement. "
                      "Neutral Latin American Spanish. Natural, never theatrical.",
          "energia": "Fast, bright and playful, like the most entertaining science creator online: punchy short phrases, big pitch changes, amused surprise at every "
                     "fact, a smile you can hear. Neutral Latin American Spanish. Never shouting."}


class SinCupo(Exception):
    pass


def _pedir(cuerpo: dict):
    """Pide a Gemini. Si el servicio está saturado espera y repite; si es el cupo del día, lo deja para mañana."""
    url = f"{API}/interactions"; ambito = url + "#" + cuerpo["model"]
    for _ in range(8):
        try:
            return post(url, json=cuerpo, timeout=300)
        except ClavesNoDisponibles:
            b = [x for x in (_gestor.bloqueo(k, ambito) for k in claves()) if x]
            faltan = min((x[0] - time.monotonic() for x in b), default=60)
            if len(b) >= len(claves()) and faltan > 1500:
                raise
            print(f"Gemini ocupado: espero {max(20, faltan):.0f} s", flush=True); time.sleep(max(20, faltan) + 3)
    raise ClavesNoDisponibles("saturado")


def _wav_a_mp3(crudo: bytes, destino: Path):
    with tempfile.TemporaryDirectory() as t:
        w_ = Path(t) / "a.wav"
        if crudo[:4] == b"RIFF":
            w_.write_bytes(crudo)
        else:
            with wave.open(str(w_), "wb") as w:
                w.setnchannels(1); w.setsampwidth(2); w.setframerate(24000); w.writeframes(crudo)
        # mismo volumen para todas: que no gane la que suena más fuerte
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(w_), "-af", "loudnorm=I=-16:TP=-1.5", "-ar", "24000", "-ac", "1", "-b:a", "96k", str(destino)], check=True)


def decir(voz: str, texto: str, forma: str, destino: Path, modelos) -> Path:
    if destino.exists() and destino.stat().st_size > 5000:
        return destino
    malo = ""
    for modelo in modelos:
        try:
            r = _pedir({
                "model": modelo, "input": [{"type": "user_input", "content": [{"type": "text", "text": texto, "annotations": [{"type": "speech_metadata", "style": forma}]}]}],
                "response_format": {"type": "audio"}, "generation_config": {"speech_config": [{"voice": voz}]}, "store": False})
        except ClavesNoDisponibles:
            malo = "cupo"
            continue
        if r.status_code == 200:
            a = [x for p in r.json().get("steps", []) if p.get("type") == "model_output" for x in p.get("content", []) if x.get("type") == "audio"]
            if a:
                _wav_a_mp3(base64.b64decode(a[-1]["data"]), destino)
                return destino
        malo = malo or f"HTTP {r.status_code}"
    if malo == "cupo":
        raise SinCupo(voz)
    raise RuntimeError(f"{voz}: {malo}")


def biblioteca(cuantas: int) -> dict:
    """Voces latinas de la biblioteca pública de Gemini que sirven para narrar (nombre -> datos). Vacío si no se puede consultar."""
    import requests
    for clave in claves():
        try:
            r = requests.get(f"{API}/voices", headers={"x-goog-api-key": clave}, timeout=60,
                             params=[("page_size", 1000), ("type", "prebuilt")] + [("language_code", x) for x in ("es-419", "es-MX", "es-US", "es-CO", "es-DO", "es-PR")])
            if r.status_code != 200:
                print("Biblioteca de voces: HTTP", r.status_code); continue
            todas = r.json().get("voices", [])
        except (requests.RequestException, ValueError):
            continue
        def d(v, a):
            return str(v.get(a) or v.get(re.sub(r"_(.)", lambda m: m[1].upper(), a)) or "")
        print(f"Biblioteca: {len(todas)} voces en español latino; ejemplo:", json.dumps(todas[:1], ensure_ascii=False)[:500])
        pistas = ("social", "narrat", "story", "entertain", "explain", "educat", "podcast", "curio", "energetic", "expressive", "engaging", "documentary", "youtube", "tiktok")
        def vale(v):
            t = json.dumps(v, ensure_ascii=False).lower()
            if any(p in t for p in ("argentin", "lawyer", "customer service", "call center", "executive assistant", "castilian", "from spain")):
                return -1  # acento muy marcado para una página de toda Latinoamérica, o voz de oficina
            return sum(p in t for p in pistas) + (2 if "mexic" in t or "colombia" in t or "neutral" in t else 0)
        r = {}
        for v in sorted((x for x in todas if vale(x) > 0), key=vale, reverse=True):
            vid = d(v, "id")
            if vid and vid not in VOCES_HOMBRE | VOCES_MUJER and len(r) < cuantas:
                r[vid] = {"nombre": d(v, "display_name") or vid, "genero": d(v, "gender").lower() or "female", "que": d(v, "description")[:160]}
        return r
    return {}


# ---------------------------------------------------------------- lo que se mide en el audio
def medir(mp3: Path, palabras: int) -> dict:
    crudo = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", str(mp3), "-f", "f32le", "-ac", "1", "-ar", "16000", "-"], capture_output=True, check=True).stdout
    x = np.frombuffer(crudo, np.float32); n, paso = 1024, 160
    m = np.lib.stride_tricks.sliding_window_view(x, n)[::paso]; m = m - m.mean(1, keepdims=True); e = np.sqrt((m ** 2).mean(1)); voz = e > .12 * np.percentile(e, 95)
    f = np.fft.rfft(m * np.hanning(n), 2 * n); ac = np.fft.irfft(np.abs(f) ** 2)[:, :n]; ac /= ac[:, :1] + 1e-9
    lag = ac[:, 16000 // 420:16000 // 70]; k = (lag > .86 * lag.max(1, keepdims=True)).argmax(1); hz = 16000 / (k + 16000 // 420); ok = voz & (lag.max(1) > .45); hz = hz[ok]
    st = 12 * np.log2(hz / np.median(hz)); st = st[np.abs(st) < 12]; idx = np.where(voz)[0]
    esp = np.abs(f[voz]); fr = np.fft.rfftfreq(2 * n, 1 / 16000)
    return {"tono": round(float(np.median(hz)), 1), "variacion": round(float(st.std()), 2), "palabras_s": round(float(palabras / ((idx[-1] - idx[0]) * paso / 16000)), 2),
            "brillo": round(float((esp * fr).sum() / esp.sum()))}


def _nota_medidas(m: dict) -> float:
    """0 a 10. Más variación de tono y un ritmo ágil suman; lo monótono, atropellado o chillón resta."""
    var = np.clip((m["variacion"] - 1.5) / 2.5, 0, 1); rit = np.clip(1 - abs(m["palabras_s"] - 3.2) / 1.4, 0, 1); bri = np.clip(1 - max(0, m["brillo"] - 1900) / 1500, 0, 1)
    return float(10 * (.5 * var + .35 * rit + .15 * bri))


# ---------------------------------------------------------------- jurado que escucha
def jurado(clips: list, tarea: str) -> dict:
    """clips = [(clave, mp3)]. Devuelve clave -> notas. El jurado solo ve letras."""
    letras = [chr(65 + i) for i in range(len(clips))]
    contenido = [{"type": "text", "text": tarea}]
    for l, (_, f) in zip(letras, clips):
        contenido += [{"type": "text", "text": f"VOZ {l}:"}, {"type": "audio", "data": base64.b64encode(f.read_bytes()).decode(), "mime_type": "audio/mp3"}]
    for modelo in ("gemini-3.8-flash", "gemini-3-flash-preview"):
        try:
            r = _pedir({"model": modelo, "input": [{"type": "user_input", "content": contenido}], "store": False})
        except ClavesNoDisponibles:
            continue
        if r.status_code != 200:
            print(f"Jurado {modelo}: HTTP {r.status_code}", r.text[:200]); continue
        t = "".join(x.get("text", "") for p in r.json().get("steps", []) if p.get("type") == "model_output" for x in p.get("content", []) if x.get("type") == "text")
        try:
            d = json.loads(t[t.index("{"):t.rindex("}") + 1])["voces"]
            return {c: d[l] for l, (c, _) in zip(letras, clips) if isinstance(d.get(l), dict)}
        except (ValueError, KeyError, TypeError):
            print("Jurado: respuesta sin formato")
    raise SinCupo("jurado")


CRITERIOS = {"detiene": 3, "retiene": 3, "emocion": 1.5, "natural": 1.5, "acento": 1}
TAREA = ("Vas pasando videos cortos en el móvil: decides en un segundo si sigues o pasas. Escucha estas voces en off, todas con el mismo texto, para una página de Facebook en español "
         "de Latinoamérica sobre curiosidades asombrosas del cuerpo humano. Escúchalas ENTERAS y compáralas; usa toda la escala y no repitas notas. De 0 a 10: "
         "detiene (¿la primera frase te frena el dedo?), retiene (¿te quedarías un minuto entero con esa voz?), emocion (¿transmite asombro y tensión, o lee?), "
         "natural (¿parece una persona?), acento (10 = español latino neutro; baja si suena a España, a gringo o pronuncia mal). "
         'Responde solo JSON: {"voces": {"A": {"detiene": 0, "retiene": 0, "emocion": 0, "natural": 0, "acento": 0, "por_que": "máx. 12 palabras"}}}')


def _nota(d: dict) -> float:
    v = {k: float(d.get(k, 5) or 0) for k in CRITERIOS}
    return sum(v[k] * p for k, p in CRITERIOS.items()) / sum(CRITERIOS.values()) - (3 if v["acento"] < 5 else 0)


def rondas(voces: list, clip, notas: dict, vueltas: int, grupo: int, guardar) -> dict:
    """Cada voz se oye `vueltas` veces, cada vez con rivales distintos. `notas` se va llenando y sirve para seguir otro día."""
    for v in range(vueltas):
        orden = list(voces); random.Random(100 + v).shuffle(orden)
        for i in range(0, len(orden), grupo):
            g = [x for x in orden[i:i + grupo] if len(notas.get(x, [])) <= v]
            if g:
                for x, d in jurado([(x, clip(x)) for x in g], TAREA).items():
                    notas.setdefault(x, []).append(d)
                guardar()
    return {x: statistics.mean(_nota(d) for d in notas[x]) for x in voces if notas.get(x)}


# ---------------------------------------------------------------- rama «voces»
def _rama(subir: bool):
    from .revision import _git
    url = _git("remote", "get-url", "origin", en=config.RAIZ).stdout.strip()
    auth = _git("config", "--get-regexp", r"^http\..*extraheader$", en=config.RAIZ).stdout.strip().split(" ", 1); extra = ["-c", f"{auth[0]}={auth[1]}"] if len(auth) == 2 else []
    with tempfile.TemporaryDirectory() as t:
        r = Path(t) / "r"
        if subir:
            shutil.copytree(CARPETA, r); _git("init", "-q", "-b", "voces", en=r); _git("add", "-A", en=r)
            _git("-c", "user.name=bot-cuerpo-humano", "-c", "user.email=bot@users.noreply.github.com", "commit", "-q", "-m", "Casting de voces", en=r)
            print("Rama «voces»:", "subida" if _git(*extra, "push", "-q", "-f", url, "voces", en=r).returncode == 0 else "no se pudo subir")
        elif _git(*extra, "clone", "-q", "--depth", "1", "-b", "voces", url, str(r)).returncode == 0:
            shutil.rmtree(r / ".git"); shutil.copytree(r, CARPETA, dirs_exist_ok=True)


def hacer() -> str:
    cfg = config.cargar_config(config.PRINCIPAL); CARPETA.mkdir(parents=True, exist_ok=True)
    f = CARPETA / "casting.json"; e = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {"voces": {}, "medidas": {}, "notas1": {}, "notas2": {}, "notas3": {}, "fallan": {}}
    guardar = lambda: f.write_text(json.dumps(e, ensure_ascii=False, indent=1), encoding="utf-8")
    if e.get("version") != 2:
        e.update(version=2, voces={})
    if not e["voces"]:
        e["voces"] = {**{v: {"nombre": v, "genero": "male"} for v in sorted(VOCES_HOMBRE)}, **{v: {"nombre": v, "genero": "female"} for v in sorted(VOCES_MUJER)}}
        e["voces"].update(biblioteca(int(cfg["produccion"].get("casting_biblioteca", 18)))); guardar()
    seguro = {v: f"{i:02d}" for i, v in enumerate(e["voces"])}
    clip = lambda v, r="1": CARPETA / f"r{r}_{seguro[v]}.mp3"
    normal, ligero = "gemini-3.8-flash-tts", "gemini-3.8-flash-lite-tts"
    for v in e["voces"]:  # la primera vuelta usa el modelo ligero: las mismas voces, sin gastar el cupo de los videos
        if v in e["fallan"] or clip(v).exists():
            continue
        try:
            decir(v, FRASE, DIRECCION, clip(v), (ligero,)); e["medidas"][v] = medir(clip(v), len(FRASE.split())); print(e["voces"][v]["nombre"], e["medidas"][v])
        except SinCupo:
            raise
        except Exception as x:  # noqa: BLE001  (una voz que no sale no detiene el casting)
            e["fallan"][v] = str(x)[:120]; print("No salió:", x)
        guardar()
    listas = [v for v in e["voces"] if clip(v).exists() and v in e["medidas"]]
    j = rondas(listas, clip, e["notas1"], 2, 6, guardar)
    total = {v: .8 * j[v] + .2 * _nota_medidas(e["medidas"][v]) for v in j}
    e["ranking1"] = [[v, round(total[v], 2)] for v in sorted(total, key=total.get, reverse=True)]; guardar()
    print("Primera vuelta:", [(e["voces"][v]["nombre"], n) for v, n in e["ranking1"]])
    finales = [v for v, _ in e["ranking1"][:8]]
    for v in finales:
        decir(v, ARRANQUE, DIRECCION, clip(v, "2"), (normal, ligero)); guardar()
    j2 = rondas(finales, lambda v: clip(v, "2"), e["notas2"], 4, 4, guardar)
    fin = {v: .75 * j2[v] + .25 * total[v] for v in j2}
    e["final"] = [[v, round(fin[v], 2)] for v in sorted(fin, key=fin.get, reverse=True)]; guardar()
    gana = e["final"][0][0]
    print("Final:", [(e["voces"][v]["nombre"], n) for v, n in e["final"]])
    shutil.copyfile(clip(gana, "2"), CARPETA / "forma_amigo.mp3")
    for k, d in FORMAS.items():
        decir(gana, ARRANQUE, d, CARPETA / f"forma_{k}.mp3", (normal, ligero))
    j3 = rondas(list(FORMAS), lambda k: CARPETA / f"forma_{k}.mp3", e["notas3"], 3, 3, guardar); forma = max(j3, key=j3.get)
    e["ganadora"], e["forma"] = gana, forma; guardar()
    g = e["voces"][gana]
    (config.DATOS / "voz.json").write_text(json.dumps({"prebuilt": gana, "nombre": g["nombre"], "genero": g["genero"], "elegida": True, "por": "casting", "actuacion": FORMAS[forma]},
                                                      ensure_ascii=False, indent=1), encoding="utf-8")
    ops = [{"n": i + 1, "nombre": e["voces"][v]["nombre"], "prebuilt": v, "genero": e["voces"][v]["genero"]} for i, (v, _) in enumerate(e["final"][:5])]
    (config.DATOS / "voces_candidatas.json").write_text(json.dumps({"ronda": 99, "opciones": ops}, ensure_ascii=False, indent=1), encoding="utf-8")
    razon = lambda v: next((str(d.get("por_que", "")) for d in e["notas2"].get(v, []) if d.get("por_que")), "")
    telegram.aviso_seguro(f"Casting de voces terminado: escuché {len(listas)} voces sin saber cuál era cuál. Gana «{g['nombre']}» y ya queda puesta en los próximos videos. Van las 5 finalistas:")
    for o in ops:
        telegram.audio(CARPETA / f"forma_{forma}.mp3" if o["n"] == 1 else clip(o["prebuilt"], "2"), f"{o['n']}. {o['nombre']} ({'hombre' if o['genero'] == 'male' else 'mujer'}). {razon(o['prebuilt'])}")
    telegram.mensaje("Si te gusta más otra, tócala y la cambio.", [[{"text": f"Usar {o['n']}", "callback_data": f"voz:{config.PRINCIPAL}:{o['n']}"} for o in ops]])
    return g["nombre"]


if __name__ == "__main__":
    config.usar_canal(config.PRINCIPAL)
    try:
        if json.loads((config.DATOS / "voz.json").read_text(encoding="utf-8")).get("elegida"):
            print("La voz ya está elegida; nada que hacer"); raise SystemExit
    except (OSError, ValueError):
        pass
    _gestor._es_voz = lambda ambito: False  # el cupo gastado por los videos es de otro modelo: aquí no cuenta
    _gestor._avisar = lambda url, texto: print(texto, flush=True)  # sin llenar el chat de avisos de cupo
    _rama(False)
    try:
        print("Gana:", hacer())
    except SinCupo as x:
        print("Se acabó el cupo de Gemini por hoy en:", x, "— lo hecho queda guardado y otra corrida sigue desde ahí")
    finally:
        _rama(True)
