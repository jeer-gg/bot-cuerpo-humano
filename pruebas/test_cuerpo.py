"""Prueba del motor «cuerpo» dentro del bot explicativo, sin gastar Claude, Gemini, GitHub ni Telegram:
python pruebas/test_cuerpo.py"""
import json, os, random, shutil, subprocess, sys, tempfile, wave
from datetime import datetime, timedelta, timezone
from pathlib import Path
ORIGEN = Path(__file__).resolve().parent.parent
tmp = Path(tempfile.mkdtemp()); REPO = tmp / "repo"
shutil.copytree(ORIGEN, REPO, ignore=shutil.ignore_patterns(".git", "salida", "node_modules", "__pycache__", "data")); (REPO / "data").mkdir()
sys.path.insert(0, str(REPO)); os.chdir(REPO)
os.environ.update(ANTHROPIC_API_KEY="x", GEMINI_API_KEY="x", TELEGRAM_BOT_TOKEN="x", TELEGRAM_CHAT_ID="1", MODO_PRUEBA="1", GITHUB_REF_NAME="main", PYTHON_BLENDER=sys.executable, VERSION_BLENDER="5.3.1")
import base64, gzip, re
import numpy as np, cv2
from bot import config, cuerpo, producir, reanudar, telegram, meta

FRASES = ["Esto pasa dentro de ti cuando te asustas de golpe y ni te enteras.", "Tu ojo ve algo raro y manda una señal al cerebro en un instante."]
CONCEPTOS = ["TE ASUSTAS", "MANDA UNA SEÑAL"]
GUION = {"titulo": "Cuando te asustas", "descripcion": "d", "pregunta_comentarios": "¿?", "hashtags": ["a", "b", "c"], "portada": "P",
         "escenas": [{"voz": v, "concepto": c, "visual": "algo"} for v, c in zip(FRASES, CONCEPTOS)]}


def tiempos_de(guion, ritmo=.37):
    t, esc = 0., []
    for e in guion["escenas"]:
        ws = e["voz"].split(); esc.append({"inicio": round(t, 3), "duracion": len(ws) * ritmo + .3, "palabras": [{"w": w, "t": i * ritmo, "d": .3} for i, w in enumerate(ws)]})
        t += esc[-1]["duracion"]
    return {"audio": "voz_A.wav", "escenas": esc, "total": round(t, 2)}



cfg = config.cargar_config()
# ---- guion de planos: al azar, siempre llena el video exacto y avisa de lo malo
sys.path.insert(0, str(REPO / "blender" / "cuerpo"))
from render import tramos
for sem in range(400):
    r = random.Random(sem); g = {"escenas": [{"voz": " ".join(["a"] * r.randint(3, 20)), "concepto": "a a"} for _ in range(r.randint(1, 12))]}
    ti = tiempos_de(g, r.uniform(.25, .5)); np_ = len(cuerpo.palabras_de(ti)); des = [r.choice([r.randint(-3, np_ + 5), "x", None]) if r.random() < .2 else None for _ in range(40)]
    pos = sorted(r.randint(0, np_) for _ in range(40)); it = iter(range(40)); pl = {"escenas": [{"id": r.choice(["boca", "ojo", "3x", ""]), "lugar": "l", "tomas": [{"desde": des[c] if des[c] is not None else pos[c]} for c in (next(it) for _ in range(r.randint(1, 4)))]} for _ in range(8)]}
    p, f = cuerpo.revisar_planos(pl, ti, g)
    assert sum(t["cuadros"] for t in p["tomas"]) == p["cuadros"] and min(t["cuadros"] for t in p["tomas"]) >= 14, sem
    assert all(t["toma"] in p["escenas"][t["escena"]]["tomas"] for t in p["tomas"])
    ids = list(p["escenas"]); malas = set(r.sample(ids, len(ids) // 3)); q = cuerpo._repartir_tiempo(p, malas); assert not malas & {t["escena"] for t in q["tomas"]}
    n = r.randint(1, 15); p["pesos"] = {k: r.uniform(.5, 9) for k in ids if r.random() < .7}; juntos = [c for a in range(n) for c in tramos(p, a, n)]; assert len(juntos) == len(set(juntos)) == p["cuadros"]
    tx = cuerpo.textos(g, ti, cfg, p); assert all(a["t1"] <= b["t0"] + 1e-6 for a, b in zip(tx, tx[1:]))
# El rótulo entra con la palabra parecida y no se queda sobre la escena siguiente
g_ = {"escenas": [{"voz": "", "concepto": "Un abrigo perdido"}]}; t_ = {"total": 9., "escenas": [{"inicio": 0., "duracion": 8., "palabras": [{"w": w, "t": i} for i, w in enumerate("ella cierra y el abrigo que perdiste".split())]}]}
p_ = {"tomas": [{"escena": "a", "inicio": 0}, {"escena": "b", "inicio": 110}, {"escena": "c", "inicio": 132}]}; x_ = cuerpo.textos(g_, t_, cfg, p_)[0]; assert (x_["t0"], x_["t1"]) == (4., 5.5), x_
# Filtro de virales: solo temas del cuerpo, nada de salud; las demás páginas no cambian
from bot import referencias
SI = ["Tus Órganos Cuando Caminas 10,000 Pasos al Día", "What would happen if you didn’t sleep?", "¿Por qué te da hipo?", "Why do we get goosebumps?", "¿Por qué se arrugan los dedos en el agua?", "Why your teeth can't heal", "Por qué tienes uñas"]
NO = ["This shark can't stop swimming", "Los 5 síntomas del cáncer", "What happens when you die?", "Heart disease explained", "World's biggest earthquake", "How ships float"]
assert all(referencias.del_nicho(x, cfg) for x in SI), [x for x in SI if not referencias.del_nicho(x, cfg)]
assert not any(referencias.del_nicho(x, cfg) for x in NO), [x for x in NO if referencias.del_nicho(x, cfg)]

# Recorrido con virales: YouTube simulado -> filtro -> ranking -> Claude elige -> no se repite
from bot import ganadores, director, hermanos
config.usar_canal(config.PRINCIPAL); referencias._INTENTADO.clear()
def yt(url, n):
    if url.startswith("http"): return [{"titulo": f"video {i}", "vistas": 1000, "canal": "C", "canal_id": "", "canal_url": "", "url": f"{url}/{i}"} for i in range(20)] + [
        {"titulo": SI[0], "vistas": 90000, "canal": "C", "canal_id": "", "canal_url": "", "url": "u1"}, {"titulo": NO[0], "vistas": 900000, "canal": "C", "canal_id": "", "canal_url": "", "url": "u2"}]
    return [{"titulo": SI[1], "vistas": 15000000, "canal": "T", "canal_id": "", "canal_url": "", "url": "u3"}, {"titulo": NO[1], "vistas": 20000000, "canal": "T", "canal_id": "", "canal_url": "", "url": "u4"}]
referencias._extraer = yt; sys.modules.setdefault("yt_dlp", type(sys)("yt_dlp"))
lista = ganadores.opciones(cfg); print("Ranking:", [(v["titulo"], v["vistas"]) for v in lista])
assert {v["titulo"] for v in lista} == {SI[0], SI[1]}
class Elige:
    def json(self, system, usuario, **k):
        assert SI[1] in usuario and NO[1] not in usuario
        return {"candidatos": [{"tema": "qué pasa si no duermes", "gancho": "g", "inspirado_en": SI[1], "nicho_origen": "momento-exacto",
                                "puntos": {x: 4 for x in "curiosidad emocion compartir utilidad universal visual verificable probado".split()}}]}
e = director.sortear_estilo(cfg); e["tendencia"] = False
t = director.elegir_tema(Elige(), cfg, e); assert t["inspirado_en"] == SI[1], t
assert SI[1] not in [v["titulo"] for v in ganadores.opciones(cfg)]
from bot import virales
assert list(dict(virales._paginas())) == [config.PRINCIPAL]
# Sonidos y transiciones: todos funcionan con cualquier duración
from bot import cuerpo_montaje as cm
for s_ in cuerpo.SONIDOS:
    for l_ in (.7, 5.): x_ = cm._efecto(s_, l_, np.random.default_rng(0)); assert s_ == "silencio" and x_ is None or np.isfinite(x_).all() and np.abs(x_).max() > .05, s_
for e_ in cuerpo.ENTRADAS:
    for i_ in range(6): assert cm._transicion(np.full((1920, 1080, 3), .5, np.float32), e_, i_, e_, 5 - i_).shape == (1920, 1080, 3)
# Un plan que no cabe se envía como objeto del repositorio
ruido = {"codigo": {"a": base64.b64encode(os.urandom(90000)).decode()}, "tomas": []}; real_gh = cuerpo._gh
cuerpo._gh = lambda *a, **k: json.dumps({"sha": "abc"}); assert cuerpo._enviar(ruido, tmp) == "blob:abc"; cuerpo._gh = real_gh
print("Plan, filtro y ranking: OK")

# ---- producir.py de verdad, con todo lo de afuera simulado (Blender sí es real)
LLAMADAS, MENSAJES, VIDEOS, GH, REELS = [], [], [], [], []
from bot.claude import LimiteDeSuscripcion
CORTE = {"en": None}
class Claude:
    llamadas = 0; modelo_escenas = "opus"
    def json(self, system, usuario, **k):
        u = usuario if isinstance(usuario, str) else usuario[0]["text"]
        if "novedades" in u and "Blender" in u: LLAMADAS.append("novedades"); return {"novedades": ["usa el nodo X"]}
        if "DIRECCIÓN CREATIVA" in u: LLAMADAS.append("vision"); return {"idea": "seguir una chispa", "look": "ámbar", "pasos": ["a", "b"], "duracion": 500, "escenas_3d": "x", "color_texto": "#ffe066"}
        if "Diseña el video" in u:
            assert "seguir una chispa" in u; LLAMADAS.append("planos"); n = len(re.findall(r"\[(\d+)\|", u)); pasos = [[n * e // 5] for e in range(5)]
            return {"escenas": [{"id": f"lugar{e}", "lugar": f"lugar {e}", "accion": "x", "color": "rojo", "ejemplo": "estomago", "tomas": [{"desde": d, "plano": "cerca", "pasa": "algo", "entrada": cuerpo.ENTRADAS[e], "sonido": cuerpo.SONIDOS[e]} for d in pasos[e]]} for e in range(5)]}
        if "Estas son las escenas" in u: LLAMADAS.append("anatomia"); return {"fichas": {"lugar0": ["cuatro cavidades"]}, "corregir": {"lugar1": "va al revés"}}
        if "EN GRANDE" in u:
            LLAMADAS.append("hoja"); assert usuario[1]["type"] == "image" and ("cuatro cavidades" in u or "## lugar0" not in u); return {"rehacer": [] if LLAMADAS.count("hoja") % 2 == 0 else [{"escena": "lugar1", "gravedad": 3, "que": "más grande"}]}
        if "PRUEBA A CIEGAS" in u: LLAMADAS.append("ciegas"); assert "seguir una chispa" not in u and usuario[1]["type"] == "image"; return {"veo": {"lugar3.t1": "una pelota roja"}}
        if "toma por toma" in u: LLAMADAS.append("director"); assert usuario[1]["type"] == "image" and "vio: una pelota roja" in u; return {"rehacer": [{"escena": "lugar1", "que": "más grande"}, {"escena": "inventada", "que": "x"}], "critica": ["más tensión"]}
        if "inspirado_en" in u and '"puntos"' in u: LLAMADAS.append("tema"); return Elige().json(system, u) if SI[1] in u else {"candidatos": [{"tema": "otro tema", "gancho": "g", "puntos": {}}]}
        if '"elegido"' in u: LLAMADAS.append("gancho"); return {"candidatos": [{"voz": FRASES[0]}], "elegido": 0}
        if "se modelan en 3D solo para este video" in u: LLAMADAS.append("guion"); return json.loads(json.dumps(GUION))
        if "verificacion" in u: LLAMADAS.append("verificar"); return json.loads(json.dumps(GUION))
        LLAMADAS.append("otra"); return {}
    def texto(self, *a, **k): LLAMADAS.append("texto"); return ""
    def agente(self, manual, pedido, carpeta, **k):
        for parte in pedido.split("## Haz la escena ")[1:]: self.una(re.match(r"`(\w+)\.py`", parte).group(1), parte, "falla en estas" in pedido, carpeta)
        return "Listas.\nAPRENDIDO: truco del lote"
    def una(self, ident, pedido, repite, carpeta):
        arreglo = "YA EXISTE" in pedido; assert "ASÍ ES DE VERDAD" in pedido or ident not in ("lugar0", "lugar1"); LLAMADAS.append(("arregla " if arreglo else "modela ") + ident)
        if CORTE["en"] == ident: raise LimiteDeSuscripcion("resets 1:50pm (UTC)")
        tomas = re.findall(r"^- (t\d+): ", pedido, re.M); radio = 1.5 if arreglo else 1.0
        codigo = "from lib import *\n\ndef construir():\n    reset(**R); world((.05,.02,.03),.8); v,f=ico(4)\n    o=mesh('b',v*%s,f,mat('m',(.6,.05,.04),bump=((9,.6,'v'),),rim=((1,.4,.3),.6,2))); luces()\n    def mover(t,u,toma): o.location.x=t*.4-.4; o.rotation_euler.z=t\n    return mover,{%s}\n" % (radio, ",".join(f"'{t}':vista(({i}*1.5-1,-5,1),(0,0,0),({i}*1.5,-4,.5))" for i, t in enumerate(tomas)))
        if ident == "lugar2" and not repite: codigo = codigo.replace("ico(4)", "no_existe(4)")  # primero falla, luego se corrige
        (Path(carpeta) / f"{ident}.py").write_text(codigo)
def narrar(guion, cfg, carpeta, publico):
    r = tiempos_de(guion); publico.mkdir(parents=True, exist_ok=True); n = int(r["total"] * 48000); t = np.arange(n) / 48000
    x = (np.sin(2 * np.pi * 180 * t) * (.3 + .1 * np.sin(t * 20)) * 32767).astype(np.int16)
    with wave.open(str(publico / "voz_A.wav"), "wb") as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(48000); w.writeframes(x.tobytes())
    return {"A": r}
FALLA = {"primera": True, "siempre": False}
BLOBS = {}
def gh(*a, intentos=4):
    GH.append(a)
    if a[0] == 'api' and '--input' in a: k = f'b{len(BLOBS)}'; BLOBS[k] = json.loads(Path(a[-1]).read_text())['content']; return json.dumps({'sha': k})
    if a[0] == 'api': return json.dumps({'content': BLOBS[a[1].split('/')[-1]]})
    if a[:2] == ("workflow", "run"):
        f = dict(x.split("=", 1) for x in a if "=" in x); gh.f = f; gh.estado = "failure" if FALLA["primera"] else "success"
    if a[:2] == ("run", "rerun"): gh.estado = "success"
    if a[:2] == ("run", "list"): return json.dumps([{"databaseId": 7, "displayTitle": gh.f["nombre"], "status": "completed", "conclusion": gh.estado}] if getattr(gh, "f", None) else [])
    if a[:2] == ("run", "download"):
        if FALLA["siempre"]: raise RuntimeError("GitHub caído")
        plan = json.loads(gzip.decompress(base64.b64decode(gh.f["plan"]))); assert gh.f["blender"] == "5.3.1"; gh.plan = plan; d = Path(a[a.index("-D") + 1])
        for p in json.loads(gh.f["partes"]):
            (d / f"cuadros-{p}").mkdir(parents=True)
            for esc, k, i in tramos(plan, p, int(gh.f["n"])):
                im = np.zeros((960, 540, 3), np.uint8); im[:] = (40 + k * 37 % 200, 60 + k * 71 % 180, 90 + k * 53 % 160); cv2.circle(im, (100 + i * 8, 400), 80, (255, 255, 255), -1)
                cv2.imwrite(str(d / f"cuadros-{p}" / f"t{k:03d}_{i:03d}.png"), im)
    return ""
from bot import por_subir; por_subir._copia = lambda v, n: True
cuerpo._gh = gh; cuerpo.time.sleep = lambda s: None; cuerpo.dibujar.__defaults__ = (None, lambda s: None)
producir.Claude = Claude; NARRA = []; SIN_VOZ = [False]
def narrar_(*a, **k):
    if SIN_VOZ[0]: raise producir.VozPendiente('sin cupo')
    NARRA.append(1); return narrar(*a, **k)
producir.narrar_guion = narrar_
telegram.aviso_seguro = lambda t: MENSAJES.append(t); telegram.mensaje = lambda t, b=None: MENSAJES.append(t)
telegram.video = lambda r, t, *a, **k: (VIDEOS.append((shutil.copy(r, tmp / f"v{len(VIDEOS)}.mp4"), t)), True)[1]
shutil.rmtree(config.ruta_datos(config.PRINCIPAL), ignore_errors=True); referencias._INTENTADO.clear()

print("== Prueba (no publica)")
producir.ejecutar()
print("Claude:", LLAMADAS); print("\n".join(m[:160] for m in MENSAJES))
assert [x for x in LLAMADAS if x in ("tema", "guion", "gancho", "verificar")] == ["tema", "guion", "gancho", "verificar"]
assert [x for x in LLAMADAS if x in ("planos", "director", "novedades", "vision", "guion")] == ["novedades", "vision", "guion", "planos", "director"] and LLAMADAS.count("arregla lugar1") == 1 and LLAMADAS.count("modela lugar2") == 2 and LLAMADAS.count("hoja") == 2 and LLAMADAS.count("ciegas") == 1 and LLAMADAS.count("anatomia") == 1, LLAMADAS
assert set(gh.plan["codigo"]) == {f"lugar{i}" for i in range(5)} and "v*1.5" in gh.plan["codigo"]["lugar1"]
tec = json.loads((config.DATOS / "tecnicas.json").read_text()); assert "truco del lote" in tec["aprendido"] and "más tensión" in tec["critica"] and "seguir una chispa" in tec["visiones"][0] and "lugar 1" in tec["escenas"] and tec["novedades"]
(tmp / "plan.json").write_text(json.dumps(gh.plan)); subprocess.run([sys.executable, str(REPO / "blender" / "cuerpo" / "render.py"), str(tmp / "plan.json"), str(tmp / "cu"), "--partes", "70", "--ancho", "180", "--muestras", "2"], check=True, capture_output=True)
assert list((tmp / "cu").glob("t*.png")), "render.py dibuja las escenas que llegan en el plan"
assert len(VIDEOS) == 1 and "No está publicado" in VIDEOS[0][1] and not REELS
assert any(a[:2] == ("run", "rerun") for a in GH), "debe repetir las máquinas que fallan"
info = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_name,width,height,duration", "-of", "csv", str(VIDEOS[0][0])], capture_output=True, text=True).stdout
print(info); assert "1080,1920" in info and "aac" in info and not reanudar.EN_CURSO.exists()
cm.W, cm.H = 540, 960  # el montaje a tamaño real ya quedó comprobado; lo que sigue prueba la reanudación y va a la mitad para no tardar

print("== Se acaba el límite de Claude a mitad del modelado: después sigue solo con lo que falta")
NARRA.clear(); LLAMADAS.clear(); CORTE["en"] = "lugar2"; os.environ["MINUTOS_TAREA"] = "1"; producir.ejecutar(); assert reanudar.EN_CURSO.exists(); hechas = set(json.loads(reanudar.EN_CURSO.read_text())["codigo_3d"]); print("  guardadas:", hechas)
# y si cabe esperar en la misma tarea, espera y termina sin que nadie la relance
os.environ["MINUTOS_TAREA"] = "99999"; LLAMADAS.clear()
def duerme(s): CORTE["en"] = None
real_sleep, producir.time.sleep = producir.time.sleep, duerme; producir.ejecutar(); producir.time.sleep = real_sleep; print("  al volver:", LLAMADAS)
assert len(NARRA) == 1, "la voz no se vuelve a grabar al reanudar"
assert CORTE["en"] is None and not [x for x in LLAMADAS if x in ("tema", "guion", "planos")] and not [h for h in hechas if f"modela {h}" in LLAMADAS] and len(VIDEOS) == 2 and not reanudar.EN_CURSO.exists()
print("== Se acaba el tiempo de la tarea: pasa el relevo y la siguiente termina")
LLAMADAS.clear(); n_ = len(VIDEOS); os.environ["MINUTOS_TAREA"] = "1"; GH.clear(); producir.ejecutar()
assert reanudar.EN_CURSO.exists() and any("tarea=prueba" in a for a in GH) and not [x for x in LLAMADAS if x.startswith("modela")]
os.environ["MINUTOS_TAREA"] = "99999"; NARRA.clear(); [x.unlink() for x in (config.RAIZ / "salida").glob("voz_*.flac")]; producir.ejecutar(); assert not NARRA and LLAMADAS.count("planos") == LLAMADAS.count("guion") == 1 and len(VIDEOS) == n_ + 1 and not reanudar.EN_CURSO.exists()
from bot import revision; r_ = next(x for x in (config.RAIZ / "salida").glob("*") if (x / "A.mp4").exists()); assert revision.preparar(r_, tmp / "rev") and (tmp / "rev" / "video.mp4").stat().st_size and (tmp / "rev" / "escenas").exists()
print("== GitHub falla: el siguiente intento no vuelve a gastar Claude")
LLAMADAS.clear(); FALLA["siempre"] = True
try: producir.ejecutar(); raise SystemExit("debía fallar")
except RuntimeError as e: print("  falló como se esperaba:", e)
assert reanudar.EN_CURSO.exists(); antes = list(LLAMADAS); FALLA.update(siempre=False, primera=False)
producir.ejecutar(); assert not [x for x in LLAMADAS[len(antes):] if x in ("tema", "guion", "gancho", "verificar", "planos", "director") or x.startswith("modela")], LLAMADAS
assert len(VIDEOS) == 4 and not reanudar.EN_CURSO.exists()

print("== En pausa no gasta; al quitarla trabaja y programa solo")
producir.MODO_PRUEBA = False
from bot import automatico as au, aprobaciones
ps_ = por_subir.lista(); assert ps_ and ps_[-1]["texto"].startswith("Cuando te asustas") and "#" in ps_[-1]["texto"] and ps_[-1]["texto"] in MENSAJES
producir._atender_botones = lambda: None; hechos_ = au.temas_hechos(); assert hechos_ and "Cuando te asustas" in hechos_[-1]
au._guardar("orden", {"parado": True}); n = len(LLAMADAS); producir.ejecutar(); assert len(LLAMADAS) == n
H = [2]; au.ahora = lambda: datetime(2027, 1, 5, H[0], 5, tzinfo=au.RD); cuenta = []; real_ep = producir.ejecutar_prueba; producir.ejecutar_prueba = lambda: cuenta.append(producir.MODO_PRUEBA)
def turno_(h): H[0] = h; producir.MODO_PRUEBA = False; producir.ejecutar(); return len(cuenta)
assert au.orden("/seguir") and not au.orden("hola") and [turno_(h) for h in (2, 5, 11, 13, 20, 23)] == [1, 1, 1, 2, 2, 2] and all(cuenta)
au.ahora = lambda: datetime(2027, 1, 6, H[0], 5, tzinfo=au.RD); assert turno_(9) == 3 and au.orden("Parar") and turno_(14) == 3 and au.orden("seguir") and turno_(15) == 4
producir.ejecutar_prueba = real_ep; SIN_VOZ[0] = True; H[0] = 17; producir.MODO_PRUEBA = True; producir.ejecutar(); st = au._leer("automatico"); assert reanudar.EN_CURSO.exists() and st.get("hasta") and not st.get("fallos") and "cupo de Gemini" in MENSAJES[-1]
SIN_VOZ[0] = False; au._guardar("automatico", {**st, "hasta": None}); producir.ejecutar_prueba = lambda: cuenta.append(producir.MODO_PRUEBA)
reanudar.EN_CURSO.write_text("{}"); assert turno_(16) == 5; au.esperar_hasta(datetime(2027, 1, 6, 22, 0, tzinfo=au.RD)); assert turno_(18) == 5 and turno_(23) == 6; reanudar.EN_CURSO.unlink()
lanz = []; au.subprocess = type("S", (), {"run": staticmethod(lambda *a, **k: lanz.append(a) or type("R", (), {"returncode": 0, "stderr": ""})())}); au.ahora = lambda: datetime(2027, 1, 7, 1, 0, tzinfo=au.RD); aprobaciones.relanzar_si_toca(); aprobaciones.relanzar_si_toca(); assert len(lanz) == 1
[au.fallo(True) for _ in range(3)]; assert au.parado() and turno_(13) == 6
producir.ejecutar_prueba = real_ep; producir.MODO_PRUEBA = False
p = REPO / "canales" / "principal.yaml"; p.write_text(p.read_text().replace("pausado: true", "pausado: false"))
os.environ.update(META_PAGE_ID="999", META_PAGE_TOKEN="tok", MINUTOS_TAREA="270"); assert config.canales() == [config.PRINCIPAL] and config.canal_listo(config.PRINCIPAL)
def reel(ruta, descripcion, titulo="", programar=None, **k): REELS.append((titulo, programar)); meta.ULTIMA["programado"] = bool(programar); return f"fb{len(REELS)}"
meta.publicar_reel = reel; producir._relanzar_produccion = lambda: True; producir._guardar_avance_en_repo = lambda *a: True; producir._atender_botones = lambda: None
from bot import publicador; publicador.borrar_pendiente = lambda i: None
config_real = config.cargar_config
def corta(c=None): x = config_real(c); x["produccion"]["cola_maxima"] = 2; return x
producir.cargar_config = corta
MENSAJES.clear(); producir.ejecutar(esperar=lambda s: None)
print("Reels:", len(REELS)); print("\n".join(m[:200] for m in MENSAJES[-1:]))
assert REELS and all(r[1] for r in REELS)
m = json.loads((config.DATOS / "memoria.json").read_text()); assert m[-1]["programado"] and m[-1]["viralidad"]
print("TODO OK")
