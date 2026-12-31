"""Dibuja los cuadros de un video. El plan trae el código de las escenas, escritas nuevas para ese video.
  python render.py plan.json salida/ --parte 0 --partes 12 [--ancho 540 --muestras 6]
plan: {"codigo": {"id": "código python con construir()"}, "tomas": [{"escena", "toma", "cuadros", "t0"}]}"""
import argparse, importlib.util, json, os, shutil, sys, tempfile, time
from pathlib import Path
AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
FPS = 24


def tramos(plan, parte, partes):
    """Reparte los cuadros entre máquinas, juntando los de la misma escena para construirla menos veces."""
    cuadros = [(t["escena"], k, i) for k, t in enumerate(plan["tomas"]) for i in range(t["cuadros"])]
    cuadros.sort(key=lambda c: c[0])
    pesos = plan.get("pesos") or {}  # segundos por cuadro medidos en la vista previa: las escenas lentas se reparten entre más máquinas
    normal = sorted(pesos.values())[len(pesos) // 2] if pesos else 1.0
    total, suma, mios = sum(pesos.get(c[0], normal) for c in cuadros), 0.0, []
    for c in cuadros:
        if min(partes - 1, int(suma / total * partes)) == parte:
            mios.append(c)
        suma += pesos.get(c[0], normal)
    return mios


def cargar(archivo):
    """Ejecuta construir() de un archivo de escena. Devuelve (mover, vistas)."""
    spec = importlib.util.spec_from_file_location("escena_" + Path(archivo).stem, archivo)
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return m.construir()


def poner(mover, vistas, K, toma, t, u):
    """Coloca escena y cámara: t = segundos desde que empezó la escena, u = 0..1 dentro de la toma."""
    from lib import look, V
    import inspect
    if len(inspect.signature(mover).parameters) >= 3:
        mover(t, u, toma)
    else:
        mover(t, u)
    _, p0, m0, p1, m1, f0, f1, lente, f = vistas[toma]
    K.data.lens = lente; K.data.dof.aperture_fstop = f
    look(K, V(*p0) * (1 - u) + V(*p1) * u, V(*m0) * (1 - u) + V(*m1) * u, focus=f0 * (1 - u) + f1 * u)


def dibujar(destino, tmp):
    import bpy
    bpy.context.scene.render.filepath = str(tmp)
    bpy.ops.render.render(write_still=True); os.replace(tmp, destino)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("plan"); ap.add_argument("salida")
    ap.add_argument("--parte", type=int, default=0); ap.add_argument("--partes", type=int, default=1)
    ap.add_argument("--ancho", type=int, default=540); ap.add_argument("--muestras", type=int, default=6)
    a = ap.parse_args()
    import bpy  # noqa: F401
    plan = json.loads(Path(a.plan).read_text(encoding="utf-8")); tomas = plan["tomas"]
    carpeta = Path(tempfile.mkdtemp())
    if plan.get("base"):  # lib.py y humano.py tal como estaban cuando se aprobaron las escenas
        base = Path(tempfile.mkdtemp()); shutil.copy(AQUI / "humano.npz", base)
        for k, c in plan["base"].items():
            (base / k).write_text(c, encoding="utf-8")
        sys.path.insert(0, str(base))
    import lib
    lib.R.update(w=a.ancho, h=a.ancho * 16 // 9, spp=a.muestras)
    for k, c in plan["codigo"].items():
        (carpeta / f"{k}.py").write_text(c, encoding="utf-8")
    salida = Path(a.salida); salida.mkdir(parents=True, exist_ok=True)
    actual = mover = vistas = K = None
    for escena, k, i in tramos(plan, a.parte, a.partes):
        t = tomas[k]; destino = salida / f"t{k:03d}_{i:03d}.png"
        if destino.exists():
            continue
        if escena != actual:
            t0 = time.time(); mover, vistas = cargar(carpeta / f"{escena}.py"); K = lib.cam(50, 2); actual = escena
            print(f"[{escena}] construida en {time.time() - t0:.0f} s", flush=True)
        t0 = time.time(); poner(mover, vistas, K, t["toma"], t["t0"] + i / FPS, i / max(1, t["cuadros"] - 1))
        dibujar(destino, salida / f"_tmp{a.parte}.png")
        print(f"{destino.name} {time.time() - t0:.1f} s", flush=True)


if __name__ == "__main__":
    main()
