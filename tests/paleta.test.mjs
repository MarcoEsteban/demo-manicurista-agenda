import { test } from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';

/**
 * Paleta unificada (DESIGN.md §5).
 *
 * Fuente única de verdad: CONFIG_DEFAULT en Codigo.js. Este test garantiza
 * que no aparezcan hex sueltos ni valores de marca contradichos.
 */

const SRC = path.resolve(import.meta.dirname, '../src');
const leer = (f) => fs.readFileSync(path.join(SRC, f), 'utf8');

const HEX = /#[0-9A-Fa-f]{3,8}\b/g;

const todos = fs.readdirSync(SRC).filter((f) => /\.(html|js)$/.test(f));

// Archivos que PUEDEN llevar literales hex:
//  - EstiloBase.html: define los tokens.
//  - Codigo.js:        CONFIG_DEFAULT + colores de demo (sembrarDemo).
//  - Admin/Index:      fallbacks <?= cfg.x || '…' ?> que deben replicar
//                      CONFIG_DEFAULT (se testea aparte).
//  - VistaConfig:      canvas 2D, que exige un literal (no acepta var()).
const PERMITIDOS = new Set([
  'EstiloBase.html', 'Codigo.js', 'Admin.html', 'Index.html', 'VistaConfig.html',
]);

// Archivos que se insertan con include() y por lo tanto no evalúan scriptlets.
const INCLUIDOS = todos.filter((f) =>
  !['Admin.html', 'Index.html', 'Codigo.js', 'appsscript.json'].includes(f));

test('ningún módulo de src/ trae hex sueltos (sólo EstiloBase define tokens)', () => {
  const infractores = [];
  for (const f of todos) {
    if (PERMITIDOS.has(f)) continue;
    const hex = leer(f).match(HEX);
    if (hex) infractores.push(`${f}: ${hex.join(', ')}`);
  }
  assert.deepEqual(infractores, [],
    'Hex fuera de EstiloBase.html — usa var(--token) en su lugar:\n' +
    infractores.join('\n'));
});

test('EstiloBase define todos los tokens de la paleta', () => {
  const base = leer('EstiloBase.html');
  const requeridos = [
    '--color-primario', '--color-primario-hondo',
    '--color-secundario', '--color-secundario-texto',
    '--color-acento',
    '--color-texto', '--color-texto-suave',
    '--color-fondo', '--color-fondo-panel', '--color-fondo-tenue',
    '--color-borde', '--color-blanco',
    '--color-exito', '--color-alerta', '--color-peligro',
    '--color-whatsapp',
    '--color-exito-fondo', '--color-alerta-fondo', '--color-peligro-fondo',
    '--sombra-suave', '--sombra-media', '--sombra-flotante',
    '--radio', '--radio-chico',
  ];
  const faltan = requeridos.filter((t) => !base.includes(t + ':'));
  assert.deepEqual(faltan, [], `Tokens faltantes en EstiloBase :root: ${faltan.join(', ')}`);
});

test('CONFIG_DEFAULT usa los valores canónicos de DESIGN.md', () => {
  const js = leer('Codigo.js');
  const esperado = {
    color_primario: '#4A1F3D',
    color_secundario: '#C9A227',
    color_acento: '#F4D6E4',
    color_texto: '#1A1A1A',
  };
  for (const [clave, valor] of Object.entries(esperado)) {
    assert.match(js, new RegExp(`${clave}:\\s*'${valor}'`),
      `CONFIG_DEFAULT.${clave} debe ser ${valor} (DESIGN.md §5)`);
  }
});

test('los fallbacks de Admin.html e Index.html replican CONFIG_DEFAULT', () => {
  const esperado = {
    color_primario: '#4A1F3D',
    color_secundario: '#C9A227',
    color_acento: '#F4D6E4',
    color_texto: '#1A1A1A',
  };
  for (const archivo of ['Admin.html', 'Index.html']) {
    const html = leer(archivo);
    for (const [clave, valor] of Object.entries(esperado)) {
      assert.ok(
        html.includes(`cfg.${clave} || '${valor}'`),
        `${archivo}: el fallback de ${clave} debe ser ${valor}`);
    }
  }
});

test('las sombras se derivan del ciruela, no de un gris/verde ajeno', () => {
  const base = leer('EstiloBase.html');
  assert.match(base, /--sombra-suave:.*rgba\(74,\s*31,\s*61/);
  assert.match(base, /--sombra-media:.*rgba\(74,\s*31,\s*61/);
  assert.match(base, /--sombra-flotante:.*rgba\(74,\s*31,\s*61/);

  // Nada de los verdes heredados de demo-lavanderia-ropa.
  for (const f of todos) {
    const txt = leer(f);
    assert.ok(!/rgba\(27,\s*67,\s*50/.test(txt), `${f}: sombra verde de lavandería`);
    assert.ok(!/rgba\(16,\s*42,\s*32/.test(txt), `${f}: sombra verde de lavandería`);
    assert.ok(!/#B08947\b/.test(txt), `${f}: dorado de lavandería (#B08947)`);
  }
});

test('el texto del body no depende de un color configurable', () => {
  // La planilla puede tener guardado un color_texto ilegible (la demo vieja
  // tenía #FFFFFF). El body debe usar un token fijo, nunca el configurable.
  const base = leer('EstiloBase.html');
  const bloqueBody = base.match(/html, body \{[\s\S]*?\}/);
  assert.ok(bloqueBody, 'no encontré el bloque html, body');
  assert.match(bloqueBody[0], /color: var\(--color-texto-fijo\)/,
    'body debe usar --color-texto-fijo, no el configurable --color-texto');
  assert.match(base, /--color-texto-fijo: #1A1A1A/);
});

test('ningún archivo incluido lleva scriptlets de Apps Script', () => {
  // include() sólo resuelve <?= ?> en los shells (Admin/Index). Los módulos
  // que se insertan con include() NO los evalúan: un <? acá es un bug silencioso.
  const malos = INCLUIDOS.filter((f) => /<\?/.test(leer(f)));
  assert.deepEqual(malos, [],
    `Scriptlets en archivos incluidos (no se evalúan): ${malos.join(', ')}`);
});
