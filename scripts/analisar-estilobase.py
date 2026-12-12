#!/usr/bin/env python3
"""Analiza EstiloBase.html y decide qué secciones son compartidas y cuáles
son específicas del wizard público.

Para cada sección de CSS extrae las clases que define y busca esas clases en:
  - cara pública:  Index.html
  - cara admin:    Admin.html + EstiloApp + AppCore + Componentes + Vista*

Incluye los strings del JS (donde se genera markup), así que detecta también
clases montadas en runtime.
"""
import re
from pathlib import Path

SRC = Path(__file__).resolve().parent.parent / "src"

ADMIN_ARCHIVOS = ["Admin.html", "EstiloApp.html", "AppCore.html",
                  "Componentes.html", "VistaAgenda.html", "VistaClientes.html",
                  "VistaCatalogo.html", "VistaReportes.html", "VistaConfig.html"]
PUBLICO_ARCHIVOS = ["Index.html"]


def leer(nombre):
    p = SRC / nombre
    return p.read_text(encoding="utf-8") if p.exists() else ""


def puntos_en(texto):
    """Todas las `.clase` mencionadas (para selectores dentro de strings)."""
    return set(re.findall(r"\.([a-zA-Z][a-zA-Z0-9_-]*)", texto))


def bloques_en_css(texto):
    """Clases 'bloque' de un CSS: la PRIMERA clase de cada selector.

    Importante para no confundir `.paso-punto.activo` (bloque: paso-punto)
    con el `.activo` genérico que el panel usa en `.nav-item.activo`.
    """
    t = re.sub(r"/\*.*?\*/", " ", texto, flags=re.S)
    bloques = set()
    for m in re.finditer(r"([^{}]+)\{", t):
        selector = m.group(1).strip()
        if selector.startswith("@"):
            continue  # @media / @keyframes: sus reglas internas se ven solas
        cm = re.search(r"\.([a-zA-Z][a-zA-Z0-9_-]*)", selector)
        if cm:
            bloques.add(cm.group(1))
    return bloques


def clases_usadas(texto):
    """Clases que un archivo HTML/JS usa.

    Ojo: no basta con buscar `.foo`, porque en el markup aparecen sin punto
    (`class="foo"`) y en el JS hay accesos a propiedades (`datos.foo`) que
    serían falsos positivos.
    """
    encontradas = set()

    # class="a b c"  (también dentro de strings de JS que generan markup)
    for m in re.finditer(r"""class\s*=\s*["']([^"']*)["']""", texto):
        encontradas.update(m.group(1).split())

    # classList.add('foo') / remove / toggle / contains
    for m in re.finditer(r"""classList\.\w+\(\s*['"]([^'"]+)['"]""", texto):
        encontradas.update(m.group(1).split())

    # className = 'foo bar'
    for m in re.finditer(r"""className\s*=\s*['"]([^'"]*)['"]""", texto):
        encontradas.update(m.group(1).split())

    # querySelector('.foo .bar') / getElementById no aplica
    for m in re.finditer(r"""querySelector(?:All)?\(\s*['"]([^'"]+)['"]""", texto):
        encontradas.update(puntos_en(m.group(1)))

    # .foo dentro de selectores CSS embebidos en strings (template de charts)
    for m in re.finditer(r"""['"]([.#][a-zA-Z][\w-]*)""", texto):
        encontradas.update(puntos_en(m.group(1)))

    return encontradas


# --------------------------------------------------------------------------
# Secciones de EstiloBase por sus banners de comentario
# --------------------------------------------------------------------------
base = leer("EstiloBase.html")
lineas = base.split("\n")

banners = []
for i, ln in enumerate(lineas):
    m = re.match(r"\s*/\* -{5,}\s*(.+?)\s*-+\s*\*/", ln)
    if m:
        banners.append((i, m.group(1)))

secciones = []
for idx, (pos, titulo) in enumerate(banners):
    fin = banners[idx + 1][0] if idx + 1 < len(banners) else len(lineas)
    cuerpo = "\n".join(lineas[pos:fin])
    secciones.append((titulo, pos + 1, fin, bloques_en_css(cuerpo)))

texto_admin = "\n".join(leer(a) for a in ADMIN_ARCHIVOS)
texto_publico = "\n".join(leer(a) for a in PUBLICO_ARCHIVOS)
clases_admin = clases_usadas(texto_admin)
clases_publico = clases_usadas(texto_publico)

print(f"{'SECCIÓN':44} {'lín':>11}  {'admin':>6} {'público':>8}  veredicto")
print("-" * 96)

solo_publico = []
for titulo, a, b, clases in secciones:
    en_admin = bool(clases & clases_admin)
    en_publico = bool(clases & clases_publico)
    if en_admin and en_publico:
        veredicto = "COMPARTIDO"
    elif en_publico:
        veredicto = "-> EstiloReserva"
        solo_publico.append((titulo, a, b))
    elif en_admin:
        veredicto = "sólo admin"
    else:
        veredicto = "¿sin uso?"
    print(f"{titulo[:44]:44} {a:>5}-{b:<5}  {str(en_admin):>6} {str(en_publico):>8}  {veredicto}")

print()
print("Secciones que se mueven a EstiloReserva.html:")
for titulo, a, b in solo_publico:
    print(f"  {a}-{b}  {titulo}")
