# Bot del cuerpo humano

Copia del bot explicativo. Cambian los **temas** (el cuerpo humano, por fuera y por dentro) y las **imágenes**: cada video
se modela desde cero en Blender. Nada se recicla de un video a otro.

## Cómo hace un video

1. Elige un tema viral, escribe el guion, verifica los datos y graba la voz (igual que el explicativo).
2. **Guion de planos:** Claude decide unas 9 escenas nuevas y qué pasa en cada toma, segundo a segundo.
3. **Artistas:** por cada escena, una sesión de Claude escribe el Blender, mira el resultado y lo corrige.
4. **Director:** una mirada al video entero; lo flojo se rehace.
5. **Render** en 12 máquinas de GitHub (sin gastar Claude), montaje y Telegram.

Se actualiza solo: usa el Opus más nuevo de tu plan, el Blender más nuevo que funcione, apunta lo que aprende en
`data/tecnicas.json` y cada dos semanas busca técnicas nuevas.

## Secretos (Settings → Secrets and variables → Actions)

- `ANTHROPIC_API_KEY`: el token de tu plan de Claude (`sk-ant-oat…`). Si falta, la tarea `diagnostico` lo crea por Telegram.
- `GEMINI_API_KEY`: una o varias claves, una por línea; el bot las va rotando.
- `TELEGRAM_CHAT_ID`: el mismo del bot explicativo.
- `TELEGRAM_BOT_TOKEN`: de un bot de Telegram **nuevo** (@BotFather). Si dos bots comparten token, se roban los botones.
- `META_PAGE_ID` y `META_PAGE_TOKEN`: de la página de Facebook, cuando exista. Para las pruebas no hacen falta.
- `FREESOUND_API_KEY`: opcional.

## Uso

- **Video de prueba** (a Telegram, no se publica): Actions → *Bot del cuerpo humano* → Run workflow → `prueba`.
- **Que trabaje solo:** en `canales/principal.yaml`, `pausado: false`.
- **Temas, canales virales, voz, horarios y calidad:** `canales/principal.yaml`.
- **Calidad y gasto de Claude:** `escenas_nuevas`, `escenas_a_corregir` y `turnos_artista`, en ese mismo archivo.
- **Lo que saben los artistas:** `blender/cuerpo/MANUAL.md`; `ejemplos/` son referencias de técnica, no salen en los videos.
- **Prueba sin gastar nada:** `python pruebas/test_cuerpo.py`.
