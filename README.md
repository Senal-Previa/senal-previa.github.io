# Señal Previa · MVP — los mercados de predicción, explicados en español

Señal Previa es un analizador automático (bot) de mercados de predicción: lee datos públicos y publica un informe diario en español.

Producto: cada mañana se leen los **datos públicos** de Polymarket y Kalshi y se genera un informe en español con:
los mayores movimientos de 24 h, Fed/economía y bancos centrales, cripto, fútbol, política mundial, top 10 por volumen,
mercados nuevos y los que cierran en 72 h. **América Latina** aparece como sección propia **solo cuando hay mercados con
volumen real** (≥ 5.000 $ en 24 h; se cambia en `MIN_VOL_LATAM`).

Archivos que genera:
- `informes/AAAA-MM-DD.md` y `.html` → informe completo
- `informes/AAAA-MM-DD_telegram.txt` → post diario para Telegram
- `informes/AAAA-MM-DD_sin_traducir.txt` → títulos que las reglas no supieron traducir (para ir añadiendo reglas)
- `site/index.html` → landing con la muestra del día (plantilla en `plantillas/landing.html`)
- `site/informes/index.html` → informe del día publicado en la web
- `data/snapshots/AAAA-MM-DD.json` → foto de los datos

**Público:** hispanohablantes fuera de España. **No dirigido a residentes en España.** Sin enlaces de afiliado, sin "apuesta aquí", sin promesas de ganancias, sin tocar dinero de nadie.

## 1. Ejecutarlo en tu PC
```
pip install -r requirements.txt
python generar_informe.py
```
Tarda unos 20 s. No necesita ninguna cuenta: las dos API son públicas y de solo lectura.

## 2. Traducción (sin IA de pago)
`traduccion.py` traduce por reglas los patrones de título más comunes (decisiones de la Fed y otros bancos centrales,
"¿Qué precio tocará X…?", "X por encima de N el día…", elecciones y candidaturas, "¿Cuándo dejará X el cargo?", campeones de liga,
"Equipo contra Equipo", lanzamientos y anuncios…) y las opciones (fechas, cifras, "p.b.", "más de / menos de").
**Regla de oro:** nunca mezcla idiomas. Si un título no encaja en ninguna regla, sale el título original entre comillas con una etiqueta en
español, por ejemplo: «Will the FDA approve MDMA for PTSD?» · mercado de Actualidad (título original en inglés).
Para mejorar la cobertura: mira `informes/…_sin_traducir.txt` y añade una regla en `REGLAS` o una frase exacta en `GLOSARIO`.

(Hay una capa IA opcional ya programada —`OPENAI_API_KEY` o `XAI_API_KEY`—, desactivada por decisión: sin IA de pago por ahora.)

## 3. Pago de prueba: Stripe Payment Link de 1 $ (7 días)
1. Crea tu cuenta en stripe.com (país: España; te pedirá DNI, IBAN y datos fiscales). Puedes empezar en **modo de prueba** sin cobrar.
2. **Product catalog → + Add product**: nombre "Señal Previa Pro · prueba 7 días", precio **1,00 USD**, **One-off** (pago único, no recurrente).
3. **Payment Links → + New**: elige ese producto. En *After payment* deja la página de confirmación de Stripe con este texto:
   "Gracias. En menos de 24 h recibirás por correo el acceso al canal privado de Telegram (7 días)". Activa *Collect customer email* (viene por defecto)
   y añade un campo personalizado "Usuario de Telegram (opcional)". Si Stripe lo permite, añade también una casilla obligatoria "No resido en España".
4. Copia la URL (`https://buy.stripe.com/…`) y sustitúyela en `plantillas/landing.html` donde pone `#TODO-STRIPE-PAYMENT-LINK`.
5. Prueba el flujo en modo test con la tarjeta 4242 4242 4242 4242 antes de activarlo en real.

**Entrega manual (semana de validación, lo más simple):**
1. Crea un canal **privado** de Telegram "Señal Previa Pro".
2. Cada mañana, al ver un pago nuevo (Stripe te avisa por correo), crea en el canal un **enlace de invitación con límite de 1 uso y caducidad de 7 días**
   (Administrar canal → Enlaces de invitación → Crear enlace) y envíalo al correo del cliente con una plantilla fija.
3. Publica en el canal privado el informe ampliado del día (el `.md` completo) y avisos de movimientos fuertes.
4. Apunta en una hoja: fecha, correo, país declarado, fecha fin. El día 8 expulsa a quien no haya renovado.
5. Si alguien no recibe el acceso en 24 h o lo pide, reembolso desde Stripe (1 clic).
Con 5–20 pagos esto se hace a mano en 5 minutos al día. Automatizarlo (webhook de Stripe → bot de Telegram) solo si se valida.

## 4. Publicar en GitHub Pages (gratis)
1. Crea un repositorio nuevo en GitHub (por ejemplo `senalprevia`) y sube esta carpeta entera.
2. En el repo: **Settings → Pages → Source: GitHub Actions**.
3. Pestaña **Actions → Informe diario → Run workflow** para la primera publicación.
4. La web quedará en `https://TU-USUARIO.github.io/senalprevia/`. Para un dominio propio, cómpralo y configúralo en Settings → Pages → Custom domain.

## 5. Automatización diaria
`.github/workflows/informe-diario.yml` se ejecuta cada día a las 06:30 UTC (07:30 en Madrid en invierno): genera el informe, lo guarda en el repo y publica la web.
El post de Telegram (`informes/…_telegram.txt`) de momento se copia y pega a mano.

## 6. Lo que tienes que hacer tú (TODOs)
| Qué | Dónde | Nota |
|---|---|---|
| Cuenta GitHub + repo + Pages | — | Punto 4 |
| Formulario de correos | `plantillas/landing.html` → `TU_ID_FORMSPREE` | Formspree gratis (50 envíos/mes) o Google Forms |
| Stripe Payment Link 1 $ | `plantillas/landing.html` → `#TODO-STRIPE-PAYMENT-LINK` | Punto 3 |
| Canal privado de Telegram + canal público | — | Punto 3 y `plan_distribucion.md` |
| Analítica GoatCounter | `plantillas/landing.html` → `TU-CODIGO` (descomentar) | Gratis, sin cookies |
| Responsable y correo de contacto (RGPD) | sección `#privacidad` | Obligatorio antes de recoger correos |
| Dominio | — | Pendiente de comprobar: senalprevia.com / senalprevia.es |

**Importante:** edita siempre `plantillas/landing.html`, no `site/index.html` (se regenera cada día).

## 7. Aviso legal usado
"Contenido informativo, no es asesoramiento financiero ni invitación a apostar; no disponible para residentes en España." Aparece en la landing, el informe y el post de Telegram. No es asesoramiento jurídico: ver `notas_legales.md`.
