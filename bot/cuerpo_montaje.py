"""Montaje de los videos del cuerpo: limpia y amplía los cuadros, pone textos, efectos de sonido y voz."""
from __future__ import annotations

import subprocess
import wave
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from . import config

W, H, SR = 1080, 1920, 48000
FUENTE = str(config.RAIZ / "lienzo" / "fuentes" / "InterDisplay-Black.otf")


def _texto(t: str):
    """Letra y sombra (0..1) de un texto, en una o dos líneas centradas en la zona segura de Reels."""
    img = Image.new("L", (W, H), 0); d = ImageDraw.Draw(img); s = 104
    fuente = lambda: ImageFont.truetype(FUENTE, s)
    lineas = [t]
    if d.textlength(t, font=fuente()) > 900 and " " in t:
        ps = t.split(); k = min(range(1, len(ps)), key=lambda i: abs(len(" ".join(ps[:i])) - len(" ".join(ps[i:]))))
        lineas = [" ".join(ps[:k]), " ".join(ps[k:])]
    while s > 50 and max(d.textlength(x, font=fuente()) for x in lineas) > 900:
        s -= 2
    for i, x in enumerate(lineas):
        d.text((W / 2, 1390 + (i - (len(lineas) - 1) / 2) * s * 1.12), x, font=fuente(), fill=255, anchor="mm")
    m = np.asarray(img, np.float32) / 255
    return m[..., None], np.clip(cv2.GaussianBlur(m, (0, 0), 16) * 1.6, 0, .8)[..., None] * .85


def _leer(ruta: Path, respaldo):
    im = cv2.imread(str(ruta))
    return respaldo if im is None else im.astype(np.float32) / 255


def _color(hexa: str):
    """Color del texto (BGR 0..1); blanco si no se leería bien."""
    try:
        r, v, a = (int(hexa.strip("#")[i:i + 2], 16) / 255 for i in (0, 2, 4))
    except (ValueError, AttributeError):
        return np.ones(3, np.float32)
    return np.array([a, v, r] if .3 * r + .59 * v + .11 * a > .6 else [1, 1, 1], np.float32)


def _mover(x, escala=1., dx=0., estela=0., eje="zoom"):
    """Acerca o desplaza la imagen con su estela de movimiento."""
    acc, pasos = 0., 28 if estela else 1
    for k in range(pasos):
        q = k / pasos * estela
        s, d = (escala + q, dx) if eje == "zoom" else (escala, dx + q * W)
        M = np.float32([[s, 0, W / 2 * (1 - s) + d], [0, s, H / 2 * (1 - s)]])
        acc = acc + cv2.warpAffine(x, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    return acc / pasos


def _transicion(x, entra: str, i: int, sale: str, quedan: int):
    """entra = cómo empieza esta toma (i = cuadro); sale = cómo empieza la siguiente (quedan = cuadros que faltan)."""
    if i < 5:
        q = (1 - i / 5) ** 2
        if entra == "golpe":
            x = _mover(x, 1 + .13 * q, 14 * q * (-1) ** i)
        elif entra == "barrido":
            x = _mover(x, 1.02, .22 * W * q, .30 * q, "lado")
        elif entra == "destello":
            x = 1 - (1 - x) * (1 - .85 * q)
        elif entra == "atravesar":
            x = _mover(x, 1 + .25 * q, 0, .35 * q)
    if quedan < 4 and sale in ("barrido", "atravesar"):
        q = (1 - quedan / 4) ** 2
        x = _mover(x, 1.02, -.22 * W * q, -.30 * q, "lado") if sale == "barrido" else _mover(x, 1 + .5 * q, 0, .35 * q)
    return x


def _imagen(plan: dict, cuadros: Path, destino: Path) -> None:
    fps = plan["fps"]
    faltan = [f"t{k:03d}_{i:03d}" for k, t in enumerate(plan["tomas"]) for i in range(t["cuadros"])
              if not (cuadros / f"t{k:03d}_{i:03d}.png").exists()]
    if len(faltan) > .03 * plan["cuadros"]:
        raise RuntimeError(f"Faltan {len(faltan)} de {plan['cuadros']} cuadros; alguna máquina no terminó.")
    if faltan:
        print("Cuadros que faltan (se repite el anterior):", faltan[:10])
    yy, xx = np.mgrid[-1:1:H * 1j, -1:1:W * 1j]
    borde = (1 - .33 * np.clip((xx ** 2 * .7 + yy ** 2) / 1.7, 0, 1) ** 1.5)[..., None].astype(np.float32)
    g = np.random.default_rng(0)
    grano = [cv2.GaussianBlur(g.normal(0, 1, (H, W)).astype(np.float32), (0, 0), .8)[..., None] * .012 for _ in range(6)]
    textos = [dict(x, f0=round(x["t0"] * fps), f1=round(x["t1"] * fps)) for x in plan.get("textos", [])]
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}",
                           "-r", str(fps), "-i", "-", "-c:v", "libx264", "-crf", "19", "-preset", "veryfast",
                           "-pix_fmt", "yuv420p", str(destino)], stdin=subprocess.PIPE)
    tinta = _color(plan.get("color_texto", ""))
    n, actual, capa, ultimo = 0, None, None, np.zeros((960, 540, 3), np.float32)
    flujo = cv2.DISOpticalFlow_create(1)
    for k, t in enumerate(plan["tomas"]):
        im = []
        for i in range(t["cuadros"]):
            ultimo = _leer(cuadros / f"t{k:03d}_{i:03d}.png", ultimo); im.append(ultimo)
        entra = t.get("entrada", "corte") if k else "corte"
        sale = plan["tomas"][k + 1].get("entrada", "corte") if k + 1 < len(plan["tomas"]) else "corte"
        gris = [(cv2.cvtColor(x, cv2.COLOR_BGR2GRAY) * 255).astype(np.uint8) for x in im]
        h, w = gris[0].shape
        Y, X = np.mgrid[0:h, 0:w].astype(np.float32)
        for i in range(len(im)):
            acc, peso = im[i] * 1., np.ones((h, w, 1), np.float32)
            for j in (i - 1, i + 1):  # quita el parpadeo del ruido promediando vecinos alineados
                if 0 <= j < len(im):
                    fl = flujo.calc(gris[i], gris[j], None)
                    v = cv2.remap(im[j], X + fl[..., 0], Y + fl[..., 1], cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
                    e = cv2.GaussianBlur(np.abs(v - im[i]).max(2), (0, 0), 1.5)
                    q = (.7 * np.exp(-(e / .045) ** 2))[..., None]; acc += v * q; peso += q
            x = cv2.resize(acc / peso, (W, H), interpolation=cv2.INTER_LANCZOS4)
            x = np.clip(x + .55 * (x - cv2.GaussianBlur(x, (0, 0), 1.6)), 0, 1)
            x = _transicion(x, entra, i, sale, len(im) - 1 - i).astype(np.float32)
            b = np.clip(cv2.resize(x, (W // 4, H // 4), interpolation=cv2.INTER_AREA) - .62, 0, 1) * 1.5
            b = cv2.resize(cv2.GaussianBlur(b, (0, 0), 5) * .5 + cv2.GaussianBlur(b, (0, 0), 20) * .5, (W, H))
            x = (1 - (1 - x) * (1 - np.clip(b * .55, 0, 1))) * borde
            tx = next((z for z in textos if z["f0"] <= n < z["f1"]), None)
            if tx:
                if tx is not actual:
                    actual, capa = tx, _texto(tx["texto"])
                a = 1 - (1 - min(1, (n - tx["f0"] + 1) / 4)) ** 3
                x = x * (1 - capa[1] * a); x = x * (1 - capa[0] * a) + capa[0] * tinta * a
            ff.stdin.write((np.clip(x + grano[n % 6], 0, 1) * 255 + .5).astype(np.uint8).tobytes()); n += 1
    ff.stdin.close()
    if ff.wait() or n != plan["cuadros"]:
        raise RuntimeError("No se pudo codificar la imagen del video")


def _banda(x, a, b):
    """Filtro pasabanda suave por FFT (sin depender de scipy)."""
    f = np.fft.rfftfreq(len(x), 1 / SR); F = np.fft.rfft(x)
    return np.fft.irfft(F * (1 / (1 + (a / np.maximum(f, 1)) ** 4)) * (1 / (1 + (f / b) ** 4)), len(x))


def _efecto(nombre: str, l: float, g) -> np.ndarray | None:
    """Sonidos hechos con fórmulas (originales, sin derechos). l = lo que dura la toma."""
    N = lambda s: np.arange(int(s * SR)) / SR
    def suma(piezas, dur):
        y = np.zeros(int(dur * SR))
        for en, x in piezas:
            i = int(en * SR); x = x[:max(0, len(y) - i)]; y[i:i + len(x)] += x
        return y
    golpe = lambda f, s: np.sin(2 * np.pi * (f * N(s) + 44 * (1 - np.exp(-N(s) * 30)) / 30)) * np.exp(-N(s) * 13) * np.minimum(1, N(s) * 300)
    sube_baja = lambda x: np.sin(np.pi * np.clip(x / x[-1], 0, 1)) ** .7
    if nombre == "latido":
        return suma([p for k in range(int(l / .77) + 1) for p in ((k * .77, golpe(52, .4)), (k * .77 + .24, golpe(68, .3) * .65))], l)
    if nombre == "golpe":
        x = N(.9); return golpe(40, .9) * 1.2 + _banda(g.standard_normal(len(x)), 60, 900) * np.exp(-x * 14)
    if nombre == "burbujas":
        return suma([(a, np.sin(2 * np.pi * (f * N(.09) + f * 5 * N(.09) ** 2)) * np.exp(-N(.09) * 38) * .5)
                     for a, f in zip(np.sort(g.uniform(0, max(.1, l - .1), int(9 * l) + 3)), g.uniform(350, 1100, int(9 * l) + 3))], l)
    if nombre == "chispa":
        x = N(.4); y = _banda(g.standard_normal(len(x)), 1800, 9000) * (g.random(len(x)) > .55)
        return (y * .5 + .35 * np.sign(np.sin(2 * np.pi * 95 * x)) * np.sin(2 * np.pi * 2300 * x)) * np.exp(-x * 11)
    if nombre == "crujido":
        return suma([(a, _banda(g.standard_normal(int(.03 * SR)), 700, 5200) * np.exp(-N(.03) * 160) * v)
                     for a, v in zip(np.sort(g.uniform(0, .5, 22)), g.uniform(.4, 1.5, 22))], .6)
    if nombre == "tictac":
        return suma([(k * .25, np.sin(2 * np.pi * (1500 if k % 2 else 2000) * N(.04)) * np.exp(-N(.04) * 130)) for k in range(int(l / .25) + 1)], l)
    if nombre == "brillo":
        x = N(1.3); return sum(np.sin(2 * np.pi * f * x) * np.exp(-np.maximum(0, x - r) * 5) * (x >= r) * .3 for f, r in ((1318, 0), (1760, .07), (2637, .14), (3520, .21)))
    x = N(max(.4, l))
    if nombre in ("viento", "liquido"):
        a, b = (300, 2400) if nombre == "viento" else (90, 700)
        return _banda(g.standard_normal(len(x)), a, b) * sube_baja(x) * (1 if nombre == "viento" else 1.8 * (.6 + .4 * np.sin(2 * np.pi * 5 * x)))
    if nombre == "subida":
        q = x / x[-1]; return (.5 * np.sin(2 * np.pi * (140 * x + 330 * x * x / x[-1])) + _banda(g.standard_normal(len(x)), 600, 6000) * .5) * q ** 2.5
    return None


def _sonido(plan: dict, destino: Path) -> None:
    """Ambiente grave, el sonido que el director pidió en cada toma y un acento según la transición."""
    fps = plan["fps"]; dur = plan["cuadros"] / fps; n = int(dur * SR); t = np.arange(n) / SR; g = np.random.default_rng(1)
    amb, s = np.zeros((n, 2)), np.zeros((n, 2))

    def poner(x, en, v, pan=0.):
        i = int(en * SR)
        if i < 0: x, i = x[-i:], 0
        x = x[:max(0, n - i)]
        s[i:i + len(x), 0] += x * v * (1 - pan) ** .5; s[i:i + len(x), 1] += x * v * (1 + pan) ** .5

    for f, a in ((55, .10), (82.5, .05), (110.3, .04), (164.8, .02)):
        for c, d in ((0, .997), (1, 1.003)):
            amb[:, c] += a * (.75 + .25 * np.sin(t * .4 + f)) * np.sin(2 * np.pi * f * d * t + .6 * np.sin(t * .7 + f))
    nivel = np.ones(n)
    for k, tm in enumerate(plan["tomas"]):
        ini, l, pan = tm["inicio"] / fps, tm["cuadros"] / fps, (-1) ** k * .3
        e = tm.get("entrada", "corte")
        if k:  # soplido en los cortes: suave casi siempre, fuerte en barridos y al atravesar
            x = np.arange(int(.5 * SR)) / SR
            env = np.where(x < .34, (x / .34) ** 3, np.exp(-(x - .34) * 16))
            poner(_banda(g.standard_normal(len(x)), 500, 5200) * env, ini - .34, {"barrido": .6, "atravesar": .7}.get(e, .16), pan)
            if e in ("golpe", "atravesar"):
                poner(_efecto("golpe", 1, g), ini, .5)
            if e == "destello":
                poner(_efecto("brillo", 1, g), ini, .3)
        nombre = tm.get("sonido") or ""
        if nombre == "silencio":
            nivel[int(ini * SR):int((ini + l) * SR)] = .06
        elif nombre:
            x = _efecto(nombre, l, g)
            if x is not None:
                m = min(len(x), int(.04 * SR)); x[-m:] *= np.linspace(1, 0, m)
                poner(x / max(1e-6, np.abs(x).max()), ini, .55, pan * .5)
    nivel = np.convolve(np.pad(nivel, 1200, mode="edge"), np.ones(2401) / 2401, "valid")
    s = (s + amb * nivel[:, None]) * np.minimum(1, np.minimum(t / .05, (dur - t) / .4))[:, None]
    s = np.tanh(s * .9); s *= .5 / max(1e-6, np.abs(s).max())
    with wave.open(str(destino), "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((s * 32767).astype(np.int16).tobytes())


def montar(plan: dict, cuadros: Path, voz: Path, trabajo: Path, musica: Path | None = None, volumen: float = .16) -> Path:
    from .render import igualar_volumen
    mudo, fondo, final = trabajo / "mudo.mp4", trabajo / "fondo.wav", trabajo / "A.mp4"
    _imagen(plan, Path(cuadros), mudo)
    _sonido(plan, fondo)
    if musica and Path(musica).exists():  # la música de la página, debajo del ambiente
        con = trabajo / "fondo_musica.wav"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(fondo), "-stream_loop", "-1", "-i", str(musica), "-filter_complex",
                        f"[1:a]volume={volumen},aresample=48000[m];[0:a][m]amix=inputs=2:duration=first:normalize=0[a]",
                        "-map", "[a]", str(con)], check=True)
        fondo = con
    dur = plan["cuadros"] / plan["fps"]
    # el fondo baja solo cuando habla la voz
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(mudo), "-i", str(voz), "-i", str(fondo), "-filter_complex",
                    f"[1:a]aresample=48000,apad=whole_dur={dur:.3f},asplit=2[v][k];[2:a]volume=0.8,apad=whole_dur={dur:.3f}[f];"
                    "[f][k]sidechaincompress=threshold=0.03:ratio=5:attack=15:release=300[b];"
                    "[v][b]amix=inputs=2:duration=longest:normalize=0[a]",
                    "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
                    "-t", f"{dur:.3f}", "-movflags", "+faststart", str(final)], check=True)
    igualar_volumen(final)
    real = float(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=duration", "-of", "csv=p=0", str(final)],
                                capture_output=True, text=True).stdout.strip() or 0)
    if abs(real - dur) > .15:  # nunca sale un video con el final cortado
        raise RuntimeError(f"El video quedó de {real:.2f} s y tenía que durar {dur:.2f} s")
    return final
