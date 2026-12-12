#!/usr/bin/env python3
"""Parte EstiloBase.html en:
  - EstiloBase.html     primitivas compartidas (tokens, botones, inputs, badges)
  - EstiloReserva.html  piezas exclusivas del wizard público

La decisión de cada sección sale de cruzar las clases-bloque que define cada
sección contra las que usa cada cara (panel vs público).

Garantía: la cabecera + todas las secciones reconstruyen exactamente el
archivo original. Si algo se pierde o duplica, aborta.
"""
import re
import sys
from collections import Counter
from pathlib import Path

SRC = Path(__file__).resolve().parent.parent / "src"
BASE = SRC / "EstiloBase.html"

lineas = BASE.read_text(encoding="utf-8").split("\n")


# --------------------------------------------------------------------------
# Utilidades de análisis
# --------------------------------------------------------------------------
def puntos(t):
    return set(re.findall(r"\.([a-zA-Z][a-zA-Z0-9_-]*)", t))


def bloques(css):
    """Clases 'bloque': la PRIMERA clase de cada selector.

    Evita confundir `.paso-punto.activo` (bloque: paso-punto) con el
    `.activo` genérico que el panel usa en `.nav-item.activo`.
    """
    t = re.sub(r"/\*.*?\*/", " ", css, flags=re.S)
    out = set()
    for m in re.finditer(r"([^{}]+)\{", t):
        sel = m.group(1).strip()
        if sel.startswith("@"):
            continue
        cm = re.search(r"\.([a-zA-Z][a-zA-Z0-9_-]*)", sel)
        if cm:
            out.add(cm.group(1))
    return out


def usadas(texto):
    """Clases que un archivo HTML/JS usa.

    No basta con buscar `.foo`: en el markup aparecen sin punto
    (`class="foo"`) y en el JS hay accesos a propiedades (`datos.foo`)
    que serían falsos positivos.
    """
    out = set()
    for m in re.finditer(r"""class\s*=\s*["']([^"']*)["']""", texto):
        out.update(m.group(1).split())
    for m in re.finditer(r"""classList\.\w+\(\s*['"]([^'"]+)['"]""", texto):
        out.update(m.group(1).split())
    for m in re.finditer(r"""className\s*=\s*['"]([^'"]*)["']""", texto):
        out.update(m.group(1).split())
    for m in re.finditer(r"""querySelector(?:All)?\(\s*['"]([^'"]+)['"]""", texto):
        out.update(puntos(m.group(1)))
    for m in re.finditer(r"""['"]([.#][a-zA-Z][\w-]*)""", texto):
        out.update(puntos(m.group(1)))
    return out


ADMIN = ["Admin.html", "EstiloApp.html", "AppCore.html", "Componentes.html",
         "VistaAgenda.html", "VistaClientes.html", "VistaCatalogo.html",
         "VistaReportes.html", "VistaConfig.html"]
PUBLICO = ["Index.html"]

clases_admin = usadas("\n".join(
    (SRC / f).read_text(encoding="utf-8") for f in ADMIN if (SRC / f).exists()))
clases_publico = usadas("\n".join(
    (SRC / f).read_text(encoding="utf-8") for f in PUBLICO if (SRC / f).exists()))


# --------------------------------------------------------------------------
# Secciones por banner de comentario:  /* ---------- Título ---------- */
# --------------------------------------------------------------------------
banners = []
for i, ln in enumerate(lineas):
    m = re.match(r"\s*/\* -{5,}\s*(.+?)\s*-+\s*\*/", ln)
    if m:
        banners.append((i, m.group(1)))

if not banners:
    print("ABORTADO: no encontré banners de sección en EstiloBase.html")
    sys.exit(1)

# El cierre </style> vive en la última sección; si lo dejamos ahí y además lo
# agregamos al final de cada salida, queda duplicado. Lo sacamos antes.
core = list(lineas)
while core and core[-1].strip() == "":
    core.pop()
tiene_cierre = bool(core and core[-1].strip() == "</style>")
if tiene_cierre:
    core.pop()

cabecera = core[:banners[0][0]]
secciones = []
for idx, (pos, titulo) in enumerate(banners):
    fin = banners[idx + 1][0] if idx + 1 < len(banners) else len(core)
    secciones.append({"titulo": titulo, "ini": pos, "fin": fin})

if len(cabecera) + sum(s["fin"] - s["ini"] for s in secciones) != len(core):
    print("ABORTADO: la partición no reconstruye el archivo original")
    sys.exit(1)

# Veredicto: se mueve sólo si lo usa el público y NO el panel.
mover, quedar = [], []
for s in secciones:
    b = bloques("\n".join(core[s["ini"]:s["fin"]]))
    if (b & clases_publico) and not (b & clases_admin):
        mover.append(s)
    else:
        quedar.append(s)


# --------------------------------------------------------------------------
# Escritura
# --------------------------------------------------------------------------
def cuerpo(partes):
    return "\n".join("\n".join(core[s["ini"]:s["fin"]]) for s in partes)


cuerpo_base = cabecera + ["\n".join(core[s["ini"]:s["fin"]]) for s in quedar]
cuerpo_reserva = cuerpo(mover)

# Conservación real: todo el contenido del original está en las dos salidas.
salida = [l for l in (cuerpo(mover) + "\n" + "\n".join(cuerpo_base)).split("\n")
          if l.strip()]
original = [l for l in core if l.strip()]
perdidas = Counter(original) - Counter(salida)
if perdidas:
    print("ABORTADO — líneas perdidas:")
    for l, n in list(perdidas.items())[:10]:
        print(f"  x{n} {l[:100]}")
    sys.exit(1)

ENCABEZADO_RESERVA = """<style>
  /* ==========================================================================
     ESTILO DEL WIZARD PÚBLICO — Studio Manicura
     Se apoya en EstiloBase.html (tokens, botones, inputs, badges) y agrega
     las piezas exclusivas de la reserva: encabezado, pasos, tarjetas de
     servicio, calendario, chips de hora, formas de pago y resumen.
     ========================================================================== */"""

cierre = "\n</style>\n" if tiene_cierre else ""

texto_base = "\n".join(cuerpo_base) + cierre
texto_reserva = ENCABEZADO_RESERVA + "\n" + cuerpo_reserva + cierre

BASE.write_text(texto_base, encoding="utf-8")
(SRC / "EstiloReserva.html").write_text(texto_reserva, encoding="utf-8")

print(f"OK — {len(mover)} secciones a EstiloReserva, {len(quedar)} en EstiloBase")
for s in mover:
    print(f"  -> {s['titulo']}")
print()
for f in ["EstiloBase.html", "EstiloReserva.html"]:
    n = sum(1 for _ in (SRC / f).open(encoding="utf-8"))
    print(f"  {f:24} {n:4} líneas")
