#!/usr/bin/env node
/**
 * Valida la sintaxis de todos los <script> inline de src/*.html.
 *
 * Apps Script no da feedback de sintaxis hasta que alguien abre la página,
 * así que acá extraemos cada bloque y lo parseamos con vm.Script. Corre como
 * parte de `npm run check`.
 */
import { readFileSync, readdirSync } from 'node:fs';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';
import vm from 'node:vm';

const src = join(dirname(fileURLToPath(import.meta.url)), '..', 'src');
let fallidos = 0;
let bloques = 0;

for (const archivo of readdirSync(src).filter((f) => f.endsWith('.html')).sort()) {
  const html = readFileSync(join(src, archivo), 'utf8');
  const re = /<script(?![^>]*\bsrc=)[^>]*>([\s\S]*?)<\/script>/gi;
  let m;
  let indice = 0;

  while ((m = re.exec(html))) {
    indice += 1;
    bloques += 1;
    // Los scriptlets de Apps Script (<?= ... ?>, <? ... ?>) no son JS válido:
    // se neutralizan igual que en el runtime, que los resuelve antes.
    const codigo = m[1].replace(/<\?!=?[\s\S]*?\?>/g, 'null');
    if (!codigo.trim()) continue;
    try {
      new vm.Script(codigo, { filename: `${archivo}#bloque${indice}` });
    } catch (err) {
      fallidos += 1;
      console.error(`ERR ${archivo} bloque ${indice}: ${err.message}`);
    }
  }
}

if (fallidos) {
  console.error(`\nFALLARON ${fallidos} bloque(s) de ${bloques}.`);
  process.exit(1);
}
console.log(`scripts de HTML OK (${bloques} bloques en src/*.html)`);
