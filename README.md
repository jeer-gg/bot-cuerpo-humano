# Bot del cuerpo humano

Copia del bot explicativo. Cambian dos cosas: los **temas** (el cuerpo humano, por fuera y por dentro) y las
**imágenes** (3D realista de Blender en vez de ilustraciones). Lo demás es igual: temas virales, lecciones,
series, voz de Gemini, control de calidad, puntaje viral, horarios y publicación en Facebook.

## Secretos (Settings → Secrets and variables → Actions)

- `ANTHROPIC_API_KEY`, `GEMINI_API_KEY`, `TELEGRAM_CHAT_ID`: los mismos del bot explicativo.
- `TELEGRAM_BOT_TOKEN`: de un bot de Telegram **nuevo** (@BotFather). Si dos bots comparten token, se roban los botones.
- `META_PAGE_ID` y `META_PAGE_TOKEN`: de la página de Facebook, cuando exista. Para las pruebas no hacen falta.
- `FREESOUND_API_KEY`: opcional.

## Uso

- **Video de prueba** (a Telegram, no se publica): Actions → *Bot del cuerpo humano* → Run workflow → `prueba`.
- **Que trabaje solo:** en `canales/principal.yaml`, `pausado: false`.
- **Temas, canales virales, voz, horarios y calidad:** `canales/principal.yaml`.
- **Escenas 3D:** `blender/cuerpo`.
- **Prueba sin gastar nada:** `python pruebas/test_cuerpo.py`.
