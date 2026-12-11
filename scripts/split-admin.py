#!/usr/bin/env python3
"""Trocea src/Admin.html (monolítico) en shell + módulos, siguiendo DESIGN.md.

Cortes por rangos de línea 100% verificados contra el archivo original.
Aborta si algún corte parte una función (aserción de frontera).
"""
import sys
from pathlib import Path

SRC = Path(__file__).resolve().parent.parent / "src"
ADMIN = SRC / "Admin.html"

lineas = ADMIN.read_text(encoding="utf-8").split("\n")  # 0-based


def l(n):  # 1-based -> línea
    return lineas[n - 1]


def rango(a, b):
    """Rango inclusivo 1-based -> texto (sin cambio)."""
    return "\n".join(lineas[a - 1:b])


def frontera_ok(n):
    """La primera línea de código real hacia atrás debe cerrar un bloque.

    Salta líneas en blanco y comentarios (los banners de sección viven justo
    antes del bloque que abren, así que no cuentan como "código").
    """
    i = n - 1
    while i >= 1:
        t = l(i).strip()
        if t == "" or t.startswith("//"):
            i -= 1
            continue
        return t == "}" or t == "};" or t.endswith("}")
    return False


# --------------------------------------------------------------------------
# Rangos verificados a mano contra el archivo (ver conversación de diseño)
# --------------------------------------------------------------------------
#  8  <style>   9-16 :root (scriptlets -> se queda en el shell)
#  17 en blanco 18-1515 resto del CSS
#  1516 </style> 1517-1524 metas/iconos  1525 </head>  1526 <body>
#  1960 <script> 1961-1963 vars con scriptlets  1965+ resto del JS
#  4691 </script>
CORTE_CABECERA = 1961          # primeras 3 vars con <?!= ... ?> se quedan
CORTE_ETIQUETA = 1965          # arranque real del JS portable
FIN_JS = 4690

CHUNKS = {
    # archivo              -> [(desde, hasta), ...]
    "AppCore.html":        [(1965, 2404), (3764, 3901), (4442, 4690)],
    "VistaAgenda.html":    [(2405, 2719)],
    "VistaClientes.html":  [(2720, 2923)],
    "Componentes.html":    [(3033, 3133)],
    "VistaCatalogo.html":  [(2924, 3032), (3134, 3760)],
    "VistaReportes.html":  [(3902, 4168)],
    "VistaConfig.html":    [(4169, 4441)],
}

# Banner que había quedado huérfano en 3761 (decía REPORTES pero precedía a
# utilidades de fecha). Los reportes arrancan en 3902.
BANNER_HUERFANO = (3761, 3763)
BANNER_REPORTES = """    // ------------------------------------------------------------------
    // REPORTES
    // ------------------------------------------------------------------
"""
BANNER_FECHA = """    // ------------------------------------------------------------------
    // UTILIDADES DE FECHA (dd/mm/aaaa)
    // ------------------------------------------------------------------
"""

TITULOS = {
    "AppCore.html": "APP CORE — estado, sesión, ruteo, fechas, sondeo y utilidades.",
    "VistaAgenda.html": "VISTA AGENDA — reservas del día, filtros y acciones.",
    "VistaClientes.html": "VISTA CLIENTES — listado, ficha y fidelidad.",
    "Componentes.html": "COMPONENTES — modal de confirmación compartido.",
    "VistaCatalogo.html": "VISTA CATÁLOGO — servicios, especialistas, horarios y días.",
    "VistaReportes.html": "VISTA REPORTES — reportes por período y dashboard.",
    "VistaConfig.html": "VISTA CONFIGURACIÓN — datos del negocio y pagos.",
}


def validar():
    """Ningún corte puede partir una función ni perder contenido."""
    errores = []

    # 1) fronteras
    for archivo, trozos in CHUNKS.items():
        for i, (a, b) in enumerate(trozos):
            if i == 0 and archivo == "AppCore.html":
                continue  # el primer arranque del archivo es 1965 (verificado)
            if not frontera_ok(a):
                errores.append(f"{archivo}: corte en {a} parte un bloque "
                              f"(anterior: {l(a - 1)!r})")

    # 2) cobertura: todos los chunks juntos == 1965..4690 sin3761..3763
    cubiertos = []
    for trozos in CHUNKS.values():
        cubiertos.extend(trozos)
    cubiertos.sort()
    esperado = [(CORTE_ETIQUETA, FIN_JS)]
    # quitar el trozo3761-3763 (banner huérfano) de la cobertura esperada
    faltantes = []
    cursor = CORTE_ETIQUETA
    for a, b in cubiertos:
        if a > cursor:
            faltantes.append((cursor, a - 1))
        cursor = max(cursor, b + 1)
    if cursor <= FIN_JS:
        faltantes.append((cursor, FIN_JS))

    huecos = [h for h in faltantes if h != BANNER_HUERFANO]
    if huecos:
        errores.append(f"rangos sin cubrir: {huecos}")
    if faltantes.count(BANNER_HUERFANO) != 1:
        errores.append(f"el banner huérfano no coincide: {faltantes}")

    # 3) solapamientos
    for i in range(1, len(cubiertos)):
        if cubiertos[i][0] <= cubiertos[i - 1][1]:
            errores.append(f"solapamiento {cubiertos[i - 1]} / {cubiertos[i]}")

    return errores


def main():
    errores = validar()
    if errores:
        print("ABORTADO — fronteras inválidas:")
        for e in errores:
            print("  -", e)
        sys.exit(1)

    # ---- EstiloApp: CSS del panel (sin el :root con scriptlets) ----
    css = rango(18, 1515)
    (SRC / "EstiloApp.html").write_text(
        "<style>\n"
        "  /* ==========================================================================\n"
        "     ESTILo DEL PANEL — Studio Manicura\n"
        "     Se apoya en EstiloBase.html (tokens, botones, campos, tarjetas) y agrega\n"
        "     el shell del admin: login, sidebar, KPIs, tablas y editores de catálogo.\n"
        "     ========================================================================== */\n"
        + css + "\n</style>\n",
        encoding="utf-8")

    # ---- Módulos JS ----
    for archivo, trozos in CHUNKS.items():
        partes = []
        for a, b in trozos:
            if archivo == "VistaReportes.html" and a == 3902:
                partes.append(BANNER_REPORTES + "\n")
            if archivo == "AppCore.html" and a == 3764:
                partes.append(BANNER_FECHA + "\n")
            partes.append(rango(a, b))
        cuerpo = "\n\n".join(partes)
        texto = (
            "<script>\n"
            f"  /* ==========================================================================\n"
            f"     {TITULOS[archivo]}\n"
            f"     Separado de Admin.html según DESIGN.md. Alcance global a propósito:\n"
            f"     Apps Script concatena los includes en la misma página.\n"
            f"     ========================================================================== */\n"
            + cuerpo + "\n</script>\n"
        )
        (SRC / archivo).write_text(texto, encoding="utf-8")

    # ---- Shell Admin.html ----
    cab = rango(1, 7)                    # doctype .. include EstiloBase
    root = rango(8, 16)                  # <style> + :root con scriptlets
    metas = rango(1517, 1525)            # theme-color, iconos y </head>
    cuerpo = rango(1526, 1959)           # <body> ... </dialog>
    vars_cfg = rango(CORTE_CABECERA, CORTE_ETIQUETA - 1)

    includes_js = "\n".join(
        f"  <?!= include('{a[:-5]}'); ?>"
        for a in ["AppCore.html", "Componentes.html", "VistaAgenda.html",
                  "VistaClientes.html", "VistaCatalogo.html",
                  "VistaReportes.html", "VistaConfig.html"]
    )

    shell = (
        cab + "\n"
        + root + "\n"
        + "  </style>\n"
        + "  <?!= include('EstiloApp'); ?>\n"
        + metas + "\n"
        + cuerpo + "\n"
        + "  <script>\n"
        + vars_cfg.rstrip("\n") + "\n"
        + "  </script>\n"
        + includes_js + "\n"
        + "</body>\n"
        + "</html>\n"
    )
    ADMIN.write_text(shell, encoding="utf-8")

    print("OK — módulos escritos:")
    for f in sorted(SRC.glob("*.html")):
        print(f"  {f.name:24} {sum(1 for _ in f.open(encoding='utf-8')):5} líneas")


if __name__ == "__main__":
    main()
