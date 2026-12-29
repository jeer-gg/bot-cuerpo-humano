"""Vista previa de una escena, para que quien la escribe la MIRE y la corrija.
  python ver.py escena.py [t1,t3]      -> vista_<escena>.png: cada toma al empezar, a la mitad y al terminar + avisos medidos
Las duraciones salen de tomas.json (si está junto a la escena)."""
import json, sys, time
from pathlib import Path
import numpy as np
AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))


def main():
    archivo = Path(sys.argv[1]).resolve(); pedidas = [x for x in (sys.argv[2] if len(sys.argv) > 2 else "").split(",") if x]
    import lib
    lib.R.update(w=300, h=533, spp=5)
    from render import cargar, dibujar, poner
    import bpy
    from PIL import Image, ImageDraw
    datos = {}
    f = archivo.parent / "tomas.json"
    if f.exists():
        datos = json.loads(f.read_text(encoding="utf-8")).get(archivo.stem, {})
    t0 = time.time(); mover, vistas = cargar(archivo); obra = time.time() - t0
    faltan = [k for k in datos if k not in vistas]
    if faltan:
        print("ERROR: faltan estas tomas en vistas:", faltan); sys.exit(1)
    nombres = [k for k in (pedidas or list(datos) or list(vistas)) if k in vistas]
    K = lib.cam(50, 2); caras = sum(len(o.data.polygons) for o in bpy.data.objects if o.type == "MESH")
    print(f"Construida en {obra:.0f} s; {caras/1e6:.2f} M de caras" + ("  AVISO: pasa de 40 s, aligérala" if obra > 40 else ""))
    hoja = Image.new("RGB", (300 * len(nombres), 533 * 3 + 40)); d = ImageDraw.Draw(hoja); tmp = archivo.parent / f"_v_{archivo.stem}.png"
    for c, k in enumerate(nombres):
        info = datos.get(k, {}); a, dur = float(info.get("t0", 0)), float(info.get("dura", 1.5)); im = []
        for fila, u in enumerate((.06, .5, .94)):
            t1 = time.time(); poner(mover, vistas, K, k, a + dur * u, u); dibujar(archivo.parent / f"_w_{archivo.stem}.png", tmp); seg = time.time() - t1
            x = Image.open(archivo.parent / f"_w_{archivo.stem}.png").convert("RGB"); hoja.paste(x, (300 * c, 40 + 533 * fila)); im.append(np.asarray(x, float) / 255)
        d.text((300 * c + 6, 12), f"{k}: empieza, mitad, termina", fill=(255, 255, 255))
        x, m, y = im; av = []; cambio = max(np.abs(x - y).mean(), np.abs(x - m).mean(), np.abs(m - y).mean())
        if m.mean() < .05 or y.mean() < .05: av.append("se queda casi NEGRA a mitad o al final")
        if x.mean() < .05: av.append("casi NEGRA: falta luz o la cámara está dentro de algo")
        if x.mean() > .80: av.append("QUEMADA: baja las luces")
        if x.std() < .045: av.append("casi LISA: la cámara está pegada a algo o el objeto no sale")
        if cambio < .012: av.append("casi NO SE MUEVE: agranda la acción o la cámara")
        if (x.max(2) - x.min(2)).mean() < .08: av.append("poco COLOR")
        print(f"  {k}: brillo {x.mean():.2f}, cambio {cambio:.3f}, {seg:.1f} s" + ("  AVISO: " + "; ".join(av) if av else "  ok"))
    salida = archivo.parent / f"vista_{archivo.stem}.png"; hoja.save(salida); print("Mira la imagen:", salida.name)


if __name__ == "__main__":
    main()
