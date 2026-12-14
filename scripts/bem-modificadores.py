#!/usr/bin/env python3
"""Unifica los modificadores de bloque a la convención BEM `bloque--mod`.

DESIGN.md §9 exige `.tarjeta-reserva--cancelada`, pero el código convivía
con dos convenciones: 15 modificadores con guion simple (`.btn-primario`,
`.badge-pendiente`) y 12 con `--` (`.pill--ok`, `.reserva--nueva`).

Sólo se tocan los 10 que son modificadores REALES de un bloque. Los otros
cinco que parecían (`.campo-fecha`, `.campo-tel`, `.cargando-linea`,
`.sidebar-abierta`, `.sidebar-overlay`) son bloques hermanos o un estado de
`body`, no modificadores: `.campo-fecha` ya es BEM porque tiene
`.campo-fecha__btn`.

Garantía: el número de apariciones se conserva exactamente. Si algo se
pierde o duplica, aborta.
"""
import re
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent

# antiguo -> nuevo (tokens completos, disjuntos entre sí)
MAPA = {
    'badge-pendiente': 'badge--pendiente',
    'badge-confirmada': 'badge--confirmada',
    'badge-completada': 'badge--completada',
    'badge-cancelada': 'badge--cancelada',
    'btn-primario': 'btn--primario',
    'btn-secundario': 'btn--secundario',
    'btn-peligro': 'btn--peligro',
    'btn-texto': 'btn--texto',
    'btn-whatsapp': 'btn--whatsapp',
    'btn-bloque': 'btn--bloque',
}

# Límites de palabra: no matchear dentro de un token más largo
# (evita romper si algún día aparece `mi-btn-primario`).
def patron(antiguo):
    return re.compile(r'(?<![\w-])' + re.escape(antiguo) + r'(?![\w-])')


def archivos_objetivo():
    out = []
    for pat in ('src/*.html', 'src/*.js', 'tests/*.mjs',
                'DESIGN.md', 'README.md'):
        out.extend(sorted(RAIZ.glob(pat)))
    return [p for p in out if p.is_file()]


def main():
    objetivos = archivos_objetivo()

    # --- 1. conteo antes ---
    antes = {}
    for viejo in MAPA:
        n = 0
        for p in objetivos:
            n += len(patron(viejo).findall(p.read_text(encoding='utf-8')))
        antes[viejo] = n

    total_antes = sum(antes.values())
    if total_antes == 0:
        print('ABORTADO: no encontré ningún modificador por renombrar.')
        sys.exit(1)

    print('=== conteo antes ===')
    for k, v in antes.items():
        print(f'  .{k:18} {v:>3}')
    print(f'  {"TOTAL":18} {total_antes:>3}')

    # --- 2. reemplazo ---
    cambios = []
    for p in objetivos:
        txt = p.read_text(encoding='utf-8')
        orig = txt
        for viejo, nuevo in MAPA.items():
            txt = patron(viejo).sub(nuevo, txt)
        if txt != orig:
            p.write_text(txt, encoding='utf-8')
            cambios.append(p)

    # --- 3. verificación de conservación ---
    despues_total = 0
    quedan_viejos = []
    for viejo in MAPA:
        n = 0
        for p in objetivos:
            txt = p.read_text(encoding='utf-8')
            n += len(patron(viejo).findall(txt))
            # si quedó uno viejo, es que no se reemplazó
        if n:
            quedan_viejos.append((viejo, n))

    nuevos_total = 0
    for nuevo in MAPA.values():
        for p in objetivos:
            nuevos_total += len(patron(nuevo).findall(
                p.read_text(encoding='utf-8')))

    print(f'\n=== después ===')
    print(f'  tokens viejos restantes: {quedan_viejos or "ninguno"}')
    print(f'  apariciones nuevas     : {nuevos_total}')
    print(f'  apariciones antes      : {total_antes}')

    if quedan_viejos:
        print('\nABORTADO — quedaron tokens viejos:')
        for v, n in quedan_viejos:
            print(f'  .{v}: {n}')
        sys.exit(1)

    if nuevos_total != total_antes:
        print(f'\nABORTADO — conservación rota: '
              f'{total_antes} antes != {nuevos_total} después')
        sys.exit(1)

    print(f'\nOK — {len(cambios)} archivo(s) actualizados, '
          f'{nuevos_total} apariciones conservadas.')
    for p in cambios:
        print(f'  {p.relative_to(RAIZ)}')


if __name__ == '__main__':
    main()
