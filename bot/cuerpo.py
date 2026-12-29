"""Motor «cuerpo»: cada video se modela desde cero en Blender. Nada se recicla de otro video.

Todo lo demás (temas virales, lecciones, series, gancho, verificación, voz, control, puntaje, horarios y publicación)
es el bot explicativo (producir.py). Aquí se hacen las imágenes, como en un estudio:
  1. Guion de planos: con la voz ya grabada, Claude decide qué escenas nuevas hacen falta y qué pasa en cada toma.
  2. Artistas: por cada escena, una sesión de Claude Code escribe el Blender, lo MIRA (blender/cuerpo/ver.py) y lo corrige.
  3. Revisión: una mirada al video entero en una lámina; lo flojo vuelve al artista.
  4. Render repartido en varias máquinas de GitHub (.github/workflows/cuerpo.yml), sin gastar tokens, y montaje.
Si se acaba el límite de Claude, lo ya hecho queda guardado y se sigue desde ahí.

El estudio se actualiza solo: usa siempre el Claude más capaz y el Blender más nuevo que funcione, apunta lo que
aprende en cada video (data/tecnicas.json) y cada dos semanas busca técnicas nuevas.
"""
from __future__ import annotations

import base64
import gzip
import hashlib
import json
import os
import re
import shutil
import subprocess
import time
import unicodedata
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path

from . import config

FPS = 24
BLENDER = config.RAIZ / "blender" / "cuerpo"
PYTHON = os.environ.get("PYTHON_BLENDER", str(config.RAIZ / "vendor" / "blender-venv" / "bin" / "python"))
WORKFLOW = "cuerpo.yml"


def _norm(s) -> str:
    s = unicodedata.normalize("NFD", str(s).lower())
    return re.sub(r"[^a-z0-9]", "", "".join(c for c in s if unicodedata.category(c) != "Mn"))


# ---------------------------------------------------------------- memoria del estudio
def _tecnicas() -> dict:
    try:
        return json.loads((config.DATOS / "tecnicas.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {"aprendido": [], "novedades": [], "escenas": []}


def _guardar_tecnicas(d: dict) -> None:
    d["aprendido"], d["escenas"], d["novedades"] = d["aprendido"][-30:], d["escenas"][-80:], d["novedades"][-12:]
    config.DATOS.mkdir(parents=True, exist_ok=True)
    (config.DATOS / "tecnicas.json").write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")


def actualizarse(claude, cfg: dict) -> None:
    """Cada dos semanas, una búsqueda de técnicas nuevas de Blender y de los estilos 3D que están funcionando."""
    d = _tecnicas()
    try:
        if datetime.now(timezone.utc) - datetime.fromisoformat(d["fecha_novedades"]) < timedelta(
                days=float(cfg["produccion"].get("novedades_cada_dias", 14))):
            return
    except (KeyError, ValueError):
        pass
    try:
        r = claude.json("Eres director técnico de un estudio que hace Reels 3D de ciencia con Blender por código (bpy, Cycles en CPU).",
                        "Busca en internet qué hay de nuevo: (1) funciones de las últimas versiones de Blender útiles por código para "
                        "materiales orgánicos, ruido, dispersión, desenfoque y render rápido en CPU; (2) qué estilo de imagen, cámara y "
                        "ritmo usan hoy los videos cortos 3D del cuerpo humano con millones de vistas. "
                        'Devuelve {"novedades": ["6 a 10 consejos concretos y aplicables, una línea cada uno, con el nombre exacto del nodo o parámetro"]}',
                        max_tokens=2500, web=True)
        nuevas = [str(x)[:300] for x in r.get("novedades") or []][:10]
        if nuevas:
            d["novedades"] = nuevas
        d["fecha_novedades"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
        _guardar_tecnicas(d)
    except Exception as e:  # noqa: BLE001
        if type(e).__name__ == "LimiteDeSuscripcion":
            raise
        print("Novedades del estudio: esta vez no se pudo:", str(e)[:200])


# ---------------------------------------------------------------- guion
def escribir_guion(claude, cfg: dict, tema: dict, estilo: dict) -> dict:
    from . import aprendizaje, habilidades
    from .equipo import profesional
    from .guionista import _bloque_serie, guia_del_nicho
    from .ritmo_voz import real
    p, canal = cfg["produccion"], cfg["canal"]
    ritmo = real(float(p.get("palabras_por_segundo", 2.5)))
    minimo, maximo = int(p["duracion_min"] * ritmo), int(p["duracion_max"] * ritmo)
    system = (profesional("guionista") + "Eres guionista de videos cortos para Facebook Reels en "
              f"{canal['idioma']}. Cuentas el cuerpo humano, por dentro y por fuera, como un viaje: frases cortas, ritmo natural "
              "y asombro. Cada dato es cierto y tiene fuente confiable: investiga antes de escribir.")
    usuario = f"""Tema: {tema['tema']}
Ángulo: {tema.get('angulo', '')}
Gancho propuesto: {tema.get('gancho', '')}
Tipo de gancho: {estilo.get('tipo_gancho', '')}
Formato ganador: {estilo.get('estructura', '')}
{_bloque_serie(tema, estilo, cfg)}{aprendizaje.texto_lecciones()}{habilidades.bloque(cfg, "guion")}{guia_del_nicho(cfg)}
Las imágenes se modelan en 3D solo para este video, así que piensa en grande: lugares y momentos del cuerpo que nadie ha visto.

Reglas:
- Entre {minimo} y {maximo} palabras en total, en 8 a 12 escenas. Cada escena, una idea de 4 a 7 segundos que se pueda VER.
- La primera frase ES el gancho (6 a 12 palabras), sin saludo; promete algo que solo se cobra al final.
- Una sola historia con orden: cada escena lleva a la siguiente y pasa en un lugar o a una escala distinta. Una vuelta de tuerca a mitad.
- La respuesta prometida se entrega antes del final, y la última frase se encadena con la primera
  (salvo que arriba se pida una SERIE con otro final).
- Explica cómo funciona, NUNCA qué es bueno o malo para la salud: sin consejos, enfermedades ni riesgos.
- Nombres técnicos solo si los explicas en la misma frase. Números escritos como se pronuncian.
- "concepto": 1 a 4 palabras dichas TAL CUAL en la voz de esa escena (texto grande en pantalla).

Devuelve JSON:
{{"titulo": "máx. 60 caracteres", "descripcion": "1 a 2 frases", "portada": "3 A 6 PALABRAS",
 "pregunta_comentarios": "pregunta corta", "hashtags": ["3 a 5, específicos"],
 "datos_clave": [{{"dato": "...", "fuente": "url"}}],
 "escenas": [{{"voz": "...", "concepto": "...", "palabra_clave": "palabra de la voz", "visual": "qué se ve y qué pasa",
   "tono_voz": "in English, how it is acted"}}]}}"""
    return claude.json(system, usuario, max_tokens=7000, web=True)


# ---------------------------------------------------------------- guion de planos
def palabras_de(tiempos: dict) -> list[dict]:
    return [{"w": p["w"], "t": e["inicio"] + float(p["t"])} for e in tiempos["escenas"] for p in e.get("palabras") or []]


def _pedido_planos(guion: dict, tiempos: dict, cfg: dict) -> tuple[str, str]:
    p, d = cfg["produccion"], _tecnicas()
    ps, total = palabras_de(tiempos), float(tiempos["total"])
    voz = " ".join(f"[{i}|{x['t']:.1f}s]{x['w']}" for i, x in enumerate(ps))
    escenas = int(p.get("escenas_nuevas", 9))
    tomas = max(escenas, round(total / float(p.get("toma_objetivo", 1.7))))
    system = ("Eres director de fotografía de documentales de ciencia en 3D y de Reels con millones de vistas. Planeas qué se ve en cada "
              "segundo. Odias repetir un plano. Todo se modela en Blender con fórmulas: tejidos, células, órganos, fluidos y partes del "
              "cuerpo salen muy bien; caras humanas y personas haciendo cosas, no.")
    usuario = f"""GUION ({total:.0f} segundos). Cada palabra lleva [número|segundo en que se dice]:
{voz}

Idea de cada escena del guionista: {json.dumps([e.get('visual', '') for e in guion['escenas']], ensure_ascii=False)}

Diseña el video: {escenas} escenas 3D NUEVAS y distintas entre sí, con unas {tomas} tomas en total.
- "escena" = un lugar modelado (por ejemplo «la epiglotis cerrándose sobre la tráquea, vista desde la garganta»). Cada una con su propio
  lugar, escala, forma, colores y luz: que al pasar de una a otra parezca otro mundo. La primera es la más impactante.
- Cada escena tiene 3 a 5 tomas SEGUIDAS y no vuelve a salir después (salvo la última, que puede rimar con la primera desde otro ángulo).
- Cada toma dura 1,2 a 2 segundos y se diferencia mucho de la anterior: otra distancia (macro, medio, general), otro ángulo (desde dentro,
  a ras, desde arriba, siguiendo al objeto) y sobre todo OTRA COSA que pasa. Di la acción, no «se ve X».
- La imagen muestra lo que se dice en ESE momento. Nada de relleno ni de partes del cuerpo que no vienen al caso.
- Evita lo típico: cuerpo azul translúcido, neuronas flotando, doble hélice girando, salvo que el guion hable justo de eso.
Escenas de videos anteriores (no las repitas; si toca el mismo órgano, que sea otro lugar, otro momento y otro aspecto):
{chr(10).join('- ' + x for x in d['escenas'][-45:]) or '- ninguna todavía'}

Devuelve JSON:
{{"escenas": [{{"id": "una_palabra", "lugar": "qué es, con su forma real, texturas y tamaño relativo", "accion": "qué ocurre de principio a fin de la escena",
  "color": "paleta y luz", "ejemplo": "el más útil por su técnica: {', '.join(sorted(f.stem for f in (BLENDER / 'ejemplos').glob('*.py')))}",
  "tomas": [{{"desde": 0, "plano": "cámara: distancia, ángulo y recorrido", "pasa": "lo que ocurre en esta toma"}}]}}]}}
"desde" es el NÚMERO de la palabra donde entra la toma. La primera toma del video es 0 y van en orden."""
    return system, usuario


def revisar_planos(planos: dict, tiempos: dict, cfg: dict) -> tuple[dict, list[str]]:
    """Pone los planos en cuadros exactos. Devuelve (plan, problemas). El plan siempre llena el video."""
    ps, total = palabras_de(tiempos), float(tiempos["total"])
    corta, larga = float(cfg["produccion"].get("toma_min", 1.1)), float(cfg["produccion"].get("toma_max", 2.6))
    fallos, escenas, lista = [], {}, []
    for n, e in enumerate(planos.get("escenas") or []):
        if not isinstance(e, dict) or not e.get("tomas"):
            continue
        ident = (_norm(e.get("id") or "") or f"escena{n}")[:18]
        while ident in escenas or ident[0].isdigit():
            ident = f"e{n}{ident}"[:18]
        escenas[ident] = {**e, "id": ident, "tomas": {}}
        for k, t in enumerate(e["tomas"], 1):
            try:
                i = max(0, min(len(ps) - 1, int(t.get("desde", 0))))
            except (TypeError, ValueError, AttributeError):
                fallos.append(f"la toma {k} de «{ident}» no tiene un número de palabra en \"desde\""); continue
            lista.append((ps[i]["t"] if ps else 0.0, ident, f"t{k}", t))
    if not lista:
        raise ValueError("el guion de planos llegó vacío")
    if [x[0] for x in lista] != sorted(x[0] for x in lista):
        fallos.append("hay tomas desordenadas: \"desde\" tiene que ir creciendo a lo largo de todo el video")
        lista.sort(key=lambda x: x[0])
    limpia = [(0.0, *lista[0][1:])]
    for x in lista[1:]:
        if x[0] - limpia[-1][0] < corta * .7 or total - x[0] < corta * .6:
            fallos.append(f"la toma {x[2]} de «{x[1]}» dura demasiado poco")
        else:
            limpia.append(x)
    fin, tomas, inicio_escena = max(1, round(total * FPS)), [], {}
    for i, (seg, ident, toma, t) in enumerate(limpia):
        a, b = round(seg * FPS), (round(limpia[i + 1][0] * FPS) if i + 1 < len(limpia) else fin)
        if (b - a) / FPS > larga:
            fallos.append(f"la toma {toma} de «{ident}» (segundo {seg:.1f}) dura {(b - a) / FPS:.1f} s: pártela en dos distintas")
        # el tiempo de la escena sigue corriendo de una toma a la siguiente
        t0 = inicio_escena.get(ident, 0.0); inicio_escena[ident] = t0 + (b - a) / FPS
        tomas.append({"escena": ident, "toma": toma, "inicio": a, "cuadros": b - a, "t0": round(t0, 3)})
        escenas[ident]["tomas"][toma] = {"plano": str(t.get("plano", "")), "pasa": str(t.get("pasa", "")), "t0": round(t0, 3),
                                         "dura": round((b - a) / FPS, 2),
                                         "voz": " ".join(p["w"] for p in ps if seg - .05 <= p["t"] < b / FPS - .05)}
    escenas = {k: v for k, v in escenas.items() if v["tomas"]}
    if len(escenas) < min(6, max(2, total / 9)):
        fallos.append(f"solo hay {len(escenas)} escenas: hacen falta más lugares distintos")
    assert sum(t["cuadros"] for t in tomas) == fin
    return {"fps": FPS, "cuadros": fin, "tomas": tomas, "escenas": escenas}, fallos


def planear(claude, guion: dict, tiempos: dict, cfg: dict) -> dict:
    system, usuario = _pedido_planos(guion, tiempos, cfg)
    modelo = claude.modelo_escenas
    planos = claude.json(system, usuario, modelo=modelo, max_tokens=9000)
    plan, fallos = revisar_planos(planos, tiempos, cfg)
    if fallos:
        print("Guion de planos con problemas:", fallos[:8])
        otro = claude.json(system, usuario + "\n\nTu versión anterior:\n" + json.dumps(planos, ensure_ascii=False)
                           + "\nCorrige esto y devuelve el JSON completo:\n- " + "\n- ".join(fallos[:12]), modelo=modelo, max_tokens=9000)
        try:
            plan2, fallos2 = revisar_planos(otro, tiempos, cfg)
            if len(fallos2) <= len(fallos):
                plan = plan2
        except ValueError as e:
            print("La corrección no sirvió:", e)
    return plan


def textos(guion: dict, tiempos: dict, cfg: dict) -> list:
    """Textos en pantalla: [{t0, t1, texto}] en segundos."""
    r, total = [], float(tiempos["total"])
    for esc, t in zip(guion["escenas"], tiempos["escenas"]):
        ps, fin = t.get("palabras") or [], t["inicio"] + t["duracion"]
        if cfg["produccion"].get("texto") == "palabras":
            for k in range(0, len(ps), 3):
                a = t["inicio"] + float(ps[k]["t"])
                b = t["inicio"] + float(ps[k + 3]["t"]) if k + 3 < len(ps) else fin
                r.append({"t0": a, "t1": min(b, total), "texto": " ".join(p["w"] for p in ps[k:k + 3])})
        elif esc.get("concepto"):
            c = [_norm(w) for w in esc["concepto"].split()]
            ws = [_norm(p["w"]) for p in ps]
            k = next((i for i in range(len(ws)) if ws[i:i + len(c)] == c), None)
            a = t["inicio"] + (float(ps[k]["t"]) if k is not None else .15)
            r.append({"t0": a, "t1": min(max(a + 1.2, min(fin, a + 2.6)), total), "texto": str(esc["concepto"])})
    for x, y in zip(r, r[1:]):
        x["t1"] = min(x["t1"], y["t0"])
    return r


# ---------------------------------------------------------------- artistas
def _taller(plan: dict, trabajo: Path) -> Path:
    """Carpeta donde trabajan los artistas: las herramientas, los ejemplos y sus escenas. Sin claves ni código del bot."""
    t = trabajo / "taller"
    t.mkdir(parents=True, exist_ok=True)
    for f in ("lib.py", "render.py", "ver.py"):
        shutil.copy(BLENDER / f, t / f)
    shutil.copytree(BLENDER / "ejemplos", t / "ejemplos", dirs_exist_ok=True)
    (t / "tomas.json").write_text(json.dumps({k: {n: {"t0": x["t0"], "dura": x["dura"]} for n, x in e["tomas"].items()}
                                              for k, e in plan["escenas"].items()}), encoding="utf-8")
    ver = t / "ver"
    ver.write_text(f'#!/bin/sh\ncd "$(dirname "$0")"\ntimeout 420 "{PYTHON}" ver.py "$@" 2>&1 | grep -vE "^[0-9:.]+ +(cycles|render) |^$" | tail -40\n')
    ver.chmod(0o755)
    return t


def _comprobar(taller: Path, ident: str) -> str:
    """'' si la escena se construye y se dibuja; si no, el error. No usa Claude."""
    if not (taller / f"{ident}.py").exists():
        return f"no existe el archivo {ident}.py"
    limpio = {k: v for k, v in os.environ.items() if k in ("PATH", "HOME", "LANG", "TMPDIR", "LD_LIBRARY_PATH")}
    r = subprocess.run([str(taller / "ver"), f"{ident}.py"], capture_output=True, text=True, cwd=taller, env=limpio, timeout=600)
    salida = r.stdout[-1800:]
    return "" if "Mira la imagen" in salida and "ERROR" not in salida else (salida or "no dio ninguna salida")


def _pedido_escena(e: dict, plan: dict) -> str:
    d = _tecnicas()
    tomas = "\n".join(f"- {n}: {t['dura']} s (t de {t['t0']:.1f} a {t['t0'] + t['dura']:.1f}). Se oye: «{t['voz']}». PASA: {t['pasa']}. "
                      f"CÁMARA: {t['plano']}" for n, t in e["tomas"].items())
    otras = "; ".join(f"{x['lugar'][:90]} ({x.get('color', '')[:50]})" for k, x in plan["escenas"].items() if k != e["id"])
    extra = ""
    if d["aprendido"]:
        extra += "\nApuntes del estudio (de videos anteriores):\n" + "\n".join("- " + x for x in d["aprendido"][-14:])
    if d["novedades"]:
        extra += "\nNovedades técnicas:\n" + "\n".join("- " + x for x in d["novedades"])
    return f"""Haz la escena `{e['id']}.py`.
LUGAR: {e.get('lugar', '')}
QUÉ OCURRE: {e.get('accion', '')}
COLOR Y LUZ: {e.get('color', '')}
TOMAS (una vista por cada una, con estos nombres exactos):
{tomas}

Las otras escenas del video, para que la tuya no se parezca: {otras}
Lee antes `ejemplos/{e.get('ejemplo') if (BLENDER / 'ejemplos' / (str(e.get('ejemplo')) + '.py')).exists() else 'estomago'}.py` para ver el nivel de detalle y la técnica (no lo copies).{extra}"""


def hacer_escena(claude, cfg: dict, plan: dict, ident: str, taller: Path, arreglo: str = "") -> str | None:
    """Una sesión de artista: escribe, mira y corrige. Devuelve el código, o None si no hubo manera."""
    p, archivo = cfg["produccion"], taller / f"{ident}.py"
    manual = (BLENDER / "MANUAL.md").read_text(encoding="utf-8")
    pedido = _pedido_escena(plan["escenas"][ident], plan)
    if arreglo:
        pedido += f"\n\nLa escena YA EXISTE. Ábrela y su imagen vista_{ident}.png, y corrige SOLO esto:\n{arreglo}"
    antes = archivo.read_text(encoding="utf-8") if archivo.exists() else None
    for intento in range(2):
        r = claude.agente(manual, pedido, taller, modelo=claude.modelo_escenas, turnos=int(p.get("turnos_artista", 30)),
                          minutos=float(p.get("minutos_artista", 25)))
        error = _comprobar(taller, ident)
        if not error:
            m = re.search(r"APRENDIDO:\s*(.+)", r or "")
            if m:
                APRENDIDO.append(m.group(1).strip()[:260])
            return archivo.read_text(encoding="utf-8")
        print(f"Escena {ident}: no se dibuja (intento {intento + 1}): {error[-300:]}")
        pedido += f"\n\nAhora mismo `./ver {ident}.py` falla. Arréglalo:\n{error}"
    if antes is not None and arreglo:  # la corrección salió peor: se queda la que servía
        archivo.write_text(antes, encoding="utf-8")
        return antes
    return None


APRENDIDO: list = []


def _lamina(plan: dict, taller: Path, destino: Path) -> Path | None:
    """Todas las tomas en una imagen, en orden, para juzgar el video entero de una mirada."""
    from PIL import Image, ImageDraw
    cuadros = []
    for ident, e in plan["escenas"].items():
        f = taller / f"vista_{ident}.png"
        if not f.exists():
            continue
        im = Image.open(f).convert("RGB")
        for c, n in enumerate(list(e["tomas"])):
            if 300 * (c + 1) <= im.width:
                x = im.crop((300 * c, 40 + 533, 300 * (c + 1), 40 + 1066)).resize((180, 320)); cuadros.append((f"{ident}.{n}", x))
    if not cuadros:
        return None
    col = 9
    hoja = Image.new("RGB", (180 * col, 338 * -(-len(cuadros) // col))); d = ImageDraw.Draw(hoja)
    for i, (n, x) in enumerate(cuadros):
        hoja.paste(x, (180 * (i % col), 338 * (i // col) + 18)); d.text((180 * (i % col) + 4, 338 * (i // col) + 3), n, fill=(255, 255, 255))
    hoja.save(destino)
    return destino


def _revisar(claude, plan: dict, taller: Path, trabajo: Path, maximo: int) -> dict:
    """Qué escenas hay que rehacer (id -> qué corregir). Una sola mirada de Claude."""
    from .claude import imagen
    lamina = _lamina(plan, taller, trabajo / "lamina.png")
    if not lamina or maximo <= 0:
        return {}
    guia = "\n".join(f"- {k}.{n}: se oye «{t['voz']}»; debe verse: {t['pasa']}" for k, e in plan["escenas"].items() for n, t in e["tomas"].items())
    r = claude.json("Eres el director de un estudio de Reels 3D de ciencia. Juzgas con dureza: solo pasa lo que parece hecho por un estudio profesional.",
                    [{"type": "text", "text": f"Este es el video entero, toma por toma (cada cuadro lleva escena.toma):\n{guia}\n\nBusca lo peor: no se entiende qué "
                      "es, está liso o parece juguete, mal encuadrado, oscuro o quemado, no muestra lo que se dice, o dos tomas casi iguales. "
                      f"Elige como mucho {maximo} escenas, solo si de verdad mejoran rehaciendo algo concreto. "
                      'Devuelve {"rehacer": [{"escena": "id", "que": "qué está mal en qué tomas y cómo debe quedar"}]}; lista vacía si todo está bien.'},
                     imagen(lamina)], modelo=claude.modelo_escenas, max_tokens=2500)
    return {x["escena"]: str(x.get("que", "")) for x in (r.get("rehacer") or [])[:maximo] if isinstance(x, dict) and x.get("escena") in plan["escenas"]}


def _repartir_tiempo(plan: dict, malas: set) -> dict:
    """Si una escena no salió, su tiempo pasa a la toma vecina (que sigue avanzando): nunca se recicla nada."""
    tomas = []
    for t in plan["tomas"]:
        if t["escena"] not in malas:
            tomas.append(dict(t))
        elif tomas:
            tomas[-1]["cuadros"] += t["cuadros"]
    primero = next(t for t in plan["tomas"] if t["escena"] not in malas)
    falta = primero["inicio"]
    if falta:
        tomas[0]["cuadros"] += falta
    n = 0
    for t in tomas:
        t["inicio"] = n; n += t["cuadros"]
    assert n == plan["cuadros"]
    return {**plan, "tomas": tomas, "escenas": {k: v for k, v in plan["escenas"].items() if k not in malas}}


def modelar(claude, cfg: dict, guion: dict, tiempos: dict, trabajo: Path, avance: dict) -> dict:
    """Plan + escenas nuevas, guardando cada paso. Devuelve el plan con el código de cada escena."""
    from . import reanudar
    p = cfg["produccion"]

    def guardar():
        reanudar._guardar(reanudar.EN_CURSO, {k: v for k, v in avance.items() if k != "reanudado"})

    if avance.get("plan_3d") and avance["plan_3d"]["cuadros"] == max(1, round(float(tiempos["total"]) * FPS)):
        plan = avance["plan_3d"]
    elif avance.get("plan_3d") and avance.get("planos_3d"):  # se reanudó con otra voz: mismos planos, tiempos nuevos
        plan, _ = revisar_planos(avance["planos_3d"], tiempos, cfg)
    else:
        actualizarse(claude, cfg)
        print("Diseñando el video plano por plano")
        plan = planear(claude, guion, tiempos, cfg)
        ps = palabras_de(tiempos); orden = {(t["escena"], t["toma"]): t["inicio"] / FPS for t in plan["tomas"]}
        cerca = lambda s: min(range(len(ps)), key=lambda i: abs(ps[i]["t"] - s)) if s else 0
        avance["planos_3d"] = {"escenas": [{**e, "tomas": [{**t, "desde": cerca(orden[(k, n)])} for n, t in e["tomas"].items()]}
                                           for k, e in plan["escenas"].items()]}
    avance["plan_3d"] = plan
    codigos = avance.setdefault("codigo_3d", {})
    guardar()
    taller = _taller(plan, trabajo)
    for k, c in codigos.items():
        (taller / f"{k}.py").write_text(c, encoding="utf-8")
    faltan = [k for k in plan["escenas"] if k not in codigos]
    print(f"{len(plan['escenas'])} escenas nuevas, {len(plan['tomas'])} tomas; faltan {len(faltan)} por modelar")
    malas, limite = set(), None

    def una(k):
        nonlocal limite
        if limite:
            return
        try:
            c = hacer_escena(claude, cfg, plan, k, taller)
        except Exception as e:  # noqa: BLE001
            if type(e).__name__ == "LimiteDeSuscripcion":
                limite = e
                return
            print(f"Escena {k}: {type(e).__name__}: {str(e)[:300]}")
            c = None
        if c:
            codigos[k] = c; guardar(); print(f"Escena {k}: lista ({len(codigos)} de {len(plan['escenas'])})")
        else:
            malas.add(k)

    with ThreadPoolExecutor(max_workers=int(p.get("artistas", 2))) as hilos:
        list(hilos.map(una, faltan))
    if limite:
        raise limite  # el bot espera a que se renueve y sigue con las que faltan
    if len(malas) > max(1, len(plan["escenas"]) // 3):
        raise RuntimeError(f"No se pudieron modelar {len(malas)} de {len(plan['escenas'])} escenas")
    if malas:
        plan = _repartir_tiempo(plan, malas)
    if not avance.get("revisado_3d"):
        for k in plan["escenas"]:
            if not (taller / f"vista_{k}.png").exists():
                _comprobar(taller, k)
        rehacer = _revisar(claude, plan, taller, trabajo, int(p.get("escenas_a_corregir", 3)))
        print("Revisión del director:", rehacer or "todo bien")
        with ThreadPoolExecutor(max_workers=int(p.get("artistas", 2))) as hilos:
            for k, c in hilos.map(lambda kv: (kv[0], hacer_escena(claude, cfg, plan, kv[0], taller, kv[1])), rehacer.items()):
                if c:
                    codigos[k] = c
        avance["revisado_3d"] = True; guardar()
        d = _tecnicas()
        d["aprendido"] += [x for x in APRENDIDO if x not in d["aprendido"]]; APRENDIDO.clear()
        d["escenas"] += [str(e.get("lugar", ""))[:140] for e in plan["escenas"].values()]
        _guardar_tecnicas(d)
        _lamina(plan, taller, trabajo / "lamina.png")
    return {**plan, "codigo": {k: codigos[k] for k in plan["escenas"]}}


# ---------------------------------------------------------------- render en GitHub
def _gh(*args, intentos: int = 4) -> str:
    error = ""
    for i in range(intentos):
        r = subprocess.run(["gh", *args], capture_output=True, text=True)
        if r.returncode == 0:
            return r.stdout
        error = (r.stderr or r.stdout)[-400:]
        time.sleep(10 * (i + 1))
    raise RuntimeError(f"GitHub no respondió ({' '.join(args[:2])}): {error}")


def _buscar(nombre: str) -> dict | None:
    datos = json.loads(_gh("run", "list", "--workflow", WORKFLOW, "--limit", "40", "--json",
                           "databaseId,displayTitle,status,conclusion") or "[]")
    return next((r for r in datos if r["displayTitle"] == nombre), None)


def empacar(plan: dict) -> str:
    """El plan con el código, comprimido (GitHub acepta hasta 65.000 caracteres por lanzamiento)."""
    corto = {"codigo": plan["codigo"], "tomas": [{k: t[k] for k in ("escena", "toma", "cuadros", "t0")} for t in plan["tomas"]]}
    b = base64.b64encode(gzip.compress(json.dumps(corto, ensure_ascii=False, separators=(",", ":")).encode(), 9)).decode()
    if len(b) > 60000:
        raise RuntimeError(f"Las escenas ocupan demasiado para enviarlas ({len(b)} caracteres)")
    return b


def _lanzar(plan: dict, nombre: str, p: dict) -> None:
    n = max(1, min(15, int(p.get("maquinas", 12))))  # 15 como mucho: deja sitio a los otros bots
    rama = os.environ.get("GITHUB_REF_NAME", "")
    _gh("workflow", "run", WORKFLOW, *(["--ref", rama] if rama else []), "-f", f"nombre={nombre}", "-f", "plan=" + empacar(plan),
        "-f", f"partes={json.dumps(list(range(n)))}", "-f", f"n={n}", "-f", f"calidad={p.get('calidad_render', 'normal')}",
        "-f", f"blender={os.environ.get('VERSION_BLENDER', '')}")


def dibujar(plan: dict, trabajo: Path, avance: dict, p: dict, latido=None, dormir=time.sleep) -> Path:
    """Reparte el render, espera a que termine y baja los cuadros. Si falla una máquina, la repite una vez."""
    huella = hashlib.sha1(json.dumps([plan["tomas"], plan["codigo"]], sort_keys=True).encode()).hexdigest()[:10]
    nombre = f"Render cuerpo {huella}"
    if avance.get("render_cuerpo") != nombre or not _buscar(nombre):  # si se reanuda, no se repite lo ya dibujado
        _lanzar(plan, nombre, p)
        avance["render_cuerpo"] = nombre
        print(f"Render en marcha: {plan['cuadros']} cuadros, {len(plan['tomas'])} tomas")
    inicio, repetido, ultimo_latido = time.monotonic(), False, time.monotonic()
    limite = float(p.get("minutos_render", 90)) * 60
    while True:
        dormir(30)
        run = _buscar(nombre)
        if run and run["status"] == "completed":
            if run["conclusion"] == "success" or repetido:
                break
            print("Falló alguna máquina; repito solo esas")
            _gh("run", "rerun", str(run["databaseId"]), "--failed")
            repetido = True
            dormir(60)
        if time.monotonic() - inicio > limite:
            raise RuntimeError(f"El render no terminó en {limite / 60:.0f} minutos")
        if latido and time.monotonic() - ultimo_latido > 1200:
            latido(); ultimo_latido = time.monotonic()
    cuadros = trabajo / "cuadros"
    shutil.rmtree(cuadros, ignore_errors=True)
    _gh("run", "download", str(run["databaseId"]), "-D", str(trabajo / "bajado"))
    cuadros.mkdir(parents=True)
    for f in (trabajo / "bajado").rglob("t*.png"):  # cada máquina deja su carpeta
        shutil.move(str(f), str(cuadros / f.name))
    shutil.rmtree(trabajo / "bajado", ignore_errors=True)
    print(f"Render listo en {(time.monotonic() - inicio) / 60:.0f} min")
    return cuadros


def renderizar(claude, cfg: dict, guion: dict, tiempos: dict, trabajo: Path, avance: dict, musica: Path | None = None,
               latido=None) -> Path:
    """Escenas nuevas + render repartido + montaje. Devuelve el video terminado (A.mp4)."""
    from . import reanudar
    from .cuerpo_montaje import montar
    p = cfg["produccion"]
    plan = modelar(claude, cfg, guion, tiempos, trabajo, avance)
    plan["textos"] = textos(guion, tiempos, cfg)
    (trabajo / "plan_cuerpo.json").write_text(json.dumps(plan, ensure_ascii=False, indent=1), encoding="utf-8")
    # Si el render falla (GitHub caído…), el próximo turno sigue desde aquí sin volver a gastar Claude; a la
    # tercera se suelta el video para no quedarse atascado.
    avance["intentos_render"] = int(avance.get("intentos_render", 0)) + 1
    reanudar._guardar(reanudar.EN_CURSO, {k: v for k, v in avance.items() if k != "reanudado"})
    try:
        cuadros = dibujar(plan, trabajo, avance, p, latido)
        final = montar(plan, cuadros, config.PUBLICO / tiempos["audio"], trabajo, musica, float(p.get("volumen_musica", .16)))
    except Exception:
        avance.pop("render_cuerpo", None)
        if avance["intentos_render"] >= 3:
            reanudar.terminar()
        else:
            reanudar._guardar(reanudar.EN_CURSO, {k: v for k, v in avance.items() if k != "reanudado"})
        raise
    shutil.rmtree(cuadros, ignore_errors=True)
    return final
