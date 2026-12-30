"""Motor «cuerpo»: cada video se modela desde cero en Blender. Nada se recicla de otro video.

Todo lo demás (temas virales, lecciones, series, gancho, verificación, voz, control, puntaje, horarios y publicación)
es el bot explicativo (producir.py). Aquí manda Claude en lo creativo, como en un estudio:
  0. Dirección: para cada video investiga e inventa la idea visual, el estilo, el ritmo, la duración y cuántas escenas lleva.
  1. Guion de planos: con la voz ya grabada, Claude decide qué escenas nuevas hacen falta y qué pasa en cada toma.
  2. Artistas: por cada 3 escenas, una sesión de Claude Code escribe el Blender, lo MIRA (blender/cuerpo/ver.py) y lo corrige.
  3. Revisión: una mirada al video entero en una lámina; lo flojo vuelve al artista.
  4. Render repartido en varias máquinas de GitHub (.github/workflows/cuerpo.yml), sin gastar tokens, y montaje.
Si se acaba el límite de Claude, lo ya hecho queda guardado y se sigue desde ahí.

El estudio se actualiza solo: usa siempre el Claude más capaz y el Blender más nuevo que funcione, apunta lo que
aprende en cada video (data/tecnicas.json) y cada semana busca técnicas nuevas y qué está funcionando.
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
ARRANQUE = time.monotonic()
COLA = 1.0  # segundos que respira la última imagen después de la voz


class SinTiempo(Exception):
    """La tarea de GitHub se acaba: se guarda lo hecho y otra tarea sigue desde ahí."""


def _quedan() -> float:
    """Minutos que le quedan a esta tarea de GitHub."""
    return float(os.environ.get("MINUTOS_TAREA", "340")) - (time.monotonic() - ARRANQUE) / 60


def _norm(s) -> str:
    s = unicodedata.normalize("NFD", str(s).lower())
    return re.sub(r"[^a-z0-9]", "", "".join(c for c in s if unicodedata.category(c) != "Mn"))


# ---------------------------------------------------------------- memoria del estudio
def _tecnicas() -> dict:
    try:
        d = json.loads((config.DATOS / "tecnicas.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        d = {}
    return {**{k: [] for k in ("aprendido", "novedades", "escenas", "virales", "visiones", "critica")}, **d}


def _guardar_tecnicas(d: dict) -> None:
    d["aprendido"], d["escenas"], d["novedades"] = d["aprendido"][-30:], d["escenas"][-240:], d["novedades"][-12:]
    d["virales"], d["visiones"], d["critica"] = d["virales"][-12:], d["visiones"][-25:], d["critica"][-14:]
    config.DATOS.mkdir(parents=True, exist_ok=True)
    (config.DATOS / "tecnicas.json").write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")


def actualizarse(claude, cfg: dict) -> None:
    """Cada semana, una búsqueda de técnicas nuevas de Blender y de los estilos 3D que están funcionando."""
    d = _tecnicas()
    try:
        if datetime.now(timezone.utc) - datetime.fromisoformat(d["fecha_novedades"]) < timedelta(
                days=float(cfg["produccion"].get("novedades_cada_dias", 7))):
            return
    except (KeyError, ValueError):
        pass
    try:
        r = claude.json("Eres director técnico de un estudio que hace Reels 3D de ciencia con Blender por código (bpy, Cycles en CPU).",
                        "Busca en internet qué hay de nuevo: (1) funciones de las últimas versiones de Blender útiles por código para "
                        "materiales orgánicos, ruido, dispersión, desenfoque y render rápido en CPU; (2) qué estilo de imagen, cámara y "
                        "ritmo usan hoy los videos cortos 3D del cuerpo humano con millones de vistas. "
                        'Devuelve {"novedades": ["6 a 10 consejos concretos y aplicables, una línea cada uno, con el nombre exacto del nodo o parámetro"], '
                        '"virales": ["5 a 8 hallazgos sobre qué engancha hoy en esos videos: arranque, estructura, cámara, humor, final; con el dato si lo hay"]}',
                        max_tokens=2500, web=True)
        nuevas = [str(x)[:300] for x in r.get("novedades") or []][:10]
        if nuevas:
            d["novedades"] = nuevas
        d["virales"] = [str(x)[:300] for x in r.get("virales") or []][:8] or d["virales"]
        d["fecha_novedades"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
        _guardar_tecnicas(d)
    except Exception as e:  # noqa: BLE001
        if type(e).__name__ == "LimiteDeSuscripcion":
            raise
        print("Novedades del estudio: esta vez no se pudo:", str(e)[:200])


# ---------------------------------------------------------------- guion
DURACION, POR_MINUTO = (45, 90), (14, 34)  # solo topes de seguridad: dentro decide Claude
SONIDOS = ("latido", "burbujas", "chispa", "golpe", "crujido", "viento", "liquido", "tictac", "brillo", "subida", "silencio")
ENTRADAS = ("corte", "golpe", "barrido", "destello", "atravesar")


def _entre(x, a, b, si_no):
    try:
        return max(a, min(b, float(x)))
    except (TypeError, ValueError):
        return si_no


def dirigir(claude, cfg: dict, tema: dict, estilo: dict) -> dict:
    """La visión del video. Claude investiga y decide todo lo creativo; aquí solo se cuidan los topes que aguanta la máquina."""
    from . import aprendizaje
    actualizarse(claude, cfg)
    d = _tecnicas()
    lista = lambda t, xs: f"\n{t}\n" + "\n".join("- " + str(x) for x in xs) + "\n" if xs else ""
    usuario = f"""DIRECCIÓN CREATIVA. Tema: {tema['tema']}
Ángulo: {tema.get('angulo', '')}
Gancho propuesto: {tema.get('gancho', '')}

{(config.RAIZ / 'bot' / 'prompts' / 'viral_cuerpo.md').read_text(encoding='utf-8')}{lista('Lo que está funcionando estas semanas:', d['virales'])}{aprendizaje.texto_lecciones()}{lista('Tu propia crítica de los videos anteriores (supéralos):', d['critica'])}{lista('Ideas visuales que YA usaste (haz otra cosa):', d['visiones'])}
Investiga primero en internet: cómo funciona esto DE VERDAD, paso a paso, y qué detalle asombroso casi nadie cuenta. Luego toma el
mando. Nadie te fija estilo, formato, ritmo ni número de escenas: inventa el video que tú no podrías dejar de ver.
- UNA idea visual que sostenga todo el video, propia de este tema: seguir a un personaje diminuto (una gota, una señal, una célula),
  una persecución, una avería, una fábrica, un tiempo congelado, un viaje hacia adentro, una carrera contra el reloj… u otra mejor.
- Explica UNA cosa a fondo. "pasos" es el mecanismo completo, de la causa al efecto, sin saltos: quien lo vea debe poder contárselo
  a otro. Cada paso provoca el siguiente y se puede MOSTRAR.
- Entretenimiento de verdad: tensión, un obstáculo, una sorpresa a mitad, alguna comparación inesperada o un toque de humor, y un
  final que recompense haber llegado.
- Todo se modela en Blender con código: tejidos, células, órganos, fluidos y objetos salen muy bien, y hay PERSONAS 3D adultas (cuerpo, cara con
  gestos, manos, ropa, pelo, poses) que pueden volverse de cristal para entrar en ellas. Lo que más vistas da en este nicho es justo eso: alguien a quien
  le pasa algo reconocible y, sin corte, la cámara se mete dentro a ver la causa. Mejor momentos quietos o gestos claros que acción
  complicada. Sin consejos de salud, enfermedades, heridas ni sangre derramada.

Devuelve JSON:
{{"idea": "la idea visual en 2 frases", "protagonista": "a qué o a quién seguimos y qué quiere o qué le pasa", "tono": "...",
 "look": "estilo de imagen de TODO el video: materiales, paleta, luz, lentes, atmósfera; que no se parezca a los anteriores",
 "pasos": ["8 a 16 pasos del mecanismo, en orden, concretos y con cifras ciertas"],
 "sorpresa": "el giro y en qué momento llega", "final": "qué revelación o imagen cierra",
 "ritmo": "dónde acelera, dónde respira", "duracion": segundos entre {DURACION[0]} y {DURACION[1]}: los que pida la explicación (lo normal, 50 a 65; más, solo si de verdad no se puede soltar),
 "escenas_3d": número de lugares distintos (muchos: entre {POR_MINUTO[0]} y {POR_MINUTO[1]} por minuto), "color_texto": "#RRGGBB claro",
 "datos_clave": [{{"dato": "...", "fuente": "url"}}]}}"""
    v = claude.json("Eres el director creativo de un estudio de videos 3D cortos que ve medio planeta: mitad divulgador, mitad cineasta. Arriesgas, "
                    "explicas con una claridad pasmosa y te aburre todo lo que parece una clase o una plantilla.", usuario,
                    modelo=claude.modelo_escenas, max_tokens=6000, web=True)
    v["duracion"] = _entre(v.get("duracion"), *DURACION, 65)
    v["escenas_3d"] = round(_entre(v.get("escenas_3d"), *(x * v["duracion"] / 60 for x in POR_MINUTO), 25 * v["duracion"] / 60))
    print(f"Visión: {v.get('idea', '')} | {v['duracion']:.0f} s, {v['escenas_3d']} escenas")
    return v


def _vision(guion: dict) -> str:
    v = guion.get("vision") or {}
    return "\n".join(f"{n}: {v[k]}" for k, n in (("idea", "IDEA"), ("protagonista", "PROTAGONISTA"), ("tono", "TONO"), ("look", "LOOK"),
                                                  ("sorpresa", "SORPRESA"), ("final", "FINAL"), ("ritmo", "RITMO")) if v.get(k))


def escribir_guion(claude, cfg: dict, tema: dict, estilo: dict) -> dict:
    from . import aprendizaje, habilidades
    from .equipo import profesional
    from .guionista import _bloque_serie, guia_del_nicho
    from .ritmo_voz import real
    vision = dirigir(claude, cfg, tema, estilo)
    ritmo = real(float(cfg["produccion"].get("palabras_por_segundo", 2.5)))
    palabras = int(vision["duracion"] * ritmo * .88)  # la voz real hace pausas entre escenas: un guion «justo» se alarga un 20 %
    system = (profesional("guionista") + "Eres guionista de videos cortos para Facebook Reels en "
              f"{cfg['canal']['idioma']}. Explicas lo complicado tan claro y tan entretenido que nadie se va. "
              "Cada dato es cierto y tiene fuente confiable: investiga antes de escribir.")
    usuario = f"""Tema: {tema['tema']}

LA VISIÓN DEL DIRECTOR
{_vision({"vision": vision})}
PASOS QUE HAY QUE EXPLICAR:
{chr(10).join(f'{i}. {x}' for i, x in enumerate(vision.get('pasos') or [], 1))}
DATOS: {json.dumps(vision.get('datos_clave') or [], ensure_ascii=False)}
{_bloque_serie(tema, estilo, cfg)}{aprendizaje.texto_lecciones()}{habilidades.bloque(cfg, "guion")}{guia_del_nicho(cfg)}
Las imágenes se modelan en 3D solo para este video: cualquier lugar o escala es posible.

Escribe la voz (unas {palabras} palabras; máximo {int(palabras * 1.08)}; si no cabe, quita un paso entero, no aprietes frases):
- Explica DETALLADAMENTE, escena a escena: cada escena es UN paso y deja claro qué ocurre, cómo y por qué lleva al siguiente. Ningún salto
  que obligue a adivinar. Di las cosas concretas («se abren miles de compuertas»), no generalidades («el cuerpo reacciona»).
- Tantas escenas como pasos o momentos haya (de 3 a 8 segundos cada una).
- La primera frase ES el gancho (6 a 12 palabras), en plena acción, sin saludo. Al cerrar una duda, abre otra.
- Suena a alguien contándoselo a un amigo: frases cortas, comparaciones de todos los días, sin relleno ni frases de documental viejo.
- La respuesta completa se entrega antes del final, y el cierre recompensa (salvo que arriba se pida una SERIE con otro final).
- Explica cómo funciona, NUNCA qué es bueno o malo para la salud: sin consejos, enfermedades ni riesgos.
- Nombres técnicos solo si los explicas en la misma frase. Números escritos como se pronuncian.
- "concepto": 1 a 4 palabras dichas TAL CUAL en la voz de esa escena (texto grande en pantalla). Se tiene que entender solo:
  «Noradrenalina» o «Paso de peatón» sueltos no dicen nada; «El pelo se levanta» sí.

Devuelve JSON:
{{"titulo": "máx. 60 caracteres", "descripcion": "1 a 2 frases", "portada": "3 A 6 PALABRAS",
 "pregunta_comentarios": "pregunta corta", "hashtags": ["3 a 5, específicos"],
 "datos_clave": [{{"dato": "...", "fuente": "url"}}],
 "escenas": [{{"voz": "...", "concepto": "...", "palabra_clave": "palabra de la voz", "visual": "qué se ve y qué pasa",
   "tono_voz": "in English, how it is acted"}}]}}"""
    guion = claude.json(system, usuario, max_tokens=12000, web=True)
    guion["vision"] = vision
    return guion


# ---------------------------------------------------------------- guion de planos
def palabras_de(tiempos: dict) -> list[dict]:
    return [{"w": p["w"], "t": e["inicio"] + float(p["t"])} for e in tiempos["escenas"] for p in e.get("palabras") or []]


def _cuantas(total: float, guion: dict) -> int:
    """Lugares distintos que lleva el video: los que pidió el director, ajustados a lo que duró la voz."""
    v = guion.get("vision") or {}
    por_minuto = _entre(float(v.get("escenas_3d") or 25) / float(v.get("duracion") or 60) * 60, *POR_MINUTO, 25)
    return max(2, round(total / 60 * por_minuto))


def _pedido_planos(guion: dict, tiempos: dict, cfg: dict) -> tuple[str, str]:
    d = _tecnicas()
    ps, total = palabras_de(tiempos), float(tiempos["total"])
    voz = " ".join(f"[{i}|{x['t']:.1f}s]{x['w']}" for i, x in enumerate(ps))
    system = ("Eres el director de un estudio de videos 3D cortos con millones de vistas. Decides qué se ve en cada segundo. Odias repetir un "
              "plano y odias las plantillas. Todo se modela en Blender con código: tejidos, células, órganos, fluidos, objetos y PERSONAS "
              "adultas con ropa, gestos y poses (que pueden volverse de cristal y dejar ver por dentro).")
    usuario = f"""TU VISIÓN
{_vision(guion) or 'Un viaje asombroso por dentro del cuerpo.'}

GUION ({total:.0f} segundos). Cada palabra lleva [número|segundo en que se dice]:
{voz}

Idea de cada escena del guionista: {json.dumps([e.get('visual', '') for e in guion['escenas']], ensure_ascii=False)}

Diseña el video: unas {_cuantas(total, guion)} escenas 3D NUEVAS, cada una un lugar distinto. El rumbo creativo es tuyo.
- La imagen EXPLICA: sin sonido se tiene que entender el proceso paso a paso. Cada toma muestra justo lo que se dice en ese momento, y lo
  que pasa en una es la causa de lo que pasa en la siguiente (algo entra, empuja, se abre, avisa, se rompe). Di la acción, no «se ve X».
- Si el tema se vive por fuera, muestra a la persona a la que le pasa (cara, manos, cuerpo) y entra desde ahí; vuelve a ella cuando el efecto se
  note. Siempre la misma persona: descríbela igual cada vez (edad, tono de piel, pelo, color de ropa).
- Hay un hilo: el protagonista o un color, forma u objeto suyo se reconoce de un lugar a otro.
- "escena" = un lugar modelado, con su forma, escala, y luz dentro del look del video. No vuelve a salir. Casi todas con una sola toma; dos
  seguidas solo si el momento lo pide. La primera es la más impactante y arranca en plena acción.
- Tú pones el ritmo: ráfagas de tomas de un segundo en la tensión, alguna de 3 o 4 en la revelación si de verdad pasan cosas en ella.
- Piensa como cineasta: subirte a lo que se mueve, atravesar una pared, la escala imposible, la cámara lenta, comparar con un objeto
  cotidiano modelado, el corte que rima en forma con el anterior, un momento gracioso. Sorprende varias veces.
- Que nunca se pierda DÓNDE estamos: al entrar en un lugar nuevo del cuerpo, la toma enseña de dónde venimos (se ve la piel, el órgano entero o la
  persona de cristal con ese punto encendido) o entra atravesándolo. Cada zona del cuerpo tiene su color de fondo; no pongas más de tres
  tomas seguidas en el mismo tejido con los mismos colores.
- Por dentro nunca van dos tomas seguidas sin algo que cualquiera reconozca (la cabeza de cristal, la mano, el pie, el órgano entero): los primeros planos de pliegues,
  tubos o fibras duran poco y van pegados a esa silueta. Justo donde se explica el paso MÁS difícil va la toma más clara, no la más abstracta.
- Si un experimento o una comparación tiene un «antes» y un «después», son dos encuadres distintos (la cara que reacciona llena uno de ellos), no el mismo plano repetido.
- Una comparación solo sirve si el objeto se reconoce en medio segundo, sin sonido y en un móvil: entero, en su postura típica y de cerca.
- "entrada" = cómo entra la toma: {', '.join(ENTRADAS)}. La mayoría, corte; las demás, solo donde signifiquen algo.
- "sonido" = lo que se oye si la imagen lo pide: {', '.join(SONIDOS)}; o nada. «silencio» quita el ambiente para dejar caer algo fuerte.
{'Tu crítica de los videos anteriores (no repitas esos fallos):' + chr(10) + chr(10).join('- ' + str(x) for x in d['critica'][-6:]) + chr(10) if d['critica'] else ''}Escenas de videos anteriores (no las repitas; si toca el mismo órgano, que sea otro lugar, otro momento y otro aspecto):
{chr(10).join('- ' + x[:100] for x in d['escenas'][-75:]) or '- ninguna todavía'}

Devuelve JSON:
{{"escenas": [{{"id": "una_palabra", "lugar": "qué es, con su forma real, texturas y tamaño relativo", "accion": "qué ocurre de principio a fin de la escena",
  "color": "paleta y luz", "ejemplo": "el más útil por su técnica: {', '.join(sorted(f.stem for f in (BLENDER / 'ejemplos').glob('*.py')))}",
  "tomas": [{{"desde": 0, "plano": "cámara: distancia, ángulo y recorrido", "pasa": "lo que ocurre en esta toma", "entrada": "corte", "sonido": ""}}]}}]}}
"desde" es el NÚMERO de la palabra donde entra la toma. La primera toma del video es 0 y van en orden."""
    return system, usuario


def revisar_planos(planos: dict, tiempos: dict, guion: dict) -> tuple[dict, list[str]]:
    """Pone los planos en cuadros exactos. Devuelve (plan, problemas). El plan siempre llena el video."""
    ps, total = palabras_de(tiempos), float(tiempos["total"])
    corta, larga = .7, 5.0  # menos no se entiende; más, se nota parado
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
        if x[0] - limpia[-1][0] < corta or total - x[0] < corta:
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
        tomas.append({"escena": ident, "toma": toma, "inicio": a, "cuadros": b - a, "t0": round(t0, 3),
                      "entrada": t.get("entrada") if t.get("entrada") in ENTRADAS else "corte",
                      "sonido": t.get("sonido") if t.get("sonido") in SONIDOS else ""})
        escenas[ident]["tomas"][toma] = {"plano": str(t.get("plano", "")), "pasa": str(t.get("pasa", "")), "entrada": tomas[-1]["entrada"],
                                         "sonido": tomas[-1]["sonido"], "t0": round(t0, 3),
                                         "dura": round((b - a) / FPS, 2),
                                         "voz": " ".join(p["w"] for p in ps if seg - .05 <= p["t"] < b / FPS - .05)}
    escenas = {k: v for k, v in escenas.items() if v["tomas"]}
    if len(escenas) < .8 * _cuantas(total, guion):
        fallos.append(f"solo hay {len(escenas)} escenas: tienen que ser unas {_cuantas(total, guion)}, cada una en un lugar distinto")
    assert sum(t["cuadros"] for t in tomas) == fin
    return {"fps": FPS, "cuadros": fin, "tomas": tomas, "escenas": escenas}, fallos


def planear(claude, guion: dict, tiempos: dict, cfg: dict) -> dict:
    system, usuario = _pedido_planos(guion, tiempos, cfg)
    modelo = claude.modelo_escenas
    planos = claude.json(system, usuario, modelo=modelo, max_tokens=24000)
    plan, fallos = revisar_planos(planos, tiempos, guion)
    if fallos:
        print("Guion de planos con problemas:", fallos[:8])
        otro = claude.json(system, usuario + "\n\nTu versión anterior:\n" + json.dumps(planos, ensure_ascii=False)
                           + "\nCorrige esto y devuelve el JSON completo:\n- " + "\n- ".join(fallos[:12]), modelo=modelo, max_tokens=24000)
        try:
            plan2, fallos2 = revisar_planos(otro, tiempos, guion)
            if len(fallos2) <= len(fallos):
                plan = plan2
        except ValueError as e:
            print("La corrección no sirvió:", e)
    return plan


def _donde_se_dice(concepto: str, ps: list) -> int | None:
    """Palabra donde entra el rótulo: donde se dice tal cual o, si la voz cambió, donde sale la palabra más parecida."""
    c, ws = [_norm(w) for w in concepto.split()], [_norm(p["w"]) for p in ps]
    k = next((i for i in range(len(ws)) if ws[i:i + len(c)] == c), None)
    raices = [w[:5] for w in c if len(w) >= 5]
    return k if k is not None else next((i for i, w in enumerate(ws) if len(w) >= 5 and w[:5] in raices), None)


def textos(guion: dict, tiempos: dict, cfg: dict, plan: dict | None = None) -> list:
    """Textos en pantalla: [{t0, t1, texto}] en segundos. Con el plan, un rótulo no se queda encima de la escena siguiente."""
    r, total = [], float(tiempos["total"])
    tomas = (plan or {}).get("tomas") or []
    cambios = [b["inicio"] / FPS for a, b in zip(tomas, tomas[1:]) if a["escena"] != b["escena"]]
    for esc, t in zip(guion["escenas"], tiempos["escenas"]):
        ps, fin = t.get("palabras") or [], t["inicio"] + t["duracion"]
        if cfg["produccion"].get("texto") == "palabras":
            for k in range(0, len(ps), 3):
                a = t["inicio"] + float(ps[k]["t"])
                b = t["inicio"] + float(ps[k + 3]["t"]) if k + 3 < len(ps) else fin
                r.append({"t0": a, "t1": min(b, total), "texto": " ".join(p["w"] for p in ps[k:k + 3])})
        elif esc.get("concepto"):
            k = _donde_se_dice(str(esc["concepto"]), ps)
            a = t["inicio"] + (float(ps[k]["t"]) if k is not None else .15)
            b = min(max(a + 1.2, min(fin, a + 2.6)), total)
            b = next((c for c in cambios if a + .9 <= c < b), b)  # .9 s: lo mínimo para leerlo
            r.append({"t0": a, "t1": b, "texto": str(esc["concepto"])})
    for x, y in zip(r, r[1:]):
        x["t1"] = min(x["t1"], y["t0"])
    return r


# ---------------------------------------------------------------- artistas
def _taller(plan: dict, trabajo: Path) -> Path:
    """Carpeta donde trabajan los artistas: las herramientas, los ejemplos y sus escenas. Sin claves ni código del bot."""
    t = trabajo / "taller"
    t.mkdir(parents=True, exist_ok=True)
    for f in ("lib.py", "humano.py", "humano.npz", "render.py", "ver.py"):
        shutil.copy(BLENDER / f, t / f)
    shutil.copytree(BLENDER / "ejemplos", t / "ejemplos", dirs_exist_ok=True)
    (t / "tomas.json").write_text(json.dumps({k: {n: {"t0": x["t0"], "dura": x["dura"]} for n, x in e["tomas"].items()}
                                              for k, e in plan["escenas"].items()}), encoding="utf-8")
    ver = t / "ver"
    ver.write_text(f'#!/bin/sh\ncd "$(dirname "$0")"\ntimeout 420 "{PYTHON}" ver.py "$@" 2>&1 | grep -vE "^[0-9:.]+ +(cycles|render) |^$" | tail -40\n')
    ver.chmod(0o755)
    return t


PESOS: dict = {}  # escena -> segundos por cuadro en la vista previa


def _comprobar(taller: Path, ident: str) -> str:
    """'' si la escena se construye y se dibuja; si no, el error. No usa Claude."""
    if not (taller / f"{ident}.py").exists():
        return f"no existe el archivo {ident}.py"
    limpio = {k: v for k, v in os.environ.items() if k in ("PATH", "HOME", "LANG", "TMPDIR", "LD_LIBRARY_PATH")}
    r = subprocess.run([str(taller / "ver"), f"{ident}.py"], capture_output=True, text=True, cwd=taller, env=limpio, timeout=600)
    salida = r.stdout[-1800:]
    seg = [float(x) for x in re.findall(r"cambio [\d.]+, ([\d.]+) s", salida)]
    if seg:
        PESOS[ident] = round(sum(seg) / len(seg) + .5, 2)
    return "" if "Mira la imagen" in salida and "ERROR" not in salida else (salida or "no dio ninguna salida")


def _pedido_lote(ids: list, plan: dict, arreglos: dict | None = None) -> str:
    """El encargo de una sesión: unas pocas escenas seguidas del video."""
    d, partes = _tecnicas(), []
    for k in ids:
        e = plan["escenas"][k]
        tomas = "\n".join(f"- {n}: {t['dura']} s (t de {t['t0']:.1f} a {t['t0'] + t['dura']:.1f}). Se oye: «{t['voz']}». PASA: {t['pasa']}. "
                          f"CÁMARA: {t['plano']}" for n, t in e["tomas"].items())
        ejemplo = e.get("ejemplo") if (BLENDER / "ejemplos" / (str(e.get("ejemplo")) + ".py")).exists() else "estomago"
        texto = (f"## Haz la escena `{k}.py`\nLUGAR: {e.get('lugar', '')}\nQUÉ OCURRE: {e.get('accion', '')}\nCOLOR Y LUZ: {e.get('color', '')}\n"
                 + ("ASÍ ES DE VERDAD (tiene que cumplirse todo; se va a comprobar):\n" + "\n".join("- " + x for x in e["anatomia"]) + "\n" if e.get("anatomia") else "") +
                 f"TOMAS (una vista por cada una, con estos nombres exactos):\n{tomas}\nTécnica parecida: ejemplos/{ejemplo}.py")
        if arreglos:
            texto += f"\nLA ESCENA YA EXISTE: abre el archivo y su imagen vista_{k}.png, y corrige SOLO esto: {arreglos[k]}"
        partes.append(texto)
    otras = "; ".join(x["lugar"][:60] for k, x in plan["escenas"].items() if k not in ids)
    extra = ""
    if d["aprendido"]:
        extra += "\n\nApuntes del estudio (de videos anteriores):\n" + "\n".join("- " + x for x in d["aprendido"][-14:])
    if d["novedades"]:
        extra += "\n\nNovedades técnicas:\n" + "\n".join("- " + x for x in d["novedades"])
    return (f"Hoy haces {len(ids)} escena(s) del mismo video, cada una en su archivo. Van seguidas, así que tienen que parecer lugares "
            "totalmente distintos (otra forma, otra escala, otro momento) del mismo mundo visual. Termina una (escrita, mirada y corregida) antes de empezar la "
            "siguiente. Lee UN ejemplo como mucho por escena, solo si te hace falta la técnica; no lo copies.\n"
            f"\nLA VISIÓN DEL VIDEO (tu escena tiene que pertenecerle; dentro de ella, mejora lo que puedas):\n{plan.get('vision', '')}\n\n"
            + "\n\n".join(partes) + f"\n\nOtros lugares del video, para no parecerte: {otras}{extra}")


def hacer_lote(claude, cfg: dict, plan: dict, ids: list, taller: Path, arreglos: dict | None = None) -> tuple[dict, Exception | None]:
    """Una sesión de artista para varias escenas. Devuelve (id -> código de las que quedaron bien, límite agotado o None)."""
    p, manual = cfg["produccion"], (BLENDER / "MANUAL.md").read_text(encoding="utf-8")
    antes = {k: (taller / f"{k}.py").read_text(encoding="utf-8") for k in ids if (taller / f"{k}.py").exists()}
    listas, faltan, aviso = {}, list(ids), ""
    for intento in range(2):
        limite = None
        try:
            r = claude.agente(manual, _pedido_lote(faltan, plan, arreglos) + aviso, taller, modelo=claude.modelo_escenas,
                              turnos=int(p.get("turnos_por_escena", 16)) * len(faltan), minutos=float(p.get("minutos_por_escena", 14)) * len(faltan))
        except Exception as e:  # noqa: BLE001
            if type(e).__name__ != "LimiteDeSuscripcion":
                raise
            r, limite = "", e  # lo que dejó terminado antes del corte también vale
        for m in re.finditer(r"APRENDIDO:\s*(.+)", r or ""):
            APRENDIDO.append(m.group(1).strip()[:260])
        errores = {}
        for k in faltan:
            error = _comprobar(taller, k)
            if error:
                errores[k] = error
            else:
                listas[k] = (taller / f"{k}.py").read_text(encoding="utf-8")
        if limite or not errores:
            return listas, limite
        print(f"No se dibujan (intento {intento + 1}):", {k: e[-200:] for k, e in errores.items()})
        faltan = list(errores)
        aviso = "\n\nAhora mismo `./ver` falla en estas escenas; arréglalas:\n" + "\n".join(f"### {k}\n{e[-900:]}" for k, e in errores.items())
    if arreglos:  # la corrección salió peor: se queda la que servía
        for k in faltan:
            if k in antes:
                (taller / f"{k}.py").write_text(antes[k], encoding="utf-8"); _comprobar(taller, k); listas[k] = antes[k]
    return listas, None


APRENDIDO: list = []
CRITICA: list = []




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
                x = im.crop((300 * c, 40 + 1066, 300 * (c + 1), 40 + 1599)).resize((180, 320)); cuadros.append((f"{ident}.{n}", x))
    if not cuadros:
        return None
    col = 9
    hoja = Image.new("RGB", (180 * col, 338 * -(-len(cuadros) // col))); d = ImageDraw.Draw(hoja)
    for i, (n, x) in enumerate(cuadros):
        hoja.paste(x, (180 * (i % col), 338 * (i // col) + 18)); d.text((180 * (i % col) + 4, 338 * (i // col) + 3), n, fill=(255, 255, 255))
    hoja.save(destino)
    return destino


def anatomia(claude, plan: dict) -> None:
    """Antes de modelar: cómo es DE VERDAD cada lugar (forma, número, posición, proporción), con fuentes. Lo usan el artista y el revisor."""
    lista = "\n".join(f"- {k}: {e.get('lugar', '')}. Ocurre: {e.get('accion', '')}" for k, e in plan["escenas"].items())
    r = claude.json("Eres anatomista e ilustrador médico. Cuidas que cada imagen de un documental 3D sea correcta.",
                    f"Estas son las escenas de un video:\n{lista}\n\nPara cada una busca y escribe la ficha con la que se modela y luego se corrige: "
                    "forma real, cuántas partes y cuáles, qué está arriba, abajo, a la izquierda y a la derecha DE LA PERSONA, qué conecta con qué, "
                    "proporciones, texturas, colores (di cuáles son reales y cuáles solo de ilustración), en qué sentido se mueve, y el error típico que no "
                    'debe salir. Devuelve {"fichas": {"id": ["4 a 7 frases cortas y comprobables mirando la imagen"]}, '
                    '"corregir": {"id": "solo si lo que ocurre en esa escena es falso: cómo es de verdad"}}',
                    modelo=claude.modelo_escenas, max_tokens=12000, web=True)
    for k, e in plan["escenas"].items():
        f = (r.get("fichas") or {}).get(k) or []
        e["anatomia"] = [str(x)[:260] for x in (f if isinstance(f, list) else [f])][:7]
        if (r.get("corregir") or {}).get(k):
            e["anatomia"].insert(0, "CORRECCIÓN del guion visual: " + str(r["corregir"][k])[:400])


def _hoja(plan: dict, taller: Path, ids: list, destino: Path) -> Path | None:
    """Unas pocas escenas en grande: cada toma al empezar (arriba), a la mitad (centro) y al terminar (abajo)."""
    from PIL import Image, ImageDraw
    c = []
    for k in ids:
        f = taller / f"vista_{k}.png"
        if f.exists():
            im = Image.open(f).convert("RGB")
            c += [(f"{k}.{n}", im.crop((300 * i, 40, 300 * (i + 1), 40 + 1599))) for i, n in enumerate(plan["escenas"][k]["tomas"]) if 300 * (i + 1) <= im.width]
    if not c:
        return None
    hoja = Image.new("RGB", (306 * len(c), 1623)); d = ImageDraw.Draw(hoja)
    for i, (n, x) in enumerate(c):
        hoja.paste(x, (306 * i, 24)); d.text((306 * i + 4, 6), n, fill=(255, 255, 255))
    hoja.save(destino)
    return destino


def _a_ciegas(claude, lamina: Path) -> dict:
    """Alguien que no sabe nada del video dice qué ve en cada toma. Quien conoce el guion «reconoce» cosas que el público no."""
    from .claude import imagen
    r = claude.json("Eres una persona cualquiera que pasa videos en el móvil, sin sonido. No sabes de qué va este. Dices lo que ves, sin adivinar por quedar bien.",
                    [{"type": "text", "text": "PRUEBA A CIEGAS. Cada cuadro es una toma y lleva su nombre encima (ignora lo que sugiera el nombre). Di en pocas palabras qué "
                      'es lo que ves y qué pasa. Si no lo reconoces de un vistazo, escribe «no sé» y a qué se parece. Devuelve {"veo": {"nombre de la toma": "..."}}'},
                     imagen(lamina)], modelo=claude.modelo_escenas, max_tokens=3000)
    v = r.get("veo")
    return {str(k): str(x)[:160] for k, x in v.items()} if isinstance(v, dict) else {}


def _revisar(claude, plan: dict, taller: Path, trabajo: Path, maximo: int, solo: list | None = None) -> dict:
    """Qué escenas hay que rehacer (id -> qué corregir). Primero cada escena en grande contra su ficha de anatomía; luego el video entero."""
    from .claude import imagen
    if maximo <= 0:
        return {}
    malas, ids = {}, [k for k in (solo or plan["escenas"]) if k in plan["escenas"]]

    def grupo(i):
        g = ids[i:i + 5]; hoja = _hoja(plan, taller, g, trabajo / f"hoja_{i}.png")
        if not hoja:
            return {}
        guia = "\n".join(f"## {k}: {plan['escenas'][k].get('lugar', '')}\nFicha: " + " | ".join(plan["escenas"][k].get("anatomia") or ["sin ficha: usa lo que sabes"])
                         + "".join(f"\n{k}.{n}: se oye «{t['voz']}»; debe verse: {t['pasa']}" for n, t in plan["escenas"][k]["tomas"].items()) for k in g)
        r = claude.json("Eres anatomista y director de arte de un estudio 3D. Nada sale al aire si está mal hecho o es anatómicamente falso.",
                        [{"type": "text", "text": "Mira cada escena EN GRANDE (arriba empieza la toma, en el centro va por la mitad, abajo termina) y compárala con su ficha:\n" + guia +
                          "\n\nRechaza si: la estructura no se reconoce, le falta o le sobra una parte, está en el sitio o lado equivocado, la proporción es absurda, "
                          "algo flota, se corta o atraviesa otra cosa, una persona sale deforme, parece de plástico o juguete, está oscura o quemada, o no muestra lo "
                          'que se dice. Sé exigente pero concreto. Devuelve {"rehacer": [{"escena": "id", "gravedad": 1 a 3, "que": "qué está mal y cómo debe quedar, '
                          'con formas y posiciones"}]}; vacío si están bien.'}, imagen(hoja)], modelo=claude.modelo_escenas, max_tokens=3000)
        return {x["escena"]: (_entre(x.get("gravedad"), 1, 3, 2), str(x.get("que", ""))) for x in r.get("rehacer") or [] if isinstance(x, dict) and x.get("escena") in g}

    for i in range(0, len(ids), 5):
        malas.update(grupo(i))
    if solo is None:
        lamina = _lamina(plan, taller, trabajo / "lamina.png")
        veo = _a_ciegas(claude, lamina) if lamina else {}
        guia = "\n".join(f"- {k}.{n}: se oye «{t['voz']}»; debe verse: {t['pasa']}" + (f"; alguien que no sabe el tema vio: {veo[f'{k}.{n}']}" if f"{k}.{n}" in veo else "")
                         for k, e in plan["escenas"].items() for n, t in e["tomas"].items())
        r = claude.json("Eres el director de un estudio de videos 3D con millones de vistas. Juzgas con dureza.",
                        [{"type": "text", "text": f"Este es el video entero, toma por toma (cada cuadro lleva escena.toma):\n{guia}\n\nMíralo como espectador: ¿se entiende el "
                          "proceso sin sonido?, ¿la primera toma detiene?, ¿hay dos tomas casi iguales o un tramo aburrido? Si lo que vio quien no sabe el tema es otra cosa (no un nombre técnico que "
                          "le falte: OTRA cosa), esa toma no explica: di cómo hacer que se reconozca. Devuelve "
                          '{"rehacer": [{"escena": "id", "que": "qué cambiar y cómo debe quedar"}], '
                          '"critica": ["2 o 3 frases para tu próximo video: qué funcionó, qué aburre o no se entiende en ESTE y qué probarías nuevo"]}; '
                          'rehacer vacío si todo está bien.'}, imagen(lamina)], modelo=claude.modelo_escenas, max_tokens=3000) if lamina else {}
        CRITICA.extend(str(x)[:300] for x in (r.get("critica") or [])[:3])
        for x in r.get("rehacer") or []:
            if isinstance(x, dict) and x.get("escena") in plan["escenas"]:
                g, q = malas.get(x["escena"], (1.5, "")); malas[x["escena"]] = (g, (q + " " + str(x.get("que", ""))).strip())
    orden = sorted(malas, key=lambda k: -malas[k][0])[:maximo]
    return {k: malas[k][1] for k in plan["escenas"] if k in orden}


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
        plan, _ = revisar_planos(avance["planos_3d"], tiempos, guion)
    else:
        print("Diseñando el video plano por plano")
        plan = planear(claude, guion, tiempos, cfg)
        ps = palabras_de(tiempos); orden = {(t["escena"], t["toma"]): t["inicio"] / FPS for t in plan["tomas"]}
        cerca = lambda s: min(range(len(ps)), key=lambda i: abs(ps[i]["t"] - s)) if s else 0
        avance["planos_3d"] = {"escenas": [{**e, "tomas": [{**t, "desde": cerca(orden[(k, n)])} for n, t in e["tomas"].items()]}
                                           for k, e in plan["escenas"].items()]}
    if not all("anatomia" in e for e in plan["escenas"].values()):
        avance["plan_3d"] = plan; anatomia(claude, plan)
        for e in avance["planos_3d"]["escenas"]:
            e["anatomia"] = plan["escenas"].get(e.get("id"), {}).get("anatomia", [])
    plan["vision"], plan["color_texto"] = _vision(guion), str((guion.get("vision") or {}).get("color_texto", ""))
    avance["plan_3d"] = plan
    codigos = avance.setdefault("codigo_3d", {})
    guardar()
    taller = _taller(plan, trabajo)
    for k, c in codigos.items():
        (taller / f"{k}.py").write_text(c, encoding="utf-8")
    faltan = [k for k in plan["escenas"] if k not in codigos]
    print(f"{len(plan['escenas'])} escenas nuevas, {len(plan['tomas'])} tomas; faltan {len(faltan)} por modelar")
    malas, limite, n = set(), None, max(1, int(p.get("escenas_por_artista", 3)))

    def uno(ids):
        nonlocal limite
        if limite:
            return
        if _quedan() < 1.2 * n * float(p.get("minutos_por_escena", 14)):
            limite = SinTiempo("no da tiempo a modelar más en esta tarea"); return
        try:
            hechas, corte = hacer_lote(claude, cfg, plan, ids, taller)
            limite = limite or corte
        except Exception as e:  # noqa: BLE001
            print(f"Escenas {ids}: {type(e).__name__}: {str(e)[:300]}")
            hechas, corte = {}, None
        codigos.update(hechas); guardar(); print(f"Escenas listas: {len(codigos)} de {len(plan['escenas'])}")
        if not corte:
            malas.update(k for k in ids if k not in hechas)

    with ThreadPoolExecutor(max_workers=int(p.get("artistas", 2))) as hilos:
        list(hilos.map(uno, [faltan[i:i + n] for i in range(0, len(faltan), n)]))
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
        pendientes, maximo, corte = None, int(p.get("escenas_a_corregir", 12)), None
        for ronda in range(int(p.get("rondas_de_revision", 2))):  # la segunda solo mira lo que se corrigió
            rehacer = _revisar(claude, plan, taller, trabajo, maximo, pendientes)
            print(f"Revisión {ronda + 1}:", rehacer or "todo bien")
            ids = list(rehacer)
            for i in range(0, len(ids), n):
                if _quedan() < 1.2 * n * float(p.get("minutos_por_escena", 14)):
                    corte = "sin tiempo"; break
                lote = ids[i:i + n]
                hechas, corte = hacer_lote(claude, cfg, plan, lote, taller, {k: rehacer[k] for k in lote})
                codigos.update(hechas); guardar()
                if corte:
                    break
            if corte or not ids:
                break
            pendientes = ids
        if corte:  # nada sale sin terminar de corregirse: se guarda y se sigue después
            raise corte if isinstance(corte, Exception) else SinTiempo("faltan correcciones")
        avance["revisado_3d"] = True; guardar()
        d = _tecnicas()
        d["aprendido"] += [x for x in APRENDIDO if x not in d["aprendido"]]; APRENDIDO.clear()
        d["critica"] += CRITICA; CRITICA.clear()
        if (guion.get("vision") or {}).get("idea"):
            d["visiones"].append(f"{guion['vision']['idea']} Look: {guion['vision'].get('look', '')}"[:330])
        d["escenas"] += [str(e.get("lugar", ""))[:140] for e in plan["escenas"].values()]
        _guardar_tecnicas(d)
        _lamina(plan, taller, trabajo / "lamina.png")
    avance.setdefault("pesos_3d", {}).update(PESOS)
    # las herramientas con las que se dibujó y revisó: si el repositorio mejora mientras tanto, el render sale igual a lo aprobado
    base = {f: (taller / f).read_text(encoding="utf-8") for f in ("lib.py", "humano.py")}
    return {**plan, "base": base, "codigo": {k: codigos[k] for k in plan["escenas"]}, "pesos": {k: v for k, v in avance["pesos_3d"].items() if k in plan["escenas"]}}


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
    """El plan con el código, comprimido."""
    corto = {"codigo": plan["codigo"], "base": plan.get("base") or {}, "pesos": plan.get("pesos") or {}, "tomas": [{k: t[k] for k in ("escena", "toma", "cuadros", "t0")} for t in plan["tomas"]]}
    return base64.b64encode(gzip.compress(json.dumps(corto, ensure_ascii=False, separators=(",", ":")).encode(), 9)).decode()


def _enviar(plan: dict, trabajo: Path) -> str:
    """GitHub acepta 65.000 caracteres por lanzamiento. Si las escenas no caben, se guardan como objeto suelto del repositorio."""
    b = empacar(plan)
    if len(b) <= 60000:
        return b
    f = trabajo / "envio.json"
    f.write_text(json.dumps({"content": b, "encoding": "utf-8"}), encoding="utf-8")
    repo = os.environ.get("GITHUB_REPOSITORY") or "{owner}/{repo}"
    return "blob:" + json.loads(_gh("api", f"repos/{repo}/git/blobs", "--input", str(f)))["sha"]


def _lanzar(plan: dict, nombre: str, p: dict, trabajo: Path) -> None:
    n = max(1, min(15, int(p.get("maquinas", 12))))  # 15 como mucho: deja sitio a los otros bots
    rama = os.environ.get("GITHUB_REF_NAME", "")
    _gh("workflow", "run", WORKFLOW, *(["--ref", rama] if rama else []), "-f", f"nombre={nombre}", "-f", "plan=" + _enviar(plan, trabajo),
        "-f", f"partes={json.dumps(list(range(n)))}", "-f", f"n={n}", "-f", f"calidad={p.get('calidad_render', 'normal')}",
        "-f", f"blender={os.environ.get('VERSION_BLENDER', '')}")


def dibujar(plan: dict, trabajo: Path, avance: dict, p: dict, latido=None, dormir=time.sleep) -> Path:
    """Reparte el render, espera a que termine y baja los cuadros. Si falla una máquina, la repite una vez."""
    huella = hashlib.sha1(json.dumps([plan["tomas"], plan["codigo"]], sort_keys=True).encode()).hexdigest()[:10]
    nombre = f"Render cuerpo {huella}"
    if avance.get("render_cuerpo") != nombre or not _buscar(nombre):  # si se reanuda, no se repite lo ya dibujado
        _lanzar(plan, nombre, p, trabajo)
        avance["render_cuerpo"] = nombre
        print(f"Render en marcha: {plan['cuadros']} cuadros, {len(plan['tomas'])} tomas")
    inicio, repetido, ultimo_latido = time.monotonic(), False, time.monotonic()
    limite = float(p.get("minutos_render", 170)) * 60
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
        if _quedan() < 25:
            raise SinTiempo("el render sigue en marcha")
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
    tiempos = {**tiempos, "total": round(float(tiempos["total"]) + COLA, 3)}
    plan = modelar(claude, cfg, guion, tiempos, trabajo, avance)
    plan["textos"] = textos(guion, tiempos, cfg, plan)
    (trabajo / "plan_cuerpo.json").write_text(json.dumps(plan, ensure_ascii=False, indent=1), encoding="utf-8")
    # Si el render falla (GitHub caído…), el próximo turno sigue desde aquí sin volver a gastar Claude; a la
    # tercera se suelta el video para no quedarse atascado.
    avance["intentos_render"] = int(avance.get("intentos_render", 0)) + 1
    reanudar._guardar(reanudar.EN_CURSO, {k: v for k, v in avance.items() if k != "reanudado"})
    try:
        cuadros = dibujar(plan, trabajo, avance, p, latido)
        final = montar(plan, cuadros, config.PUBLICO / tiempos["audio"], trabajo, musica, float(p.get("volumen_musica", .16)))
    except SinTiempo:
        avance["intentos_render"] -= 1
        reanudar._guardar(reanudar.EN_CURSO, {k: v for k, v in avance.items() if k != "reanudado"})
        raise
    except Exception:
        avance.pop("render_cuerpo", None)
        if avance["intentos_render"] >= 3:
            reanudar.terminar()
        else:
            reanudar._guardar(reanudar.EN_CURSO, {k: v for k, v in avance.items() if k != "reanudado"})
        raise
    shutil.rmtree(cuadros, ignore_errors=True)
    return final
