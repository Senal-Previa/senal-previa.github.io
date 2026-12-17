#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Señal Previa - generador del informe diario en español de mercados de predicción.
Solo lectura de datos públicos (Polymarket Gamma API y Kalshi Trade API v2).
Sin cuentas, sin enlaces de referido, sin llamadas a apostar. Contenido informativo.
Uso:  python3 generar_informe.py            (genera informe de hoy)
"""
import json, os, re, sys, html, datetime as dt, time
from zoneinfo import ZoneInfo
from pathlib import Path
import requests
sys.path.insert(0, str(Path(__file__).resolve().parent))
from traduccion import titulo_mercado, opcion as opcion_es

BASE = Path(__file__).resolve().parent
DATA = BASE / "data"; REPORTS = BASE / "informes"; SITE = BASE / "site"
for p in (DATA / "snapshots", REPORTS, SITE / "informes"):
    p.mkdir(parents=True, exist_ok=True)

UA = {"User-Agent": "senalprevia-informe/0.1 (lectura de datos publicos)"}
GAMMA = "https://gamma-api.polymarket.com"
KALSHI = "https://api.elections.kalshi.com/trade-api/v2"
NOW = dt.datetime.now(dt.timezone.utc)
HOY = NOW.astimezone(ZoneInfo("Europe/Madrid")).date()  # fecha de Madrid (horario de verano incluido)
MIN_VOL24 = 20000      # USD de volumen 24h mínimo para considerar movimientos
MIN_VOL_LATAM = 5000   # la sección América Latina solo aparece si hay mercados con este volumen 24h
DISCLAIMER = ("Contenido informativo y educativo. No es asesoramiento financiero ni una invitación a "
              "apostar o a operar. Las probabilidades son las implícitas en precios de mercados de terceros "
              "y pueden cambiar en cualquier momento. Servicio no dirigido ni disponible para residentes en España.")

def get(url, params=None, tries=3):
    for i in range(tries):
        try:
            r = requests.get(url, params=params, headers=UA, timeout=30)
            if r.status_code == 429:
                time.sleep(2 * (i + 1)); continue
            r.raise_for_status(); return r.json()
        except Exception as e:
            err = e; time.sleep(1.5)
    print(f"[aviso] fallo al leer {url}: {err}", file=sys.stderr); return None

def fnum(x, d=0.0):
    try: return float(x)
    except (TypeError, ValueError): return d

def parse_list(x):
    if isinstance(x, list): return x
    try: return json.loads(x or "[]")
    except Exception: return []

def pdate(s):
    if not s: return None
    try: return dt.datetime.fromisoformat(s.replace("Z", "+00:00"))
    except Exception: return None

# ---------------------------------------------------------------- Polymarket
def fetch_polymarket():
    events = []
    for off in range(0, 1000, 250):
        b = get(f"{GAMMA}/events", {"limit": 250, "offset": off, "active": "true", "closed": "false",
                                     "order": "volume24hr", "ascending": "false"})
        if not b: break
        events += b
        if len(b) < 250: break
    new = get(f"{GAMMA}/events", {"limit": 100, "active": "true", "closed": "false",
                                  "order": "createdAt", "ascending": "false"}) or []
    seen = {e["id"] for e in events}
    events += [e for e in new if e["id"] not in seen]
    out = []
    for e in events:
        tags = [t.get("label", "") for t in e.get("tags", []) or []]
        for m in e.get("markets", []) or []:
            if m.get("closed") or not m.get("active", True): continue
            outs, prices = parse_list(m.get("outcomes")), parse_list(m.get("outcomePrices"))
            if not prices: continue
            p = fnum(prices[0]); ch = m.get("oneDayPriceChange")
            out.append({
                "fuente": "Polymarket", "id": "pm-" + str(m.get("id")),
                "evento": e.get("title", ""), "pregunta": m.get("question", ""),
                "opcion": m.get("groupItemTitle") or (outs[0] if outs else "Sí"),
                "multi": len(e.get("markets", [])) > 1,
                "prob": p, "cambio24h": fnum(ch) if ch is not None else None,
                "vol24h": fnum(m.get("volume24hr")), "vol_total": fnum(m.get("volume")),
                "evento_vol24h": fnum(e.get("volume24hr")),
                "cierre": m.get("endDate") or e.get("endDate"), "creado": e.get("createdAt"),
                "tags": tags, "slug": e.get("slug", ""),
                "descripcion": (m.get("description") or e.get("description") or "")[:600],
                "nota": nota_resolucion(e.get("title", ""), (m.get("description") or "") + " " + (e.get("description") or "")
                                        + " " + str(m.get("resolutionSource") or e.get("resolutionSource") or "")),
            })
    return out

def nota_resolucion(titulo, reglas):
    """Aviso corto cuando la regla de resolución no es la que un lector supondría."""
    t, r = (titulo or "").lower(), (reglas or "").lower()
    if "de facto" in t:
        return "Se resuelve según quién ejerce el poder de hecho, no según el reconocimiento oficial."
    if not re.search(r"leader|president|head of state|prime minister|ruler", t): return ""
    if "un.org" in r or "united nations" in r or "officially recognized" in r or "internationally recognized" in r:
        return "Ojo: se resuelve según quién reconoce oficialmente la ONU, no según quién gobierna de hecho."
    return ""

# ---------------------------------------------------------------- Kalshi
def fetch_kalshi():
    out, cursor, pages = [], None, 0
    while pages < 15:
        params = {"limit": 200, "status": "open", "with_nested_markets": "true"}
        if cursor: params["cursor"] = cursor
        b = get(f"{KALSHI}/events", params)
        if not b: break
        for e in b.get("events", []):
            ms = e.get("markets", []) or []
            ev24 = sum(fnum(m.get("volume_24h_fp")) for m in ms)
            for m in ms:
                last = fnum(m.get("last_price_dollars")); prev = m.get("previous_price_dollars")
                bid, ask = fnum(m.get("yes_bid_dollars")), fnum(m.get("yes_ask_dollars"))
                p = (bid + ask) / 2 if bid and ask and ask - bid < 0.1 else last
                vol24 = fnum(m.get("volume_24h_fp"))
                out.append({
                    "fuente": "Kalshi", "id": "ks-" + m.get("ticker", ""),
                    "evento": e.get("title", ""), "pregunta": m.get("title", ""),
                    "opcion": m.get("yes_sub_title") or "Sí", "multi": len(ms) > 1,
                    "prob": p, "cambio24h": (last - fnum(prev)) if prev not in (None, "") and vol24 > 0 else None,
                    # Kalshi: 1 contrato = 1 $ nominal; volumen en contratos * precio aprox.
                    "vol24h": vol24 * max(p, 0.01), "vol_total": fnum(m.get("volume_fp")) * max(p, 0.01),
                    "evento_vol24h": ev24 * max(p, 0.01),
                    "cierre": m.get("close_time"), "creado": m.get("open_time"),
                    "tags": [e.get("category", "")], "slug": e.get("event_ticker", ""),
                    "descripcion": (m.get("rules_primary") or "")[:600],
                    "nota": nota_resolucion(e.get("title", ""), (m.get("rules_primary") or "") + " " + (m.get("rules_secondary") or "")),
                })
        cursor = b.get("cursor"); pages += 1
        if not cursor: break
    return out

# ---------------------------------------------------------------- Clasificación
TEMAS = {
    "latam": r"\b(?:brazil|brasil|lula|bolsonaro|mexic|sheinbaum|argentin|milei|colombia|petro|chile|kast|peru|perú|venezuela|maduro|machado|ecuador|noboa|bolivia|paraguay|uruguay|el salvador|bukele|honduras|guatemala|costa rica|panam|cuba|dominican|puerto rico|latin america|latam|libertadores|sudamericana|liga mx|caracas|bogot|santiago|buenos aires|lima|quito|peso mexicano|bovespa|mxn|brl)",
    "economia": r"\b(fed|fomc|interest rate|rate cut|rate hike|inflation|cpi|recession|gdp|unemployment|powell|warsh|treasury|tariff|s&p|nasdaq|oil|gold|dollar)\b",
    "cripto": r"\b(bitcoin|btc|ethereum|eth|solana|sol|xrp|crypto|dogecoin|doge|stablecoin|microstrategy|coinbase)\b",
    "futbol": r"\b(premier league|la ?liga|champions league|uefa|real madrid|barcelona|atl[eé]tico|messi|ronaldo|copa|liga mx|libertadores|fifa|world cup|mundial|serie a|bundesliga|ligue 1|soccer|football club|fc )\b",
    "deportes": r"\b(nba|nfl|mlb|nhl|super bowl|ufc|f1|formula 1|tennis|boxing|mma|olympic)\b",
    "politica_eeuu": r"\b(trump|biden|vance|newsom|harris|senate|congress|house|supreme court|governor|republican|democrat|white house|midterm)\b",
    "mundo": r"\b(ukraine|russia|putin|zelensky|israel|gaza|iran|china|taiwan|ceasefire|nato|pope|venezuela|election|president|prime minister|chancellor|regime)\b",
}
NOMBRE_TEMA = {"latam": "América Latina", "economia": "Economía y Fed", "cripto": "Cripto",
               "futbol": "Fútbol", "deportes": "Otros deportes", "politica_eeuu": "Política EE. UU.",
               "mundo": "Política mundial", "otros": "Actualidad"}

def temas(m):
    txt = " ".join([m["evento"], m["pregunta"], " ".join(m["tags"])]).lower().replace("new mexico", "nuevo-mx")
    ts = [k for k, rx in TEMAS.items() if re.search(rx, txt)]
    if "futbol" in ts and re.search(r"cricket|rugby|hockey|basketball|baloncesto|tennis|golf|darts|handball|volleyball|esports", txt):
        ts.remove("futbol")
    return ts or ["otros"]

# ---------------------------------------------------------------- Traducción básica (sin IA)
MESES = {"january": "enero", "february": "febrero", "march": "marzo", "april": "abril", "may": "mayo",
         "june": "junio", "july": "julio", "august": "agosto", "september": "septiembre",
         "october": "octubre", "november": "noviembre", "december": "diciembre",
         "jan": "enero", "feb": "febrero", "mar": "marzo", "apr": "abril", "jun": "junio", "jul": "julio",
         "aug": "agosto", "sep": "septiembre", "oct": "octubre", "nov": "noviembre", "dec": "diciembre"}
PATRONES = [
    (r"^(\d{4}) (.+?) Presidential election winner\?( \(Party\))?$", r"Elecciones presidenciales de \2 \1: ¿quién gana?\3"),
    (r"^(.+?) out as President of (.+?)\?$", r"¿Dejará \1 la presidencia de \2?"),
    (r"^(.+?) Champion$", r"\1: campeón"),
    (r"^What price will (.+?) hit (in|on)? ?(.+?)\?$", r"¿Qué precio tocará \1 (\3)?"),
    (r"^(.+?) above ___ on (.+?)\?$", r"¿\1 por encima de ___ el \2?"),
    (r"^Highest temperature in (.+?) on (.+?)\?$", r"Temperatura máxima en \1 el \2"),
    (r"^(.+?) leader (at )?end of (\d{4})\?$", r"¿Quién liderará \1 a final de \3?"),
    (r"^Fed [Dd]ecision in (.+?)\?$", r"Decisión de la Fed en \1"),
    (r"^Fed funds rate at end of (\d{4})$", r"Tipo de la Fed a final de \1"),
    (r"^(.+?) by\.\.\.\?$", r"¿\1 antes de…?"),
    (r"^Will (.+?) by ___ ?\?$", r"¿\1 antes de ___?"),
    (r"^Will (.+?) win (the )?(.+?)\?$", r"¿Ganará \1 \3?"),
    (r"^Will the Fed (decrease|cut) interest rates by (.+?) after the (.+?) meeting\?$", r"¿Bajará la Fed los tipos \2 tras la reunión de \3?"),
    (r"^Will the Fed (increase|raise|hike) interest rates by (.+?) after the (.+?) meeting\?$", r"¿Subirá la Fed los tipos \2 tras la reunión de \3?"),
    (r"^No change in Fed interest rates after (the )?(.+?) meeting\?$", r"¿Mantendrá la Fed los tipos tras la reunión de \2?"),
    (r"^Will (.+?) be (.+?)\?$", r"¿Será \1 \2?"),
    (r"^Will (.+?) reach (.+?)\?$", r"¿Alcanzará \1 \2?"),
    (r"^Will (.+?) hit (.+?)\?$", r"¿Tocará \1 \2?"),
    (r"^Will (.+?) dip to (.+?)\?$", r"¿Caerá \1 hasta \2?"),
    (r"^Will (.+?) happen (.+?)\?$", r"¿Ocurrirá \1 \2?"),
    (r"^(.+?) vs\.? (.+?)$", r"\1 contra \2"),
]
PALABRAS = [(r"\bby end of\b", "antes de fin de"), (r"\bbefore\b", "antes de"), (r"\bin\b", "en"),
            (r"\bby\b", "antes de"), (r"\bpresidential election\b", "elecciones presidenciales"),
            (r"\belection\b", "elecciones"), (r"\bthe\b ", ""), (r"\bor more\b", "o más"),
            (r"\bor less\b", "o menos"), (r"\babove\b", "por encima de"), (r"\bbelow\b", "por debajo de"),
            (r"\bbps\b", "p.b."), (r"\bdecrease\b", "bajada"), (r"\bincrease\b", "subida"),
            (r"\bNo change\b", "Sin cambios"), (r"\bYes\b", "Sí"), (r"\(Party\)", "(partido)"), (r"\bMexico\b", "México"), (r"\bBrazil\b", "Brasil"), (r"\bPeru\b", "Perú"), (r"\bPanama\b", "Panamá"), (r"^Before\b", "Antes de")]

def traducir(t):
    if not t: return t
    s = t.strip()
    for rx, rep in PATRONES:
        if re.match(rx, s, flags=re.I):
            s = re.sub(rx, rep, s, flags=re.I); break
    for rx, rep in PALABRAS:
        s = re.sub(rx, rep, s, flags=re.I)
    for en, es in MESES.items():
        s = re.sub(r"\b" + en + r" (\d{1,2}), (\d{4})\b", r"\1 de " + es + r" de \2", s, flags=re.I)
        s = re.sub(r"\b" + en + r" (\d{1,2})(-\d{1,2})?\b", r"\1\2 de " + es, s, flags=re.I)
        s = re.sub(r"\b" + en + r"\b", es, s, flags=re.I)
    s = re.sub(r"(\d),(\d{3})\b", r"\1.\2", s)
    s = re.sub(r"\bon (\d)", r"el \1", s)
    return s

# ---------------------------------------------------------------- Capa IA opcional
def ia_disponible():
    return bool(os.getenv("OPENAI_API_KEY") or os.getenv("XAI_API_KEY"))

def ia_resumen(items):
    """Si hay clave (OPENAI_API_KEY o XAI_API_KEY), traduce y explica en español neutro.
    Solo usa los datos del mercado: prohibido añadir noticias no aportadas."""
    if not ia_disponible() or not items: return {}
    if os.getenv("XAI_API_KEY"):
        url, key, model = "https://api.x.ai/v1/chat/completions", os.getenv("XAI_API_KEY"), os.getenv("IA_MODELO", "grok-3-mini")
    else:
        url, key, model = "https://api.openai.com/v1/chat/completions", os.getenv("OPENAI_API_KEY"), os.getenv("IA_MODELO", "gpt-4o-mini")
    datos = [{"id": m["id"], "evento": m["evento"], "pregunta": m["pregunta"], "opcion": m["opcion"],
              "prob": round(m["prob"] * 100, 1), "cambio24h_pp": None if m["cambio24h"] is None else round(m["cambio24h"] * 100, 1),
              "reglas": m["descripcion"][:400]} for m in items]
    prompt = ("Eres un analista que escribe en español neutro latinoamericano. Para cada mercado devuelve JSON "
              "{id: {titulo_es, explicacion}} donde titulo_es es la pregunta traducida y explicacion son 2 frases: qué se "
              "predice y cómo se resuelve según las reglas, y qué indica la probabilidad. NO inventes noticias ni causas del "
              "movimiento, NO recomiendes apostar ni operar, NO prometas ganancias.\n" + json.dumps(datos, ensure_ascii=False))
    try:
        r = requests.post(url, headers={"Authorization": f"Bearer {key}"}, timeout=120, json={
            "model": model, "messages": [{"role": "user", "content": prompt}],
            "response_format": {"type": "json_object"}})
        r.raise_for_status()
        return json.loads(r.json()["choices"][0]["message"]["content"])
    except Exception as e:
        print(f"[aviso] capa IA falló, uso plantillas: {e}", file=sys.stderr); return {}

# ---------------------------------------------------------------- Selección
def pct(p): return f"{p*100:.0f} %" if p >= 0.015 else "<2 %"
def pp(c):  return f"{'+' if c > 0 else ''}{c*100:.1f} p.p.".replace(".", ",", 1)
def usd(v):
    return f"{v/1e6:.1f} M$".replace(".", ",") if v >= 1e6 else (f"{v/1e3:.0f} mil $" if v >= 1e3 else f"{v:.0f} $")
def cierre_txt(s):
    d = pdate(s)
    if not d: return "sin fecha"
    dias = (d - NOW).total_seconds() / 86400
    f = d.strftime("%d/%m/%Y")
    return f"{f} (en {dias*24:.0f} h)" if dias < 2 else f"{f} (en {dias:.0f} días)"

def titulo_ok(m):
    """(título en español, ok). ok=False -> fallback con el título original entre comillas."""
    return titulo_mercado(m["evento"], m["pregunta"], m["opcion"], m["multi"], NOMBRE_TEMA[temas(m)[0]])

def titulo(m):
    return titulo_ok(m)[0]

RUIDO = r"\bO/U\b|spread|exact score|more markets|\bmap \d|\bgame \d|\(BO\d\)|counter-strike|dota|valorant|league of legends|tweets|temperature|handicap|total (points|goals)|both teams|set \d|moneyline|\b[1-4]Q\b|\b1H\b|first half"
# Mercados escalonados: umbrales de precio/cifra o fechas acumuladas ("antes de…"). Su opción "favorita"
# es siempre el umbral más fácil (p. ej. "Fed > 1 % en 2029: 97 %"), que no dice nada.
ESCALON_OPC = r"^\s*(above|below|over|under|more than|less than|at least|≥|≤|>|<|↑|↓)|\d.*(or (more|less|higher|lower|above|below))|^\$?[\d.,]+[kmb%]?\s*[-–]\s*\$?[\d.,]+"
ESCALON_EVT = r"by\.\.\.\?|through\.\.\.|\buntil\b|by ___|above ___|below ___|what price will|\bhit\b.*\?|how (many|much)|\bend of \d{4}\b.*(rate|price)|rate at end"
PARTIDO = r"\bvs\.?\b|\bv\.?\s|@"
CRIPTO_CORTO = r"(bitcoin|ethereum|solana|xrp|btc|eth).*(above|below|hit|price|up or down)"

def es_escalon(evento, opciones):
    if re.search(ESCALON_EVT, evento, re.I): return True
    return len(opciones) >= 3 and sum(bool(re.search(ESCALON_OPC, o, re.I)) for o in opciones) >= 0.6 * len(opciones)

def representante(ms):
    """Una línea por evento: la opción favorita, o en escalonados el umbral más disputado (más cerca del 50 %)."""
    if len(ms) > 1 and es_escalon(ms[0]["evento"], [m["opcion"] for m in ms]):
        cand = [m for m in ms if 0.03 <= m["prob"] <= 0.97] or ms
        r = dict(min(cand, key=lambda m: abs(m["prob"] - 0.5))); r["escalon"] = True; return r
    return max(ms, key=lambda m: m["prob"])

def seleccionar(ms):
    vivos = [m for m in ms if not re.search(RUIDO, m["evento"] + " " + m["opcion"], re.I) and 0.0 <= m["prob"] <= 1.0 and (pdate(m["cierre"]) or NOW + dt.timedelta(days=1)) > NOW]
    grupos = {}
    for m in vivos:
        grupos.setdefault((m["fuente"], m["evento"]), []).append(m)
    eventos = sorted((representante(g) for g in grupos.values()), key=lambda m: -m["evento_vol24h"])
    eventos = [m for m in eventos if 0.02 <= m["prob"] <= 0.995]
    usados = set()
    def tomar(lst, n):
        out = []
        for m in lst:
            k = (m["fuente"], m["evento"])
            if k in usados: continue
            usados.add(k); out.append(m)
            if len(out) >= n: break
        return out
    # Movimientos 24 h: sin partidos (se mueven porque se están jugando), sin escaleras de precio cripto
    # a pocos días (se mueven con el precio cada día) y como mucho 2 por tema.
    mov = [m for m in vivos if m["cambio24h"] is not None and m["vol24h"] >= MIN_VOL24
           and 0.04 <= m["prob"] <= 0.96 and abs(m["cambio24h"]) >= 0.05
           and NOW + dt.timedelta(hours=12) < (pdate(m["cierre"]) or NOW + dt.timedelta(days=9)) < NOW + dt.timedelta(days=730)
           and not re.search(r"temperature|weather|tweets?|mentions?|say ", m["evento"], re.I)
           and not re.search(PARTIDO, m["evento"], re.I)
           and not (re.search(CRIPTO_CORTO, m["evento"], re.I) and (pdate(m["cierre"]) or NOW) < NOW + dt.timedelta(days=10))]
    mov = sorted(mov, key=lambda m: -abs(m["cambio24h"]))
    lejos = NOW + dt.timedelta(days=730)
    por_tema, movs_ok, bases = {}, [], set()
    for m in mov:
        base = re.sub(r"\s*\([^)]*\)\s*$", "", m["evento"]).strip().lower()
        if base in bases: continue
        bases.add(base)
        t = temas(m)[0]
        if por_tema.get(t, 0) >= 2: continue
        por_tema[t] = por_tema.get(t, 0) + 1; movs_ok.append(m)
    movs = tomar(movs_ok, 8)
    # Por tema (sin horizontes de más de 2 años: no aportan nada hoy)
    tema = {}
    MIN_TEMA = {"latam": MIN_VOL_LATAM, "economia": 1000, "cripto": 1000, "futbol": 1000, "politica": 5000}
    for t in ["economia", "cripto", "futbol", "politica", "latam"]:
        claves = ("politica_eeuu", "mundo") if t == "politica" else (t,)
        sel = [m for m in eventos if any(k in temas(m) for k in claves) and m["evento_vol24h"] >= MIN_TEMA[t]
               and (pdate(m["cierre"]) or NOW) < lejos]
        if t == "politica":  # evitar repetir lo que ya sale en economía / cripto / latam
            sel = [m for m in sel if not set(temas(m)) & {"economia", "cripto", "latam"}]
        if t != "futbol":
            sel = [m for m in sel if not re.search(PARTIDO, m["evento"], re.I)]
        if t == "cripto":
            sel = [m for m in sel if (pdate(m["cierre"]) or lejos) > NOW + dt.timedelta(days=2)]
            cuenta, filtrado = {}, []
            for m in sel:
                a = (re.search(r"bitcoin|ethereum|solana|xrp|doge|btc|eth", m["evento"], re.I) or re.search(r".+", m["evento"])).group(0).lower()
                if cuenta.get(a, 0) >= 2: continue
                cuenta[a] = cuenta.get(a, 0) + 1; filtrado.append(m)
            sel = filtrado
        tema[t] = tomar(sel, {"cripto": 4, "latam": 4}.get(t, 6))
    # Cierran en 72 h
    pronto = [m for m in eventos if (d := pdate(m["cierre"])) and NOW < d < NOW + dt.timedelta(days=3)
              and m["evento_vol24h"] >= 20000 and 0.05 <= m["prob"] <= 0.95]
    def limita(lst, rx, n):  # como mucho n elementos que cumplan rx
        out, c = [], 0
        for m in lst:
            if re.search(rx, m["evento"], re.I):
                if c >= n: continue
                c += 1
            out.append(m)
        return out
    pronto = sorted(pronto, key=lambda m: -m["evento_vol24h"])
    pronto = tomar(limita(limita(pronto, CRIPTO_CORTO, 1), PARTIDO, 2), 6)
    # Nuevos (últimas 72 h) con algo de volumen
    # (sin partidos ni escaleras cripto diarias: se crean solas cada día y no son noticia)
    nuevos = [m for m in eventos if (pdate(m["creado"]) or NOW - dt.timedelta(days=99)) > NOW - dt.timedelta(days=3)
              and m["evento_vol24h"] >= 5000 and not re.search(PARTIDO, m["evento"], re.I)
              and not re.search(CRIPTO_CORTO, m["evento"], re.I)]
    nuevos = tomar(sorted(nuevos, key=lambda m: -m["evento_vol24h"]), 6)
    # Lo que más dinero mueve y no ha salido ya en otra sección
    top_vol = tomar([m for m in eventos if (pdate(m["cierre"]) or NOW) < lejos and 0.03 <= m["prob"] <= 0.97], 10)
    return {"top_volumen": top_vol, "movimientos": movs, "nuevos": nuevos, "cierran_pronto": pronto, "temas": tema}

def explicar(m, ia):
    if m["id"] in ia and isinstance(ia[m["id"]], dict):
        return ia[m["id"]].get("titulo_es") or titulo(m), ia[m["id"]].get("explicacion", "")
    t = titulo(m)
    txt = (f"El mercado asigna un {pct(m['prob'])} de probabilidad a «{opcion_es(m['opcion']).strip('«»')}»"
           if m["multi"] else f"El mercado asigna un {pct(m['prob'])} de probabilidad a que sí ocurra")
    if m["cambio24h"] is not None and abs(m["cambio24h"]) >= 0.005:
        txt += f" ({pp(m['cambio24h'])} en 24 h)"
    v = m['evento_vol24h'] if m['multi'] else m['vol24h']
    txt += f". Volumen 24 h: {usd(v)}. Cierre: {cierre_txt(m['cierre'])}."
    if m.get("escalon"): txt += " Es un mercado escalonado: mostramos el umbral más disputado."
    if v < 1000: txt += " Ojo: poco volumen, la probabilidad es menos fiable."
    if m.get("nota"): txt += " " + m["nota"]
    return t, txt

# ---------------------------------------------------------------- Salidas
def md_item(m, ia):
    t, e = explicar(m, ia)
    ok = titulo_ok(m)[1]
    orig = "" if not ok or t.strip("¿?") == m["pregunta"].strip("¿?") else f"\n  _Título original: {m['pregunta'] if not m['multi'] else m['evento'] + ' / ' + m['opcion']}_"
    return f"- **{t}** — **{pct(m['prob'])}** · {m['fuente']}\n  {e}{orig}"

def construir_md(sel, ia, stats):
    L = [f"# Señal Previa · Los mercados de predicción, explicados en español", f"**{HOY.strftime('%d/%m/%Y')}** · datos públicos de Polymarket y Kalshi leídos a las {NOW.strftime('%H:%M')} UTC",
         "", f"> {DISCLAIMER}", "",
         "**Cómo leerlo:** un precio de 0,62 $ por la opción «Sí» equivale a una probabilidad implícita del 62 %. "
         "No es una predicción nuestra: es lo que descuentan quienes participan en esos mercados.", ""]
    def sec(tit, lst, vacio="Hoy no hay más mercados destacados en este tema (los principales pueden salir arriba, en «Lo que más se mueve»).", opcional=False):
        if opcional and not lst: return
        L.append(f"## {tit}"); L.extend([md_item(m, ia) for m in lst] or [vacio]); L.append("")
    sec("🔥 Lo que más se mueve en 24 h", sel["movimientos"], "Sin movimientos de más de 5 puntos con volumen relevante.")
    sec("🏦 Economía, Fed y bancos centrales", sel["temas"]["economia"])
    sec("₿ Cripto", sel["temas"]["cripto"])
    sec("⚽ Fútbol", sel["temas"]["futbol"])
    sec("🌍 Política mundial", sel["temas"]["politica"])
    sec("🌎 América Latina", sel["temas"]["latam"], opcional=True)  # solo con volumen real
    sec("📊 Otros mercados con más volumen (24 h)", sel["top_volumen"])
    sec("🆕 Mercados nuevos (últimas 72 h)", sel["nuevos"], opcional=True)
    sec("⏳ Cierran en las próximas 72 h", sel["cierran_pronto"])
    L += ["---", f"Mercados analizados: {stats['pm']} de Polymarket y {stats['ks']} de Kalshi. "
          f"Textos: {'IA (' + stats['ia'] + ')' if stats['ia'] else 'plantillas automáticas en español; los títulos que no se pueden traducir con seguridad se muestran en su idioma original entre comillas'}.",
          "Fuentes: API pública Gamma de Polymarket y API pública de mercados de Kalshi. Sin enlaces de afiliado.", "",
          f"_{DISCLAIMER}_"]
    return "\n".join(L)

def md_a_html(md):
    out, en_lista = [], False
    for line in md.split("\n"):
        esc = html.escape(line)
        esc = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", esc)
        esc = re.sub(r"_(.+?)_$", r"<em>\1</em>", esc)
        if line.startswith("- "):
            if not en_lista: out.append("<ul>"); en_lista = True
            out.append(f"<li>{esc[2:]}"); continue
        if line.startswith("  ") and en_lista:
            out.append(f"<br><span class='det'>{esc.strip()}</span>"); continue
        if en_lista: out.append("</ul>"); en_lista = False
        if line.startswith("# "): out.append(f"<h1>{esc[2:]}</h1>")
        elif line.startswith("## "): out.append(f"<h2>{esc[3:]}</h2>")
        elif line.startswith("> "): out.append(f"<p class='aviso'>{esc[5:]}</p>")
        elif line == "---": out.append("<hr>")
        elif line.strip(): out.append(f"<p>{esc}</p>")
    if en_lista: out.append("</ul>")
    return "\n".join(out)

def archivo_html():
    """Enlaces a los últimos informes publicados (para la página de 'hoy')."""
    fechas = sorted((f.stem for f in (SITE / "informes").glob("20??-??-??.html")), reverse=True)[:30]
    if len(fechas) < 2: return ""
    items = "".join(f'<li><a href="{f}.html">{f[8:10]}/{f[5:7]}/{f[:4]}</a></li>' for f in fechas)
    return f"<h2>Informes anteriores</h2><ul class='archivo'>{items}</ul>"

def pagina_informe(cuerpo, archivo=""):
    return f"""<!doctype html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Mercados de predicción {HOY.strftime('%d/%m/%Y')}: probabilidades explicadas en español · Señal Previa</title>
<meta name="description" content="Informe del {HOY.strftime('%d/%m/%Y')}: qué probabilidades dan hoy los mercados de predicción a la Fed, cripto, fútbol y política, explicadas en español.">
<link rel="stylesheet" href="../estilo.css"></head><body><main class="informe">{cuerpo}
{archivo}<p><a href="https://t.me/senalprevia" rel="noopener">📲 Recíbelo cada mañana en Telegram: t.me/senalprevia</a></p>
<p><a href="../index.html">← Volver a Señal Previa</a></p></main>
<script data-goatcounter="https://senalprevia.goatcounter.com/count" async src="//gc.zgo.at/count.js"></script></body></html>"""

def telegram(sel, ia):
    L = [f"📡 SEÑAL PREVIA · {HOY.strftime('%d/%m')}", "Los mercados de predicción, explicados en español: lo que descuentan hoy.", ""]
    def bloque(tit, lst, n):
        if not lst: return
        L.append(tit)
        for m in lst[:n]:
            t, _ = explicar(m, ia)
            mv = f" ({pp(m['cambio24h'])})" if m["cambio24h"] is not None and abs(m["cambio24h"]) >= 0.01 else ""
            nota = " (según el reconocimiento de la ONU)" if "ONU" in (m.get("nota") or "") else (" (poder de hecho)" if m.get("nota") else "")
            L.append(f"• {t}: {pct(m['prob'])}{mv}{nota}")
        L.append("")
    bloque("🔥 Mayores movimientos 24 h", sel["movimientos"], 3)
    bloque("🏦 Fed y economía", sel["temas"]["economia"], 2)
    bloque("₿ Cripto", sel["temas"]["cripto"], 2)
    bloque("⚽ Fútbol", sel["temas"]["futbol"], 2)
    bloque("🌍 Política mundial", sel["temas"]["politica"], 2)
    bloque("🌎 América Latina", sel["temas"]["latam"], 2)
    bloque("⏳ Se decide en 72 h", sel["cierran_pronto"], 2)
    L += ["Informe completo: https://senal-previa.github.io/informes/",
          "📲 Compártelo: https://t.me/senalprevia", "",
          "ℹ️ Solo información. No es asesoramiento financiero ni invitación a apostar. No disponible para residentes en España."]
    return "\n".join(L)

def muestra_landing(sel, ia):
    items = (sel["movimientos"][:2] + sel["temas"]["economia"][:1] + sel["temas"]["cripto"][:1]
             + sel["temas"]["futbol"][:1] + sel["temas"]["politica"][:1] + sel["temas"]["latam"][:1] + sel["movimientos"][2:4])
    items = [m for m in items if titulo_ok(m)[1]] or items  # en la landing, preferir títulos traducidos
    vistos, tarjetas = set(), []
    for m in items:
        if m["id"] in vistos or (m["evento_vol24h"] if m["multi"] else m["vol24h"]) < 1000: continue
        vistos.add(m["id"]); t, e = explicar(m, ia)
        mv = ""
        if m["cambio24h"] is not None and abs(m["cambio24h"]) >= 0.005:
            mv = f"<span class='mov {'up' if m['cambio24h'] > 0 else 'down'}'>{pp(m['cambio24h'])} 24 h</span>"
        tema = NOMBRE_TEMA[temas(m)[0]]
        tarjetas.append(f"""<article class="card"><div class="card-top"><span class="tag">{html.escape(tema)}</span>{mv}</div>
<h3>{html.escape(t)}</h3><div class="prob"><div class="bar"><span style="width:{max(2, m['prob']*100):.0f}%"></span></div><b>{pct(m['prob'])}</b></div>
<p>{html.escape(e)}</p><small>{m['fuente']} · datos públicos</small></article>""")
    return "\n".join(tarjetas[:6])

def main():
    pm, ks = fetch_polymarket(), fetch_kalshi()
    print(f"Polymarket: {len(pm)} mercados · Kalshi: {len(ks)} mercados")
    if not pm and not ks: sys.exit("No se pudo leer ninguna fuente.")
    todos = pm + ks
    (DATA / "snapshots" / f"{HOY}.json").write_text(json.dumps(
        [{k: m[k] for k in ("fuente", "id", "evento", "pregunta", "opcion", "prob", "vol24h", "cierre")} for m in todos],
        ensure_ascii=False))
    sel = seleccionar(todos)
    unicos = {m["id"]: m for grupo in [sel["top_volumen"], sel["movimientos"], sel["nuevos"], sel["cierran_pronto"]] + list(sel["temas"].values()) for m in grupo}
    ia = ia_resumen(list(unicos.values()))
    stats = {"pm": len(pm), "ks": len(ks), "ia": ("activa" if ia else "")}
    md = construir_md(sel, ia, stats)
    (REPORTS / f"{HOY}.md").write_text(md)
    cuerpo = md_a_html(md)
    (REPORTS / f"{HOY}.html").write_text(pagina_informe(cuerpo))
    (SITE / "informes" / f"{HOY}.html").write_text(pagina_informe(cuerpo))
    (SITE / "informes" / "index.html").write_text(pagina_informe(cuerpo, archivo_html()))
    fallbacks = sorted({m["evento"] for m in unicos.values() if not titulo_ok(m)[1]})
    (REPORTS / f"{HOY}_sin_traducir.txt").write_text("\n".join(fallbacks))
    print(f"Títulos sin traducción por reglas (fallback limpio): {len(fallbacks)} de {len(unicos)}")
    tg = telegram(sel, ia); (REPORTS / f"{HOY}_telegram.txt").write_text(tg)
    plantilla = (BASE / "plantillas" / "landing.html").read_text()
    (SITE / "index.html").write_text(plantilla.replace("{{MUESTRA}}", muestra_landing(sel, ia))
                                     .replace("{{FECHA}}", HOY.strftime("%d/%m/%Y")))
    print(f"OK: informes/{HOY}.md, .html, _telegram.txt y site/index.html")

if __name__ == "__main__":
    main()
