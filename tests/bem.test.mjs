import { test } from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';

/**
 * Modificadores BEM (DESIGN.md §9).
 *
 * DESIGN.md exige `.tarjeta-reserva--cancelada`, pero el código convivía con
 * dos convenciones: modificadores con guion simple (`.btn-primario`) y con
 * `--` (`.pill--ok`). Este test impide que la versión vieja vuelva a entrar.
 *
 * Sólo cubre los 10 modificadores REALES de bloque. `.campo-fecha`,
 * `.campo-tel`, `.cargando-linea` y `.sidebar-abierta` son bloques hermanos
 * o un estado de `body`, no modificadores, y por eso quedan fuera.
 */

const SRC = path.resolve(import.meta.dirname, '../src');

const VIEJOS = [
  'badge-pendiente', 'badge-confirmada', 'badge-completada', 'badge-cancelada',
  'btn-primario', 'btn-secundario', 'btn-peligro',
  'btn-texto', 'btn-whatsapp', 'btn-bloque',
];

const NUEVOS = VIEJOS.map((t) => t.replace(/-/, '--'));

const archivos = fs.readdirSync(SRC).filter((f) => /\.(html|js)$/.test(f));

// Límites de palabra: `mi-btn-primario` no cuenta como el modificador.
const patron = (t) => new RegExp(`(?<![\\w-])${t}(?![\\w-])`);

test('ningún modificador con guion simple queda en src/', () => {
  for (const f of archivos) {
    const txt = fs.readFileSync(path.join(SRC, f), 'utf8');
    for (const v of VIEJOS) {
      const n = (txt.match(patron(v)) || []).length;
      assert.equal(n, 0, `.${v} aún aparece ${n} vez/veces en ${f}`);
    }
  }
});

test('EstiloBase define los modificadores con --', () => {
  const css = fs.readFileSync(path.join(SRC, 'EstiloBase.html'), 'utf8');
  for (const n of NUEVOS) {
    assert.match(css, patron(n), `EstiloBase.html no define .${n}`);
  }
});

test('el markup usa los modificadores con --', () => {
  // Si el CSS se renombra pero el markup no, el botón pierde su estilo en
  // silencio. Ambos lados tienen que viajar juntos.
  //
  // Un modificador cuenta como usado si está literalmente, o si su bloque se
  // arma por concatenación (`'badge--' + r.estado`). Lo segundo es válido
  // siempre que viaje el prefijo con `--`; es justo lo que el test de abajo
  // vigila.
  const markup = archivos
    .filter((f) => !f.startsWith('Estilo'))
    .map((f) => fs.readFileSync(path.join(SRC, f), 'utf8'))
    .join('\n');
  for (const n of NUEVOS) {
    const bloque = n.split('--')[0];
    // `'badge--' + r.estado` cierra el string justo después del prefijo.
    const concat = new RegExp(`${bloque}--['"]`);
    assert.ok(
      patron(n).test(markup) || concat.test(markup),
      `ningún markup usa .${n} ni concatena '${bloque}--'`,
    );
  }
});

test('ninguna clase se arma por concatenación con guion simple', () => {
  // El caso que se escapa al replace literal: `class="badge badge-' + estado`
  // arma `badge-pendiente` en runtime y el CSS ya no lo define. El token
  // completo nunca aparece en el archivo, así que hay que mirar el atributo:
  // si un string de `class` cierra en guion simple justo antes del `+`, la
  // clase que produce lleva un solo guion.
  //
  // No basta con buscar `'badge-'`: el prefijo va pegado al resto del
  // atributo (`badge badge-'`), separado por un espacio. Y hay que exigir
  // que el guion final NO esté precedido por otro, o el backtrack sobre
  // `badge--'` da un falso positivo.
  const cierraEnGuion = /class="[^"]*(?<!-)-'\s*\+|class='[^']*(?<!-)-'\s*\+/;
  const fallos = [];
  for (const f of archivos.filter((x) => !x.startsWith('Estilo'))) {
    const lineas = fs
      .readFileSync(path.join(SRC, f), 'utf8')
      .split('\n');
    lineas.forEach((l, i) => {
      if (cierraEnGuion.test(l)) fallos.push(`${f}:${i + 1} ${l.trim()}`);
    });
  }
  assert.deepEqual(fallos, [], `clase armada con guion simple:\n${fallos.join('\n')}`);
});
