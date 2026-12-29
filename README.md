# Bot del cuerpo humano

Copia del bot explicativo. Cambian los **temas** (el cuerpo humano, por fuera y por dentro) y las **imágenes**: cada video
se modela desde cero en Blender. Nada se recicla de un video a otro.

## Cómo hace un video

1. Elige un tema viral, escribe el guion, verifica los datos y graba la voz (igual que el explicativo).
2. **Dirección:** en cada video Claude investiga el tema e inventa la idea visual, el estilo, el ritmo, la duración (45 a 90 s) y cuántas
   escenas lleva (14 a 34 por minuto). El guion explica el proceso paso a paso y cada toma muestra lo que se oye, con su transición y sonido.
3. **Artistas:** Claude escribe el Blender de cada escena, mira el resultado y lo corrige (3 escenas por sesión).
4. **Director:** una mirada al video entero; lo flojo se rehace.
5. **Render** en 12 máquinas de GitHub (sin gastar Claude), montaje y Telegram.

Se actualiza solo: usa el Opus más nuevo de tu plan, el Blender más nuevo que funcione, apunta lo que aprende en
`data/tecnicas.json` y cada semana investiga técnicas nuevas y qué engancha. También critica su propio video para superarlo en el siguiente.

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
- **Calidad y gasto de Claude:** `escenas_a_corregir` y `turnos_por_escena`, en ese mismo archivo.
- **Lo que saben los artistas:** `blender/cuerpo/MANUAL.md`; `ejemplos/` son referencias de técnica, no salen en los videos.
- **Prueba sin gastar nada:** `python pruebas/test_cuerpo.py`.
