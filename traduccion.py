# -*- coding: utf-8 -*-
"""Traducción por reglas (sin IA) de títulos de mercados de predicción al español.
Principio: o se traduce entero, o NO se mezcla: se deja el título original entre comillas
con una etiqueta de categoría en español (fallback)."""
import re

MESES = {"january": "enero", "february": "febrero", "march": "marzo", "april": "abril", "may": "mayo",
         "june": "junio", "july": "julio", "august": "agosto", "september": "septiembre",
         "october": "octubre", "november": "noviembre", "december": "diciembre",
         "jan": "enero", "feb": "febrero", "mar": "marzo", "apr": "abril", "jun": "junio", "jul": "julio",
         "aug": "agosto", "sep": "septiembre", "sept": "septiembre", "oct": "octubre", "nov": "noviembre", "dec": "diciembre"}
MES_RX = "|".join(sorted(MESES, key=len, reverse=True))

PAISES = {"US": "EE. UU.", "U.S.": "EE. UU.", "USA": "EE. UU.", "United States": "EE. UU.", "UK": "Reino Unido",
          "Mexico": "México", "Brazil": "Brasil", "Peru": "Perú", "Panama": "Panamá", "France": "Francia",
          "Germany": "Alemania", "Spain": "España", "Italy": "Italia", "Japan": "Japón", "Russia": "Rusia",
          "Ukraine": "Ucrania", "China": "China", "Iran": "Irán", "Israel": "Israel", "Turkey": "Turquía",
          "Canada": "Canadá", "South Korea": "Corea del Sur", "North Korea": "Corea del Norte",
          "Netherlands": "Países Bajos", "Poland": "Polonia", "Hungary": "Hungría", "Venezuela": "Venezuela",
          "Colombia": "Colombia", "Chile": "Chile", "Argentina": "Argentina", "Ecuador": "Ecuador",
          "Greenland": "Groenlandia", "Taiwan": "Taiwán", "Portugal": "Portugal", "Australia": "Australia",
          "India": "India", "Denmark": "Dinamarca", "Sweden": "Suecia", "Norway": "Noruega", "Belgium": "Bélgica",
          "Czech Republic": "Chequia", "Romania": "Rumanía", "Philippines": "Filipinas", "Egypt": "Egipto",
          "Saudi Arabia": "Arabia Saudí", "Syria": "Siria", "Lebanon": "Líbano", "Gaza": "Gaza", "Cuba": "Cuba",
          "New York": "Nueva York", "London": "Londres", "Paris": "París"}
GENTILICIOS = {"French": "Francia", "German": "Alemania", "Brazilian": "Brasil", "Mexican": "México",
               "Colombian": "Colombia", "Chilean": "Chile", "Peruvian": "Perú", "Argentine": "Argentina",
               "Argentinian": "Argentina", "Israeli": "Israel", "Hungarian": "Hungría", "Portuguese": "Portugal",
               "Japanese": "Japón", "Canadian": "Canadá", "British": "Reino Unido", "UK": "Reino Unido",
               "US": "EE. UU.", "U.S.": "EE. UU.", "Spanish": "España", "Italian": "Italia", "Polish": "Polonia",
               "Dutch": "Países Bajos", "Australian": "Australia", "South Korean": "Corea del Sur",
               "Ecuadorian": "Ecuador", "Costa Rican": "Costa Rica", "Honduran": "Honduras", "Bolivian": "Bolivia",
               "Danish": "Dinamarca", "Swedish": "Suecia", "Norwegian": "Noruega", "Czech": "Chequia",
               "Romanian": "Rumanía", "Irish": "Irlanda", "Scottish": "Escocia", "Turkish": "Turquía",
               "Venezuelan": "Venezuela", "Ukrainian": "Ucrania", "Russian": "Rusia", "Taiwanese": "Taiwán"}
GENT_RX = "|".join(sorted(map(re.escape, GENTILICIOS), key=len, reverse=True))

# Palabras que delatan inglés si quedan en el texto final (en minúscula).
INGLES = set("""will the of by be win wins who what which when whether any before after end out and with for from to on at in is
are new next price leader election elections announce announces move default closure full average rental highest top least or
below above than more less year president presidential prime minister nominee winner champion party vote votes percent
approve approved pass passes release released launch launches announced become becomes leave office reach hit hits
dip close closes open opens higher lower over under between how many much does do did have has get gets make makes
say says said meet meets meeting rate rates cut cuts hike decrease increase change no yes game match series finals season
league cup world team player most fewest first last second third people person movie film song album best
not into up down off than this that these those there their his her its it as an""".split())
FUERTES = set("""will who what which when the of by before after win winner winners election elections presidential nominee
nomination price decision rate rates change next new champion highest average rental out announces announce how many much
markets map game set phase best picture leader leadership largest company companies default burst bubble closure full
end does did fall regime resolved valuation speaker house primary percent mayor governor senate secretary state
year years most top first last people more less above below opening weekend box office higher lower brackets
film actor actress cast season release date villain theme artist performing""".split())
NOMBRES_OK = ["New York", "New Mexico", "New Zealand", "New Orleans", "New England", "New Jersey", "New Hampshire",
              "Champions League", "Europa League", "Conference League", "Premier League", "League of Legends",
              "Saudi Pro League", "Nations League", "Super Bowl", "World Series", "Stanley Cup", "Ballon d'Or",
              "Wicked: For Good", "Real Madrid", "Manchester City", "Manchester United", "Golden State Warriors",
              "Trail Blazers", "Kennesaw State", "Ohio State", "Penn State", "Michigan State", "Arizona State",
              "Oklahoma State", "Iowa State", "San Diego State", "Boise State", "Florida State", "Millennium Prize"]
_TOK = re.compile(r"[A-Za-z][A-Za-z'\-]*")

def tiene_ingles(s):
    """True si quedan palabras en inglés en minúscula (los nombres propios con mayúscula se aceptan)."""
    for n in NOMBRES_OK:
        s = s.replace(n, "")
    for w in _TOK.findall(s):
        lw = w.lower()
        if lw in FUERTES: return True
        if w[0].islower() and (lw in INGLES or re.search(r"(tion|ing|ness|ment|ship|ed)$", lw) and lw not in ("red",)):
            return True
    return False

# ---------------------------------------------------------------- fechas y números
def num(s):
    """'95,000' -> '95.000' ; '3.70' -> '3,70'"""
    s = s.replace(",", "§").replace(".", ",").replace("§", ".")
    return s

def dinero(s):
    m = re.fullmatch(r"\$?\s?([\d.,]+)\s?([kKmMbB])?", s.strip())
    if not m: return None
    suf = {"k": " mil", "m": " M", "b": " mil M"}.get((m.group(2) or "").lower(), "")
    return f"{num(m.group(1))}{suf} $"

def fecha(s):
    """Traduce una expresión de fecha en inglés; None si no la reconoce."""
    s = s.strip().rstrip("?").strip()
    m = re.fullmatch(rf"({MES_RX})\.? (\d{{1,2}}),? (\d{{4}})", s, re.I)
    if m: return f"{int(m.group(2))} de {MESES[m.group(1).lower()]} de {m.group(3)}"
    m = re.fullmatch(rf"({MES_RX})\.? (\d{{1,2}})", s, re.I)
    if m: return f"{int(m.group(2))} de {MESES[m.group(1).lower()]}"
    m = re.fullmatch(rf"({MES_RX})\.? (\d{{1,2}}) ?- ?(\d{{1,2}}),?( \d{{4}})?", s, re.I)
    if m: return f"del {int(m.group(2))} al {int(m.group(3))} de {MESES[m.group(1).lower()]}" + (f" de {m.group(4).strip()}" if m.group(4) else "")
    m = re.fullmatch(rf"({MES_RX})\.? (\d{{1,2}}) ?- ?({MES_RX})\.? (\d{{1,2}}),?( \d{{4}})?", s, re.I)
    if m: return (f"del {int(m.group(2))} de {MESES[m.group(1).lower()]} al {int(m.group(4))} de {MESES[m.group(3).lower()]}"
                  + (f" de {m.group(5).strip()}" if m.group(5) else ""))
    m = re.fullmatch(rf"({MES_RX})\.?,? (\d{{4}})", s, re.I)
    if m: return f"{MESES[m.group(1).lower()]} de {m.group(2)}"
    m = re.fullmatch(rf"({MES_RX})", s, re.I)
    if m: return MESES[m.group(1).lower()]
    m = re.fullmatch(r"(\d{4})", s)
    if m: return s
    m = re.fullmatch(r"(?:the )?end of (\d{4})", s, re.I)
    if m: return f"final de {m.group(1)}"
    m = re.fullmatch(r"(?:the )?end of (?:the )?year", s, re.I)
    if m: return "final de año"
    m = re.fullmatch(rf"(?:the )?end of ({MES_RX})", s, re.I)
    if m: return f"final de {MESES[m.group(1).lower()]}"
    m = re.fullmatch(r"(Q[1-4]) (\d{4})", s)
    if m: return f"el {m.group(1)} de {m.group(2)}"
    m = re.fullmatch(r"(\d{1,2})/(\d{1,2})(?:/(\d{2,4}))?", s)
    if m: return s
    return None

def lugar(s):
    s = s.strip()
    return PAISES.get(s, s if not tiene_ingles(s) else None)

# ---------------------------------------------------------------- opciones (subtítulos)
def opcion(o):
    """Traduce la etiqueta de la opción. Devuelve texto (nombres propios se dejan tal cual)."""
    if not o: return o
    s = o.strip()
    low = s.lower()
    if low in ("yes", "sí"): return "Sí"
    if low == "no": return "No"
    if low in ("no change", "no change in rates"): return "sin cambios"
    if low in ("other", "others", "another person"): return "otro"
    if low in ("tie", "draw") or low.startswith("draw ("): return "empate"
    m = re.fullmatch(r"(\d+)\+? bps? (decrease|cut)", low)
    if m: return f"bajada de {m.group(1)}{'+' if '+' in s else ''} p.b."
    m = re.fullmatch(r"(\d+)\+? bps? (increase|hike)", low)
    if m: return f"subida de {m.group(1)}{'+' if '+' in s else ''} p.b."
    m = re.fullmatch(r"([↑↓]) ?\$?([\d.,]+[kKmM]?)", s)
    if m: return f"{m.group(1)} {dinero(m.group(2))}"
    m = re.fullmatch(r"(above|over|more than|higher than|>) ?(.+)", s, re.I)
    if m:
        v = valor(m.group(2)); 
        if v: return f"más de {v}"
    m = re.fullmatch(r"(below|under|less than|lower than|<) ?(.+)", s, re.I)
    if m:
        v = valor(m.group(2))
        if v: return f"menos de {v}"
    m = re.fullmatch(r"(.+?) or (above|more|higher)", s, re.I)
    if m and valor(m.group(1)): return f"{valor(m.group(1))} o más"
    m = re.fullmatch(r"(.+?) or (below|less|lower)", s, re.I)
    if m and valor(m.group(1)): return f"{valor(m.group(1))} o menos"
    m = re.fullmatch(r"at least (.+)", s, re.I)
    if m and valor(m.group(1)): return f"al menos {valor(m.group(1))}"
    m = re.fullmatch(r"before (.+)", s, re.I)
    if m and fecha(m.group(1)): return f"antes del {fecha(m.group(1))}" if fecha(m.group(1))[0].isdigit() else f"antes de {fecha(m.group(1))}"
    m = re.fullmatch(r"(by|on) (.+)", s, re.I)
    if m and fecha(m.group(2)): return f"antes del {fecha(m.group(2))}"
    if fecha(s): return fecha(s)
    m = re.fullmatch(r"([\d.,]+) ?- ?([\d.,]+)(%| ?°F| ?°C)?", s)
    if m: return f"{num(m.group(1))}–{num(m.group(2))}{(m.group(3) or '').replace('%', ' %')}"
    v = valor(s)
    if v: return v
    m = re.fullmatch(r"([↑↓]) ?\$?([\d.,]+) ?([TB])", s)
    if m: return f"{m.group(1)} {num(m.group(2))} {'billones' if m.group(3) == 'T' else 'mil millones'} $"
    m = re.fullmatch(r"(.+?) as (.+)", s)
    if m and not tiene_ingles(m.group(1)) and not tiene_ingles(m.group(2)): return f"{m.group(1)} como {m.group(2)}"
    m = re.fullmatch(r"(.+?) \((-?[\d.]+)\)", s)
    if m and not tiene_ingles(m.group(1)): return f"{m.group(1)} ({num(m.group(2))})"
    if not tiene_ingles(s): return s
    return f"«{s}»"

def valor(s):
    s = s.strip()
    m = re.fullmatch(r"(-?[\d.,]+) ?%", s)
    if m: return f"{num(m.group(1))} %"
    d = dinero(s) if "$" in s or re.fullmatch(r"[\d.,]+[kKmMbB]?", s) else None
    if d and "$" in s: return d
    if re.fullmatch(r"-?[\d.,]+[kKmM]?", s): return num(s)
    return None

# ---------------------------------------------------------------- títulos
def _sujeto(x):
    """Sujeto/objeto libre: válido solo si no queda inglés (nombres propios)."""
    x = x.strip()
    x = re.sub(r"^the ", "", x, flags=re.I)
    x = PAISES.get(x, x)
    return None if tiene_ingles(x) else x

def _cuando(p, d):
    f = fecha(d)
    if not f: return None
    if p in ("by", "before"): return f"antes del {f}" if f[0].isdigit() else f"antes de {f}"
    if p == "on": return f"el {f}"
    if p == "in": return f"en {f}"
    if p in ("during",): return f"durante {f}"
    return None

ELECCION = [  # (regex sobre el resto, plantilla)
    (rf"^(\d{{4}} )?({GENT_RX}) presidential election$", lambda m: f"las elecciones presidenciales de {GENTILICIOS[m.group(2)]}" + (f" de {m.group(1).strip()}" if m.group(1) else "")),
    (rf"^(\d{{4}} )?({GENT_RX}) parliamentary election$", lambda m: f"las elecciones legislativas de {GENTILICIOS[m.group(2)]}" + (f" de {m.group(1).strip()}" if m.group(1) else "")),
    (rf"^(\d{{4}} )?({GENT_RX}) general election$", lambda m: f"las elecciones generales de {GENTILICIOS[m.group(2)]}" + (f" de {m.group(1).strip()}" if m.group(1) else "")),
    (r"^(\d{4}) (US )?presidential election$", lambda m: f"las elecciones presidenciales de EE. UU. de {m.group(1)}"),
    (r"^(\d{4}) Republican presidential nomination$", lambda m: f"la candidatura republicana a la presidencia de {m.group(1)}"),
    (r"^(\d{4}) Democratic presidential nomination$", lambda m: f"la candidatura demócrata a la presidencia de {m.group(1)}"),
    (r"^(\d{4}) (.+?) Mayoral Election$", lambda m: (f"la alcaldía de {lugar(m.group(2))} ({m.group(1)})" if lugar(m.group(2)) else None)),
    (r"^(\d{4}) (NBA|NFL|NHL|MLB|WNBA) Finals$", lambda m: f"las finales de la {m.group(2)} de {m.group(1)}"),
    (r"^(\d{4}) (Super Bowl|World Series|Stanley Cup|Champions League|Europa League|World Cup|Copa América|Copa Libertadores|Ballon d'Or)$", lambda m: f"{m.group(2)} {m.group(1)}"),
    (r"^(Super Bowl|World Series|Stanley Cup|Champions League|UEFA Champions League|Europa League|La ?Liga|Premier League|Serie A|Bundesliga|Ligue 1|Copa Libertadores|Ballon d'Or)( \d{4}(-\d{2,4})?)?$", lambda m: f"{m.group(1)}{m.group(2) or ''}"),
]

def objeto_eleccion(x):
    x = re.sub(r"^the ", "", x.strip(), flags=re.I)
    for rx, fn in ELECCION:
        m = re.match(rx, x, re.I)
        if m:
            r = fn(m)
            if r: return r
    return None

def _limpia(s):
    s = re.sub(r"\s+", " ", s).strip()
    s = s.replace(" de el ", " del ").replace(" a el ", " al ")
    s = s.replace("¿¿", "¿").replace("??", "?")
    return s

def _T(fn):
    def w(m):
        try: return fn(m)
        except Exception: return None
    return w

BANCOS = {"fed": "la Fed", "ecb": "el BCE", "bank of japan": "el Banco de Japón", "boj": "el Banco de Japón",
          "bank of england": "el Banco de Inglaterra", "boe": "el Banco de Inglaterra", "bank of canada": "el Banco de Canadá",
          "banxico": "Banxico", "bank of mexico": "Banxico"}
BANCOS_RX = "|".join(sorted(map(re.escape, BANCOS), key=len, reverse=True))
CARGOS = {"president": "presidente", "prime minister": "primer ministro", "chancellor": "canciller", "leader": "líder",
          "ceo": "CEO", "secretary of state": "secretario de Estado", "mayor": "alcalde", "governor": "gobernador",
          "fed chair": "presidente de la Fed", "speaker of the house": "presidente de la Cámara de Representantes",
          "head coach": "entrenador", "coach": "entrenador", "manager": "entrenador", "pope": "papa",
          "secretary of defense": "secretario de Defensa", "attorney general": "fiscal general"}
CARGOS_RX = "|".join(sorted(map(re.escape, CARGOS), key=len, reverse=True))
COMPETICIONES = {"nba": "NBA", "nfl": "NFL", "pro football": "NFL", "pro basketball": "NBA", "nhl": "NHL", "mlb": "MLB",
                 "uefa champions league": "Champions League", "champions league": "Champions League",
                 "uefa europa league": "Europa League", "europa league": "Europa League", "premier league": "Premier League",
                 "epl": "Premier League", "la liga": "LaLiga", "laliga": "LaLiga", "serie a": "Serie A", "bundesliga": "Bundesliga",
                 "ligue 1": "Ligue 1", "mls": "MLS", "liga mx": "Liga MX", "copa libertadores": "Copa Libertadores",
                 "f1": "Fórmula 1", "formula 1": "Fórmula 1", "college football": "fútbol americano universitario",
                 "ncaa": "NCAA", "wnba": "WNBA", "world cup": "Mundial", "fifa world cup": "Mundial"}
COMP_RX = "|".join(sorted(map(re.escape, COMPETICIONES), key=len, reverse=True))
GLOSARIO = {
    "which ai companies default before 2028": "¿Qué empresas de IA entrarán en impago antes de 2028?",
    "ai bubble burst by...": "¿Cuándo estallará la burbuja de la IA?",
    "iran full airspace closure by...": "¿Cuándo cerrará Irán por completo su espacio aéreo?",
    "us announces end of iranian blockade by...": "¿Cuándo anunciará EE. UU. el fin del bloqueo a Irán?",
    "which countries will trump make new trade deals with before 2027": "¿Con qué países cerrará Trump nuevos acuerdos comerciales antes de 2027?",
    "which characters will appear in avengers: doomsday": "¿Qué personajes aparecerán en «Avengers: Doomsday»?",
    "which math problems will ai labs announce solving in 2026": "¿Qué problemas matemáticos anunciarán resolver los laboratorios de IA en 2026?",
    "when will any company achieve agi": "¿Cuándo anunciará alguna empresa haber logrado la IA general (AGI)?",
    "which country will be the next to send humans to the moon": "¿Qué país será el próximo en enviar personas a la Luna?",
    "p vs np proven equal or unequal by end of 2027": "¿Se demostrará P vs NP antes de final de 2027?",
    "when will p vs np be resolved": "¿Cuándo se resolverá P vs NP?",
    "will the filibuster be abolished": "¿Se abolirá el filibusterismo en el Senado de EE. UU.?",
    "will the federal minimum wage be raised": "¿Se subirá el salario mínimo federal de EE. UU.?",
    "anthropic announces a millennium prize solution by...": "¿Cuándo anunciará Anthropic la solución de un problema del Milenio?",
    "israel x iran ceasefire continues through...": "¿Hasta cuándo se mantendrá el alto el fuego entre Israel e Irán?",
    "us-iran effective ceasefire continues through...": "¿Hasta cuándo se mantendrá el alto el fuego entre EE. UU. e Irán?",
    "cuban regime falls by...": "¿Cuándo caerá el régimen cubano?",
    "which movie has biggest opening weekend in 2026": "¿Qué película tendrá el mayor estreno de taquilla de 2026?",
    "crude oil all time high by...": "¿Cuándo marcará el petróleo un máximo histórico?",
    '"avengers: doomsday" opening weekend box office': "Taquilla del primer fin de semana de «Avengers: Doomsday» en EE. UU.",
    '"avengers: doomsday" opening weekend box office (higher brackets)': "Taquilla del primer fin de semana de «Avengers: Doomsday» en EE. UU.",
    "will the u.s. invade cuba in 2026": "¿Invadirá EE. UU. Cuba en 2026?",
    "u.s. anti-cartel operation on foreign soil by...": "¿Cuándo hará EE. UU. una operación contra cárteles en suelo extranjero?",
    "next french presidential election: who will advance to the 2nd round": "Próximas elecciones presidenciales de Francia: ¿quién pasa a la segunda vuelta?",
}
REGLAS = [
    (r"^(" + BANCOS_RX + r") (?:[Dd]ecision in|Interest Rates:?) (.+?)\??$", _T(lambda m: f"Decisión de tipos de {BANCOS[m.group(1).lower()]} en {fecha(m.group(2))}" if fecha(m.group(2)) else None)),
    (r"^(.+?) average rental price in (.+?)\??$", _T(lambda m: f"Precio medio de alquiler de la GPU {m.group(1)} en {fecha(m.group(2))}" if fecha(m.group(2)) and re.fullmatch(r"[A-Z]+\d+\w*", m.group(1)) else None)),
    (r"^(.+?) out as (" + CARGOS_RX + r")(?: of (.+?))?(?: again)? by\.\.\.\?$", _T(lambda m: (f"¿Cuándo dejará {_sujeto(m.group(1))} de ser {CARGOS[m.group(2).lower()]}" + (f" de {lugar(m.group(3))}" if m.group(3) else "") + "?") if _sujeto(m.group(1)) and (not m.group(3) or lugar(m.group(3))) else None)),
    (r"^(.+?) out as (\S+) CEO(?: again)? by\.\.\.\?$", _T(lambda m: f"¿Cuándo dejará {_sujeto(m.group(1))} de ser CEO de {m.group(2)}?" if _sujeto(m.group(1)) else None)),
    (r"^(.+?) leadership change by\.\.\.\?$", _T(lambda m: f"¿Cuándo habrá cambio de liderazgo en {lugar(m.group(1))}?" if lugar(m.group(1)) else None)),
    (rf"^Will the ({GENT_RX}) regime fall (before|by|in) (.+?)\?$", _T(lambda m: f"¿Caerá el régimen de {GENTILICIOS[m.group(1)]} {_cuando(m.group(2), m.group(3))}?" if _cuando(m.group(2), m.group(3)) else None)),
    (r"^Largest Company (?:at )?end of (.+?)\??$", _T(lambda m: f"¿Empresa más valiosa del mundo a final de {fecha(m.group(1))}?" if fecha(m.group(1)) else None)),
    (r"^Who will be the next (" + CARGOS_RX + r")(?: of (.+?))?\?$", _T(lambda m: (f"¿Quién será el próximo {CARGOS[m.group(1).lower()]}" + (f" de {lugar(m.group(2))}" if m.group(2) else "") + "?") if (not m.group(2) or lugar(m.group(2))) else None)),
    (r"^Oscars (\d{4}): Best (Picture|Director|Actor|Actress) Winner$", _T(lambda m: f"Óscar {m.group(1)}: {dict(picture='mejor película', director='mejor dirección', actor='mejor actor', actress='mejor actriz')[m.group(2).lower()]}")),
    (r"^What will (.+?)(?:'s|’s) IPO valuation be\?$", _T(lambda m: f"¿Qué valoración tendrá {_sujeto(m.group(1))} al salir a bolsa?" if _sujeto(m.group(1)) else None)),
    (r"^Will (.+?)(?:'s|’s) valuation hit _+ by (.+?)\?$", _T(lambda m: f"¿Qué valoración alcanzará {_sujeto(m.group(1))} {_cuando('by', m.group(2))}?" if _sujeto(m.group(1)) and _cuando('by', m.group(2)) else None)),
    (r"^(" + COMP_RX + r"): (\d{4}(?:-\d{2,4})?) Champion$", _T(lambda m: f"{COMPETICIONES[m.group(1).lower()]}: campeón {m.group(2)}")),
    (r"^(?:(\d{4}(?:-\d{2,4})?) )?(" + COMP_RX + r") (?:Winner|Champion)( \d{4}(?:-\d{2,4})?)?\??$", _T(lambda m: f"{COMPETICIONES[m.group(2).lower()]}: campeón{' ' + m.group(1) if m.group(1) else (m.group(3) or '')}")),
    (r"^(" + COMP_RX + r"): League Phase Winner$", _T(lambda m: f"{COMPETICIONES[m.group(1).lower()]}: primero de la fase de liga")),
    (r"^(" + COMP_RX + r") Top Scorer( \d{4}(?:-\d{2,4})?)?$", _T(lambda m: f"{COMPETICIONES[m.group(1).lower()]}: máximo goleador{m.group(2) or ''}")),
    # --- Fed / economía
    (r"^Fed [Dd]ecision in (.+?)\??$", _T(lambda m: f"Decisión de la Fed en {fecha(m.group(1))}" if fecha(m.group(1)) else None)),
    (r"^Fed funds rate (?:at )?end of (\d{4})\??$", _T(lambda m: f"Tipo de interés de la Fed a final de {m.group(1)}")),
    (r"^How many Fed rate cuts in (\d{4})\??$", _T(lambda m: f"¿Cuántas bajadas de tipos hará la Fed en {m.group(1)}?")),
    (r"^Will the Fed (decrease|cut) interest rates by (\d+)\+? bps after the (.+?) meeting\?$",
     _T(lambda m: f"¿Bajará la Fed los tipos {m.group(2)} p.b. tras la reunión de {fecha(m.group(3).replace(' FOMC',''))}?" if fecha(m.group(3).replace(' FOMC','')) else None)),
    (r"^Will the Fed (increase|raise|hike) interest rates by (\d+)\+? bps after the (.+?) meeting\?$",
     _T(lambda m: f"¿Subirá la Fed los tipos {m.group(2)} p.b. tras la reunión de {fecha(m.group(3))}?" if fecha(m.group(3)) else None)),
    (r"^Will there be no change in Fed interest rates after the (.+?) meeting\?$",
     _T(lambda m: f"¿Mantendrá la Fed los tipos tras la reunión de {fecha(m.group(1))}?" if fecha(m.group(1)) else None)),
    (r"^(?:US )?(?:CPI|inflation) (?:in|for) (.+?)\??$", _T(lambda m: f"Inflación (IPC) de EE. UU. en {fecha(m.group(1))}" if fecha(m.group(1)) else None)),
    (r"^(?:US )?recession in (\d{4})\??$", _T(lambda m: f"¿Recesión en EE. UU. en {m.group(1)}?")),
    (r"^(?:US )?(?:real )?GDP growth in (.+?)\??$", _T(lambda m: f"Crecimiento del PIB de EE. UU. en {fecha(m.group(1))}" if fecha(m.group(1)) else None)),
    (r"^GDP growth in (.+?)\??$", _T(lambda m: f"Crecimiento del PIB en {fecha(m.group(1))}" if fecha(m.group(1)) else None)),
    # --- precios (cripto, materias primas)
    (r"^What price will (.+?) hit (in|on|during)? ?(.+?)\??$",
     _T(lambda m: f"¿Qué precio tocará {_sujeto(m.group(1))} {(_cuando(m.group(2), m.group(3)) if m.group(2) else fecha(m.group(3)))}?"
                if _sujeto(m.group(1)) and (_cuando(m.group(2), m.group(3)) if m.group(2) else fecha(m.group(3))) else None)),
    (r"^(.+?) (above|below) ___ on (.+?)\??$",
     _T(lambda m: f"¿{_sujeto(m.group(1))} {'por encima' if m.group(2)=='above' else 'por debajo'} de ___ el {fecha(m.group(3))}?" if _sujeto(m.group(1)) and fecha(m.group(3)) else None)),
    (r"^(.+?) price on (.+?)\??$",
     _T(lambda m: f"Precio de {_sujeto(m.group(1))} el {fecha(m.group(2))}" if _sujeto(m.group(1)) and fecha(m.group(2)) else None)),
    (r"^Will (?:the price of )?(.+?) be (above|below|over|under) (\$?[\d.,]+[kKmM]?) (on|by|in|at the end of) (.+?)\?$",
     _T(lambda m: f"¿Estará {_sujeto(m.group(1))} {'por encima' if m.group(2) in ('above','over') else 'por debajo'} de {valor(m.group(3)) or dinero(m.group(3))} {_cuando(m.group(4) if m.group(4)!='at the end of' else 'in', m.group(5))}?"
                if _sujeto(m.group(1)) and _cuando(m.group(4) if m.group(4)!='at the end of' else 'in', m.group(5)) else None)),
    (r"^Will (.+?) (reach|hit|dip to|fall to) (\$?[\d.,]+[kKmM]?) (by|in|on|before) (.+?)\?$",
     _T(lambda m: f"¿{'Llegará' if m.group(2) in ('reach','hit') else 'Caerá'} {_sujeto(m.group(1))} a {dinero(m.group(3))} {_cuando(m.group(4), m.group(5))}?"
                if _sujeto(m.group(1)) and _cuando(m.group(4), m.group(5)) else None)),
    (r"^Will (.+?) (reach|hit|dip to|fall to) (\$?[\d.,]+[kKmM]?) (.+?)\?$",
     _T(lambda m: f"¿{'Llegará' if m.group(2) in ('reach','hit') else 'Caerá'} {_sujeto(m.group(1))} a {dinero(m.group(3))} {fecha(m.group(4))}?"
                if _sujeto(m.group(1)) and fecha(m.group(4)) else None)),
    # --- política / elecciones
    (r"^(.+?) leader (?:at )?(?:the )?end of (\d{4})\??$",
     _T(lambda m: f"¿Quién liderará {lugar(m.group(1))} a final de {m.group(2)}?" if lugar(m.group(1)) else None)),
    (r"^Will (.+?) be the leader of (.+?) (?:at the )?end of (\d{4})\?$",
     _T(lambda m: f"¿Será {_sujeto(m.group(1))} quien lidere {lugar(m.group(2))} a final de {m.group(3)}?" if _sujeto(m.group(1)) and lugar(m.group(2)) else None)),
    (rf"^Next ({GENT_RX}) (Presidential|General|Parliamentary) Election\??$",
     _T(lambda m: f"Próximas elecciones {dict(presidential='presidenciales', general='generales', parliamentary='legislativas')[m.group(2).lower()]} de {GENTILICIOS[m.group(1)]}")),
    (rf"^({GENT_RX}) (Presidential|General|Parliamentary) Election( \d{{4}})?(?: Winner)?\??$",
     _T(lambda m: f"Elecciones {dict(presidential='presidenciales', general='generales', parliamentary='legislativas')[m.group(2).lower()]} de {GENTILICIOS[m.group(1)]}{(' ' + m.group(3).strip()) if m.group(3) else ''}: ¿quién gana?")),
    (r"^(\d{4}) (.+?) Presidential election winner\?( \(Party\))?$",
     _T(lambda m: f"Elecciones presidenciales de {lugar(m.group(2))} {m.group(1)}: ¿quién gana?{' (partido)' if m.group(3) else ''}" if lugar(m.group(2)) else None)),
    (r"^Presidential Election Winner (\d{4})$", _T(lambda m: f"Elecciones presidenciales de EE. UU. {m.group(1)}: ¿quién gana?")),
    (r"^Republican Presidential Nominee (\d{4})$", _T(lambda m: f"Candidato republicano a la presidencia de EE. UU. {m.group(1)}")),
    (r"^Democratic Presidential Nominee (\d{4})$", _T(lambda m: f"Candidato demócrata a la presidencia de EE. UU. {m.group(1)}")),
    (r"^(.+?) out as (President|Prime Minister|Chancellor|Leader) of (.+?)(?: (by|before|in) (.+?))?\?$",
     _T(lambda m: (f"¿Dejará {_sujeto(m.group(1))} de ser {dict(president='presidente', **{'prime minister': 'primer ministro'}, chancellor='canciller', leader='líder')[m.group(2).lower()]} de {lugar(m.group(3))}"
                   + (f" {_cuando(m.group(4), m.group(5))}" if m.group(4) else "") + "?") if _sujeto(m.group(1)) and lugar(m.group(3)) and (not m.group(4) or _cuando(m.group(4), m.group(5))) else None)),
    (r"^Who will (?:win|be elected) (.+?)\?$", _T(lambda m: f"¿Quién ganará {objeto_eleccion(m.group(1))}?" if objeto_eleccion(m.group(1)) else None)),
    (r"^Who will be the next (President|Prime Minister|Chancellor|Pope|Fed Chair) of (.+?)\?$",
     _T(lambda m: f"¿Quién será el próximo {dict(president='presidente', chancellor='canciller', pope='papa', **{'prime minister': 'primer ministro', 'fed chair': 'presidente de la Fed'})[m.group(1).lower()]} de {lugar(m.group(2))}?" if lugar(m.group(2)) else None)),
    (r"^Will (.+?) win (.+?)\?$",
     _T(lambda m: f"¿Ganará {_sujeto(m.group(1))} {objeto_eleccion(m.group(2))}?" if _sujeto(m.group(1)) and objeto_eleccion(m.group(2)) else None)),
    # --- deportes
    (r"^(.+?): (\d{4}(?:-\d{2,4})?) Champion$", _T(lambda m: f"{_sujeto(m.group(1))}: campeón {m.group(2)}" if _sujeto(m.group(1)) else None)),
    (r"^(\d{4}(?:-\d{2,4})?) (.+?) Champion\??$", _T(lambda m: f"{_sujeto(m.group(2))}: campeón {m.group(1)}" if _sujeto(m.group(2)) else None)),
    (r"^(.+?) Champion (\d{4}(?:-\d{2,4})?)\??$", _T(lambda m: f"{_sujeto(m.group(1))}: campeón {m.group(2)}" if _sujeto(m.group(1)) else None)),
    (r"^(.+?): League Phase Winner$", _T(lambda m: f"{_sujeto(m.group(1))}: primero de la fase de liga" if _sujeto(m.group(1)) else None)),
    (r"^(.+?) Top Scorer( \d{4}(?:-\d{2,4})?)?$", _T(lambda m: f"{_sujeto(m.group(1))}: máximo goleador{m.group(2) or ''}" if _sujeto(m.group(1)) else None)),
    (r"^(?:(.+?): )?(.+?) vs\.? (.+?)(?: \((?:BO\d)\))?$",
     _T(lambda m: ((f"{_sujeto(m.group(1))}: " if m.group(1) else "") + f"{m.group(2).strip()} contra {m.group(3).strip()}")
                if not tiene_ingles(m.group(2) + " " + m.group(3)) and (not m.group(1) or _sujeto(m.group(1))) else None)),
    # --- cultura / tecnología
    (r"^Highest grossing movie (?:in|of) (\d{4})\??$", _T(lambda m: f"¿Película más taquillera de {m.group(1)}?")),
    (r"^Time(?: Magazine)? Person of the Year (\d{4})\??$", _T(lambda m: f"Persona del Año de Time {m.group(1)}")),
    (r"^Will (.+?) be the top grossing movie of (\d{4})\?$", _T(lambda m: f"¿Será «{m.group(1)}» la película más taquillera de {m.group(2)}?")),
    (r"^Which company has (?:the )?best AI model end of (.+?)\??$", _T(lambda m: f"¿Qué empresa tendrá el mejor modelo de IA a final de {fecha(m.group(1))}?" if fecha(m.group(1)) else None)),
    (r"^Will (.+?) (announce|release|launch) (.+?) (by|before|in) (.+?)\?$",
     _T(lambda m: f"¿{dict(announce='Anunciará', release='Publicará', launch='Lanzará')[m.group(2)]} {_sujeto(m.group(1))} {_sujeto(m.group(3))} {_cuando(m.group(4), m.group(5))}?"
                if _sujeto(m.group(1)) and _sujeto(m.group(3)) and _cuando(m.group(4), m.group(5)) else None)),
    (r"^(.+?) (announces|releases|launches) (.+?) by\.\.\.\?$",
     _T(lambda m: f"¿Cuándo {dict(announces='anunciará', releases='publicará', launches='lanzará')[m.group(2)]} {_sujeto(m.group(1))} {_sujeto(m.group(3))}?" if _sujeto(m.group(1)) and _sujeto(m.group(3)) else None)),
    (r"^Will (.+?) launch a token by(?: \.\.\.| ___)? ?\?$", _T(lambda m: f"¿Cuándo lanzará {_sujeto(m.group(1))} su token?" if _sujeto(m.group(1)) else None)),
    (r"^Will (.+?) IPO (by|before|in) (.+?)\?$", _T(lambda m: f"¿Saldrá {_sujeto(m.group(1))} a bolsa {_cuando(m.group(2), m.group(3))}?" if _sujeto(m.group(1)) and _cuando(m.group(2), m.group(3)) else None)),
    (r"^(.+?) IPO by\.\.\.\?$", _T(lambda m: f"¿Cuándo saldrá {_sujeto(m.group(1))} a bolsa?" if _sujeto(m.group(1)) else None)),
    (r"^Will Satoshi move any Bitcoin(?: by\.\.\.| in (\d{4}))?\?$", _T(lambda m: "¿Moverá Satoshi algún bitcoin" + (f" en {m.group(1)}" if m.group(1) else "") + "?")),
    (r"^(.+?) ceasefire (?:by|before)\.\.\.\?$", _T(lambda m: f"¿Cuándo habrá alto el fuego entre {lugar(m.group(1)).replace(' x ', ' y ').replace('-', ' y ')}?" if lugar(m.group(1)) else None)),
    (r"^(.+?) x (.+?) ceasefire (?:by|before)\.\.\.\?$", _T(lambda m: f"¿Cuándo habrá alto el fuego entre {lugar(m.group(1))} y {lugar(m.group(2))}?" if lugar(m.group(1)) and lugar(m.group(2)) else None)),
]

def traducir_titulo(t):
    """Devuelve (texto_es, ok). ok=False si no se pudo traducir sin mezclar idiomas."""
    if not t: return t, True
    s = re.sub(r"\s+", " ", t.strip())
    g = GLOSARIO.get(s.lower().rstrip("?").replace("’", "'"))
    if g: return g, True
    for rx, fn in REGLAS:
        m = re.match(rx, s, re.I)
        if m:
            r = fn(m)
            if r and not tiene_ingles(r):
                return _limpia(r), True
    if not tiene_ingles(s):  # ya es neutro (nombres propios, cifras)
        return s, True
    return s, False

def titulo_mercado(evento, pregunta, opc, multi, categoria):
    """Título final en español. Fallback limpio: «Título original» (etiqueta de categoría)."""
    if multi:
        base, ok = traducir_titulo(evento)
        o = opcion(opc)
        if ok and "___" in base and re.fullmatch(r"[\d.,]+", o or ""):
            return base.replace("___", f"{o} $"), True
        if ok and re.search(r"(by|before|through)(\.\.\.| ?_+ ?)\?$", evento.strip()) and fecha(opc or ""):
            f = fecha(opc)
            pre = "hasta el" if "through" in evento else "antes del"
            return f"{base} — {pre} {f}" if f[0].isdigit() else f"{base} — antes de {f}", True
        if ok:
            return f"{base} — {o}", True
        # si la pregunta individual sí se traduce, mejor usarla
        q, okq = traducir_titulo(pregunta)
        if okq: return q, True
        return f"«{evento}» — {o} · mercado de {categoria} (título original en inglés)", False
    q, ok = traducir_titulo(pregunta)
    if ok: return q, True
    return f"«{pregunta}» · mercado de {categoria} (título original en inglés)", False
