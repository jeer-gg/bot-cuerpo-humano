"""Termina un video cuyo guion y escenas ya están escritos en videos/NOMBRE (guion.json, planos.json, escenas/*.py): voz, render
repartido, montaje y envío por Telegram. No gasta Claude ni publica nada.
Uso: python -m bot.a_mano NOMBRE"""
import json
import shutil
import sys

from . import config, cuerpo, telegram
from .cuerpo_montaje import montar
from .voz import narrar_guion


def hacer(nombre: str):
    config.usar_canal(config.PRINCIPAL)
    cfg = config.cargar_config(config.PRINCIPAL); p = cfg["produccion"]
    base = config.RAIZ / "videos" / nombre
    guion = json.loads((base / "guion.json").read_text(encoding="utf-8")); planos = json.loads((base / "planos.json").read_text(encoding="utf-8"))
    trabajo = config.RAIZ / "salida" / f"mano-{nombre}"; shutil.rmtree(trabajo, ignore_errors=True); trabajo.mkdir(parents=True)
    (trabajo / "voz").mkdir(); config.PUBLICO.mkdir(parents=True, exist_ok=True)
    tiempos = narrar_guion(guion, cfg, trabajo / "voz", config.PUBLICO)["A"]
    tiempos["total"] = round(float(tiempos["total"]) + 1.4, 3)  # la última imagen respira
    dichas, escritas = len(cuerpo.palabras_de(tiempos)), sum(len(e["voz"].split()) for e in guion["escenas"])
    print(f"Voz: {tiempos['total']:.1f} s, {dichas} palabras ({escritas} escritas)")
    if dichas != escritas:  # por si la alineación junta o parte alguna palabra
        for e in planos["escenas"]:
            for t in e["tomas"]:
                t["desde"] = round(t["desde"] * dichas / escritas)
    plan, avisos = cuerpo.revisar_planos(planos, tiempos, guion)
    print("Avisos del plan:", avisos)
    plan["codigo"] = {k: (base / "escenas" / f"{k}.py").read_text(encoding="utf-8") for k in plan["escenas"]}
    plan["pesos"] = planos.get("pesos") or {}
    plan["color_texto"] = (guion.get("vision") or {}).get("color_texto", ""); plan["textos"] = cuerpo.textos(guion, tiempos, cfg, plan)
    (trabajo / "guion.json").write_text(json.dumps(guion, ensure_ascii=False, indent=1), encoding="utf-8")
    (trabajo / "plan_cuerpo.json").write_text(json.dumps(plan, ensure_ascii=False, indent=1), encoding="utf-8")
    cuadros = cuerpo.dibujar(plan, trabajo, {}, p)
    final = montar(plan, cuadros, config.PUBLICO / tiempos["audio"], trabajo, None)
    telegram.video(final, f"{guion['titulo']}\n\n{guion['descripcion']}\n{guion['pregunta_comentarios']}\n\n{' '.join(guion['hashtags'])}\n\n(No se publicó: es para que lo revises.)")
    return final


if __name__ == "__main__":
    try:
        hacer(sys.argv[1])
    except Exception as e:  # noqa: BLE001
        telegram.aviso_seguro(f"El video «{sys.argv[1]}» falló: {str(e)[:400]}")
        raise
