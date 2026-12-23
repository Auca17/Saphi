# HANDOFF — 2026-12-22

## Qué es el proyecto
Saphi: app web instalable (PWA) de jardinería para principiantes de Mendoza/Cuyo. Django 5.2 + HTMX + JS vanilla.
Usuario objetivo: "gente que no tiene mucha idea, y les gustaria un patio lindo, sin la incertidumbre si las plantas que planto alrededor no se estan matando, por debajo, en las raices o las sombras."

## Estado actual
- Rama `main` limpia en `fb3771b`. La ronda demo-v5 está terminada y mergeada (PRs #45 a #49):
  - #45: dibujos de plantas con más personalidad (maíz, papa, copas de árboles).
  - #46: landing nueva (4 paneles bajo tierra y plano en vivo con modos Sombra/Crecimiento/Raíces/Avisos).
  - #47: carga más rápida (página del plano: Lighthouse 78→95, HTML 64→20 KB gzip).
  - #48: tamaños reales de plantas, línea de crecimiento ("hoy chica → adulta en ~N días"), plantas chicas como punto, avisos `undersized`, `row_crowded` y `toxic_overhang`.
  - #49: las plantas comestibles muestran "Qué parte es tóxica" sin la etiqueta roja.
- **`feat/simple-sheet-tutorial` junta todo lo posterior a #49** (reemplaza a `feat/seo-share-preview`, `feat/ceibo-toxic`, `feat/plant-pests` y `feat/veg-art`). Falta abrir el PR y mergear.
  - Sitemap y vista previa de WhatsApp, ceibo marcado como tóxico, plagas en la ficha, y zapallito y papa redibujados.
  - Tutorial de 5 paradas sobre el plano real (`static/js/tour.js`): sale una vez después de la guía y se repite desde Perfil.
  - La app instalada avisa "Hay una versión nueva" cuando cambia algún archivo estático de `SHELL_STATIC`.
- **`feat/plan-desktop-stages`** sale de `feat/simple-sheet-tutorial` (que ya incluye la preparación para Vercel). Falta abrir el PR y mergear.
  - Plano con cuadrados en vez de círculos; las cuentas del motor de reglas no cambiaron. Al soltar, la planta queda donde se suelta, sin rebote.
  - El dueño marca la etapa de cada planta (`Placement.stage`, migración `spaces/0006`). La app solo avisa cuando pasó el tiempo habitual (`growth.next_stage_due`) y nunca la cambia sola.
  - Dibujos vistos desde arriba rehechos (`saphi_art/topview.py`). La prueba de parecidos compara color y forma, no solo silueta.
  - Escritorio desde 1200 px: panel lateral con marca, persona, las 4 secciones, Catálogo y Glosario (`partials/nav.html`). Entre 900 y 1199 px, y siempre en el plano, queda el muelle chico. Hojas desenfocadas en los bordes (`static/backdrop/leaves.webp`, ya desenfocada para no gastar GPU).
  - Los diseños de Inicio, Jardín, Cosecha y Perfil están en `static/css/sections.css`. La idea salió de 4 maquetas que trajo el usuario; se dejó afuera lo que no tiene datos reales (humedad del suelo, UV, rinde estimado, riego por goteo, notificaciones).
  - Íconos de cultivos: `{% produce_icon %}` usa `static/produce/<art_key>.svg`. Se dibujan con `scripts/build_produce.py`; no editar los SVG a mano. Lo que no es cultivo usa el dibujo de la planta recortado.
  - Jardín y Cosecha tienen plantillas separadas (`spaces/jardin.html`, `spaces/cosecha.html`). Cosecha suma calendario de 3 meses con las ventanas reales (`harvest_calendar`, `?desde=AAAA-MM`), historial y "Anotar cosecha" (`/cosecha/anotar/`), que valida igual que la API (`harvests.clean_harvest`).
  - Perfil muestra los logros ganados (`/perfil/logros/?resumen=1`, se carga aparte) y un buscador en la colección.
  - Plano: cada planta se reconoce por un ícono de costado (`saphi_art/icon.py`); en la huerta es el fruto o la verdura. El cuadrado marca el lugar que ocupa y el punto verde, que está lista para cosechar (`growth.is_ready`). Si cambia un dibujo, correr `scripts/build_boxes.py`.
  - Inicio (escritorio): "Tus plantas" cuenta etapas y riego (`apps/spaces/overview.py`), solo con datos del plano y del catálogo. Las vistas previas (`miniplan.py`) llevan puntos en vez de líneas por metro.
  - Inicio: el cielo va detrás del saludo (rayos suaves de día, luna difusa de noche), en celular y escritorio.
  - El tamaño de una planta llega hasta el borde del espacio o hasta la vecina (`sizeRoom` en `sandbox.js`). Una planta baja bajo un árbol no cuenta como amontonada (`under_canopy`, 30 cm libres al tronco); la regla está en Python y en JS.
  - Ficha de planta con subtítulos y "Preguntas frecuentes" al final. `pests.py` suma `product`: tipo o principio activo con fuente, nunca marca ni dosis. Quedan plantas sin plagas cargadas por falta de fuente; la ficha lo dice.
  - 8 plantas de vivero (73 en total): las 7 de las fotos del Easy y la violeta de los Alpes, cuya parte más tóxica es la raíz (`seed_data_nursery.py`, migración `catalog/0012`).
  - 66 plantas más de las fotos de un vivero de Mendoza (139 en total): `seed_data_vivero.py`, migraciones `catalog/0014` a `0016`. Los dibujos salen de una tabla (`species_vivero.FORMS`): sumar una planta es una fila por archivo. Hay identificaciones por confirmar; la lista está en `docs/plants-sources.md`.
  - La colección muestra el nombre de las plantas por descubrir.
  - Cosecha: arriba va "Lo próximo a cosechar" (`next_harvests` en `timeline.py`) y un solo aviso junta las fechas de siembra que faltan (`/cosecha/fechas/`). Cada espacio dice "N cosas para revisar" o "Todo en orden".
  - Catálogo: grilla de dibujos grandes y filtros por sol, poco riego y sin tóxicas. "Sin tóxicas" también saca las que tienen una parte tóxica, como el tomate. Sombra y poco riego a la vez dan cero plantas: es un dato real, no un error.
  - Catálogo y ficha (maquetas del usuario, 23/12): fichas con "Agregar" y "Guardar", orden, grilla o lista, y filtros de árboles, nativas, guardadas y "se siembra ahora". La ficha va en 3 columnas desde 1300 px. Quien inició sesión ve el menú también en Catálogo y Glosario.
  - Plantas guardadas: modelo `SavedPlant` (migración `catalog/0013`), incluido en la descarga de datos. "Agregar" (`/catalogo/<slug>/agregar/`) elige el espacio y abre el plano con `?plantar=<slug>`; el plano la agrega una sola vez.
  - Sin datos con fuente todavía: origen, follaje, velocidad de crecimiento y consejos de poda. Por eso no aparecen en la ficha.
  - Perfil: la colección va aparte de los ajustes, y "Borrar mi cuenta" queda sola al final.
  - Panel de planta en el plano: primero cómo está y qué avisos tiene; "Sol en este lugar" (solo si hay sombras dibujadas) y "Tamaño y maceta" van cerrados.
  - Forma del terreno (`GroundZone`, migración `spaces/0007`): recortes para terrenos en L, pileta, patio, camino, casa y cantero. Se carga con el botón "Forma" del plano, y al crear un espacio se pregunta si es rectángulo o L. El área, el suelo libre y los avisos lo respetan (`docs/rules-engine.md`). Si cambia el tamaño del espacio, el recorte sigue a su borde (`_fit_zones`).
  - El plano, las miniaturas y la postal comparten el dibujo del terreno: `apps/spaces/ground.py` en el servidor y `groundSVG` en `sandbox.js`; un cambio va en los dos. El PNG de la postal lo dibuja un rasterizador propio que no entiende todos los comandos SVG (por ejemplo `t`).
  - "Mapa de sol" en el plano (`?vista=sol`): horas de sol por lugar, con las sombras que dibujó el dueño. También cuentan las plantas que hoy miden 1,5 m o más. Ahí mismo se pregunta la zona y hacia dónde mira el plano.
  - Aspecto del plano: fondo liso con borde fino. Se probó césped y borde de ladrillo y se descartó; el ladrillo queda solo en las paredes que dan sombra.
  - El cuadro de cada planta mide lo que mide hoy (`growth.size_now`); el tamaño adulto se ve punteado al seleccionarla. La maceta es un borde con las proporciones de la planta, redonda o rectangular (`Placement.pot_shape`, migración `spaces/0008`).
  - Cosecha: calendario con línea de crecimiento y color según cuándo se cosecha. Ficha: corte de la tierra con las raíces, "En tu huerta/jardín" y la etapa propia.
- `odd/` y `db.sqlite3` no se suben al repo: lo importante de esos archivos está resumido acá.

## Decisiones tomadas y por qué
- **Etiqueta "Tóxica"** (#49):
  - Durazno, damasco, ciruelo, tomate, papa y berenjena no la llevan; solo tienen una nota que nombra la parte tóxica. No tiene sentido asustar con un durazno.
  - Las ornamentales (paraíso, acacia blanca, azalea, hortensia) mantienen la etiqueta y la nota.
  - Consecuencia: el aviso "Cuidado al cosechar" ya no salta con frutales. En la práctica no salta nunca, porque jardín y huerta no comparten espacio.
- **Plantas venenosas para la cosecha:** según la auditoría, ninguna planta del catálogo envenena la cosecha vecina por la tierra. La alelopatía baja el rendimiento, no hace insegura la comida. Los riesgos reales son hojas o frutos tóxicos que caen en la cosecha.
- **Tamaño en el plano:** el plano dibuja la planta adulta (`spread_x/y_cm_max`); `spacing_cm` no se usa.
- **Cambios de datos del catálogo:** van en migraciones nuevas con valores congelados (ver 0009 y 0010). Las migraciones de siembra 0002, 0004, 0006 y 0007 importan los `seed_data*.py` en vivo, así que no hay que editar datos viejos contando con ellas.
- **Diferencias con el prototipo:** `prototype/` no se edita. Si el texto difiere a propósito, se registra en `INTENTIONAL_DIVERGENCES` (`saphi_rules/tests/test_parity.py`).
- **Service worker:** los archivos sin hash en el nombre van primero a la red, y la instalación usa `cache: "reload"`. Antes podía mezclar el `sandbox.js` viejo con el CSS nuevo y pintaba manchas negras en el plano.
- **CSP:** los scripts inline llevan nonce; nada de handlers inline.

- **Poca información a la vista:** la app puede saber mucho, pero muestra poco. Una función nueva que no ayuda a decidir qué hacer hoy va cerrada o no va. La toxicidad nunca se esconde.

## Lo que descartamos o rechazó el usuario
- La etiqueta roja "Tóxica" en plantas que se comen.
- El mensaje "achicá su tamaño" en el aviso de amontonamiento: se sacó a pedido, porque la planta igual crece.
- Una landing con muchas tarjetas: el pedido fue "no poner tantas cartas al pedo".

## Preferencias de trabajo en este proyecto
- Respuestas cortas en español rioplatense, una pregunta por vez.
- Commits convencionales, sin firma ni atribución de IA.
- Nunca subir `.env`, `db.sqlite3`, `odd/` ni `.atl/`.
- No tocar `prototype/`, `docs/PRD*.md`, `docs/adr/` ni `saphi-startup/`.
- Para UI/UX le gusta usar un subagente con la skill `impeccable`.
- Trabajo en ramas `feat/...` con PR; Claude revisa y mergea.
- Preguntar antes de borrar o publicar algo.
- Nunca matar procesos por nombre de imagen, porque cierra su Chrome; solo por PID propio.
- Nunca pedirle contraseñas por chat.

## Próximos pasos
Lanzamiento previsto: principios de enero de 2027.

1. **Hosting**: el usuario prefiere Vercel. El repo quedó preparado (`docs/DEPLOY-VERCEL.md`), sin publicar nada: falta que importe el proyecto y cargue la base, el mail y las claves. El plan gratis es solo para uso no comercial. Tiene que cargar en menos de 5 a 7 segundos. `render.yaml` sigue como alternativa.
1b. **Marca "Saphi"**: buscar en INPI (Argentina) si alguien la registró en las clases 9, 42 o 44 antes del lanzamiento.
1c. **Catálogo de viveros de Mendoza**: el usuario va a pasar fotos de plantas que se venden en los viveros locales. Hay que sumar esas plantas con sus nombres. Ya están las 7 del Easy; faltan las de los viveros. "Grataeus vanhedeni" es *Pyracantha crenatoserrata* y "Oliveta Aurea" se cargó como *Ligustrum ovalifolium* (a confirmar en el vivero).
1d. **Fotos reales en la ficha de cada planta**: además del dibujo, mostrar fotos reales (hoja, flor, planta entera) en el detalle, junto a la toxicidad. Las fotos las pasa el usuario más adelante. Revisar licencias y peso de las imágenes.
2. Configurar el mail de login en producción (ver Pendientes del usuario).
3. Backups de la base y cron del pronóstico (`fetch_forecast`, ver `docs/weather.md`).
4. Arreglos chicos:
   - falta dar más personalidad a las demás verduras;
   - hay que confirmar con fuentes los `years_to_adult`.
4b. Hecho en `feat/seo-share-preview`: `sitemap.xml`, `robots.txt`, vista previa de links (Open Graph) con `static/icons/share-card.png`, postal del jardín como vista previa de los links compartidos, datos estructurados en la landing y HSTS de 1 hora por defecto en producción.
5. Más adelante:
   - separar región y localidad (para sumar otras provincias);
   - notificaciones push (VAPID);
   - aliviar el arte de la lista del catálogo (~54 KB gzip).

## Cómo correrlo
```
uv sync
uv run python manage.py migrate
uv run python manage.py createsuperuser
uv run python manage.py runserver 0.0.0.0:8000
uv run python manage.py fetch_forecast            # clima en /inicio/
uv run python manage.py dev_qa_seed --email qa@saphi.test   # espacio demo
uv run ruff check . && uv run ruff format --check .
DEBUG=True uv run pytest -q                        # ~9170 tests
```
- El login en `/entrar/` es sin contraseña. En desarrollo, el código de 6 dígitos sale en la consola del server.
- Variables de entorno, solo nombres:
  - `DJANGO_SECRET_KEY`, `DEBUG`, `ALLOWED_HOSTS`, `CSRF_TRUSTED_ORIGINS`, `DATABASE_URL`, `SITE_URL`;
  - mail: `EMAIL_URL` o `EMAIL_HOST`/`EMAIL_PORT`/`EMAIL_HOST_USER`/`EMAIL_HOST_PASSWORD`/`EMAIL_USE_TLS`, y `DEFAULT_FROM_EMAIL`.

## Pendientes del usuario
- Crear una cuenta de Gmail dedicada y una contraseña de aplicación, y cargarlas en el `.env` (nunca en el chat).
- Decidir: PWA o empaquetarla como `.exe` o APK.
- Decidir: cambiar "Mendoza" por "Cuyo" en el subtítulo de la landing.
- Crear cuentas para monitoreo de errores (Sentry, plan gratis) y analítica sin cookies (Plausible o Umami), si se quieren antes del lanzamiento. Las claves van en el `.env` del hosting.
- Cuando el dominio final esté andando: subir `SECURE_HSTS_SECONDS` a 31536000 y cargar `/sitemap.xml` en Google Search Console (ver `docs/DEPLOY.md`).
- Aprobar el borrado de las carpetas de trabajo viejas fuera del repo (`wt-v3-*`, `wt-v4-*`, `wt-v5-*` y las de qa). Solo existen en la PC vieja.
