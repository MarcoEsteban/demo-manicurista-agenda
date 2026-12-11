# DESIGN.md — Studio Manicura (agenda de reservas)

Dirección visual: **A — Boutique editorial**. Este documento manda sobre
preferencias sueltas que aparezcan después. Si algo del código contradice
esto, se corrige el código.

---

## 1. Objetivo

Agenda de reservas para manicurista con cara pública (wizard de turnos) y
panel de administración, sobre Google Apps Script + Sheets, publicada como
demo.

- **Para quién**: clientas que reservan desde el celular (80% móvil) y la
  dueña del estudio que administra desde desktop.
- **Qué resuelve**: reserva en 4 pasos sin fricción, disponibilidad en vivo,
  y un panel legible de un vistazo (qué pasa hoy, qué falta cobrar).
- **Tono**: boutique de belleza premium — cálido, cuidado, editorial. Nunca
  clínico ni "template de dashboard genérico".

## 2. Stack

- **Google Apps Script + Sheets** (HtmlService, V8). Sin build, sin
  framework: el CSS/JS vive en `.html` servidos por `include()`.
- **Fraunces** (display) + **Inter** (UI) vía `@import` en `EstiloBase`.
- **Node + `node:test`** para tests de lógica pura (`npm test`) y
  `npm run check` (sintaxis de los `<script>` extraídos de los HTML).
- Sin dependencias de runtime: todo el estilo es CSS nativo con
  `color-mix()` y custom properties.

## 3. Arquitectura

### Regla anti-duplicación

Un estilo o componente se define **una sola vez**. Si `Index` y `Admin`
necesitan lo mismo, vive en `EstiloBase` o `Componentes`. Si dos vistas
repiten markup, se parametriza en `Componentes` con una función.

### Estructura objetivo de `src/`

Separación por módulo, calibrada sobre el patrón de `demo-lavanderia-ropa`
(shell delgada + includes), adaptada al dominio de turnos:

| Archivo | Responsabilidad | Líneas objetivo |
|---|---|---|
| `Admin.html` | Shell del panel: head, nav, login, `include()` de todo. **Sin CSS de componentes, sin lógica de negocio.** | ~180 |
| `Index.html` | Shell del wizard público: head, layout de pasos, `include()` de todo. | ~150 |
| `EstiloBase.html` | Tokens (`:root`), reset, tipografía, primitivas compartidas: botones, inputs, badges, modal base, focus-visible, utilidades. | ~500 |
| `EstiloApp.html` | Estilo del **panel**: shell, sidebar/nav, KPIs, tablas, editores de catálogo. | ~700 |
| `EstiloReserva.html` | Estilo del **wizard**: tarjetas de servicio, calendario, resumen, confirmación. | ~450 |
| `AppCore.html` | Núcleo compartido: estado global, `google.script.run` envuelto, router de rutas/pasos, formatters (fecha, hora, moneda), toasts. | ~400 |
| `Componentes.html` | Componentes reutilizables en JS: `campo()`, `modal()`, `toast()`, `badgeEstado()`, `empty()`, `skeleton()`. | ~350 |
| `VistaAgenda.html` | Agenda del día + bloqueos + días especiales. | ~550 |
| `VistaCatalogo.html` | Servicios + manicuristas + horarios. | ~550 |
| `VistaClientes.html` | Clientes + fidelidad. | ~450 |
| `VistaReportes.html` | Dashboard + reportes. | ~450 |
| `VistaConfig.html` | Configuración del negocio + formas de pago. | ~400 |
| `VistaReserva.html` | Lógica del wizard público (pasos, calendario, confirmación). | ~500 |
| `Codigo.js` | Backend de entrada: `doGet`, `include`, manifest, `setup`, `asegurarEstructura_`, `sembrarDemo`. | ~700 |
| `Operaciones.js` | Backend de dominio: reservas, catálogo, disponibilidad, fidelidad, reportes, config. | ~2200 |

Orden de includes del shell (`Admin.html`):

```html
<?!= include('EstiloBase') ?>      <!-- tokens + primitivas -->
<?!= include('EstiloApp') ?>       <!-- estilo del panel -->
...
<?!= include('AppCore') ?>
<?!= include('Componentes') ?>
<?!= include('VistaAgenda') ?>
<?!= include('VistaCatalogo') ?>
<?!= include('VistaClientes') ?>
<?!= include('VistaReportes') ?>
<?!= include('VistaConfig') ?>
```

`Index.html` repite el mismo patrón con `EstiloReserva` + `VistaReserva`.

### Reglas de módulo

1. Cada `Vista*.html` sólo toca su DOM: **nunca** hace `querySelector`
   sobre el DOM de otra vista.
2. `AppCore` no conoce vistas concretas; las vistas se registran en un
   mapa de rutas.
3. El CSS de un módulo vive en el `Estilo*.html` que le corresponde, no
   dentro del HTML de la vista.
4. `Codigo.js` no contiene lógica de dominio; `Operaciones.js` no contiene
   `doGet` ni `include`.

## 4. Layout principal + breakpoints (mobile-first)

Los breakpoints son **los únicos** válidos; no se agregan valores a medida:

| Token | Query | Uso |
|---|---|---|
| base | `min-width: 0` | Móvil: wizard en columna, panel con nav colapsada en íconos o bottom-nav. |
| `sm` | `min-width: 640px` | Tarjetas de servicio en 2 columnas, KPIs en fila. |
| `md` | `min-width: 900px` | Panel con sidebar visible, tablas con todas las columnas. |
| `lg` | `min-width: 1200px` | Dashboard con 2 columnas (contenido + panel lateral). |

- **Móvil primero**: todo se diseña a 390px y se crece. Sin `maximum-scale`
  en el viewport (bloquear el zoom rompe WCAG 1.4.4).
- El wizard usa **un paso visible por vez** en móvil; en `md` puede
  mostrar resumen lateral pegajoso.
- Nada de scroll horizontal: las tablas del panel se apilan en fichas por
  debajo de `md`.

## 5. Sistema visual

### Paleta (tokens únicos, en `EstiloBase :root`)

Fuente única de verdad: `CONFIG_DEFAULT` en `Codigo.js`. Los fallbacks de
`<?= cfg.x || '…' ?>` en los HTML **deben ser idénticos** a estos valores.

**Marca (de la config):**

| Token | Valor | Uso |
|---|---|---|
| `--color-primario` | `#4A1F3D` | ciruela: botones primarios, títulos display, nav activa, header del wizard. |
| `--color-primario-hondo` | `color-mix(in srgb, var(--color-primario) 84%, #000)` | hover/pressed del primario, fondos de cabecera. |
| `--color-secundario` | `#C9A227` | dorado: **sólo detalles finos** — bordes de acento, íconos, precios, subrayados, focus ring. |
| `--color-secundario-texto` | `#8A6A32` | dorado oscuro para texto sobre claro (contraste AA). El dorado `#C9A227` **nunca** es texto pequeño sobre crema. |
| `--color-acento` | `#F4D6E4` | rosa: superficies de acento (chips, resumen seleccionado, franjas). Nunca texto. |

**Neutrales y semánticos (fijos):**

| Token | Valor | Uso |
|---|---|---|
| `--color-texto` | `#1A1A1A` | texto principal. |
| `--color-texto-suave` | `#6B6B6B` | texto secundario. Reemplaza **todos** los `#6b6b6b`, `#7a7468`, `#8A8376`, `#5F5A50` sueltos. |
| `--color-fondo` | `#FBFAF7` | fondo de página. |
| `--color-fondo-panel` | `#FFFFFF` | superficie de tarjeta/tabla. |
| `--color-fondo-tenue` | `#F6F3EC` | fondos de sección, filas alternas, estados vacíos. |
| `--color-borde` | `#E4DDCF` | bordes de 1px. |
| `--color-exito` | `#2E7D4F` | confirmada/activa/OK. |
| `--color-alerta` | `#B3541E` | pendiente/por vencer. |
| `--color-peligro` | `#A13A3A` | cancelada/error/destructivo. |
| `--color-whatsapp` | `#25D366` | exclusivo del botón flotante de WhatsApp. |

Reglas de color:

- **Verde = OK, rojo = error, ámbar = advertencia, ciruela = acción.**
  Nada decorativo sin función.
- Ningún hex literal fuera de `EstiloBase.html`. Se agrega un test que
  falla si aparece un `#hex` en cualquier otro archivo de `src/`
  (excepción: `Codigo.js` que define `CONFIG_DEFAULT`).
- Superficie y elevación se derivan del primario con `rgba(74, 31, 61, …)`,
  no con gris: `--sombra-suave: 0 2px 10px rgba(74,31,61,.08)`,
  `--sombra-media: 0 8px 24px rgba(74,31,61,.14)`,
  `--sombra-flotante: 0 18px 50px rgba(74,31,61,.16)`.

### Tipografía

- **Fraunces**: display — `h1` del wizard, títulos de sección del panel,
  valores de KPI, precios, códigos de reserva. Pesos 600/700.
- **Inter**: toda la UI — botones, labels, tablas, texto corrido. Pesos
  400/500/600.
- Escala corta (sin tamaños arbitrarios):

| Token | Valor | Uso |
|---|---|---|
| `--texto-xs` | `12px` | chips, metadatos. |
| `--texto-sm` | `13.5px` | helper, tabla densa. |
| `--texto-md` | `15px` | cuerpo por defecto. |
| `--texto-lg` | `18px` | subtítulos, labels de formulario. |
| `--texto-xl` | `clamp(22px, 2vw, 28px)` | títulos de página. |
| `--texto-display` | `clamp(34px, 4.6vw, 56px)` | `h1` del wizard / login. |

- Pesos permitidos: 400, 500, 600, 700. Nada de 300 ni 900.
- Números tabulares (`font-variant-numeric: tabular-nums`) en KPIs,
  precios y horas.

### Espaciado, radios, bordes

- Escala Tailwind: `--esp-1: 4px · 2: 8px · 3: 12px · 4: 16px ·
  6: 24px · 8: 32px · 12: 48px · 16: 64px`. **Prohibido** píxeles
  arbitrarios (`13px`, `27px`) fuera de esta escala.
- Radios: `--radio-chico: 10px` (chips, inputs), `--radio: 16px` (cards),
  `--radio-grande: 22px` (paneles, modales). Sin `border-radius: 0` ni
  radios > 24px.
- Bordes: `1px solid var(--color-borde)`. Las cards no llevan borde doble
  con sombra: **una** técnica de elevación por contexto (sombra en
  flotantes, borde en superficies en reposo).

### Cards (jerarquía)

1. **Principal** (reserva de hoy, KPI): fondo panel, sombra media,
   acento ciruela de 3px a la izquierda.
2. **Secundaria** (lista, tarjeta de servicio): fondo panel, borde 1px.
3. **Estado** (badge, chip): sólo color de fondo semántico al 12% +
   texto en el semántico oscuro.

## 6. Componentes clave del negocio

**Vista pública (wizard):**
- `hero` del wizard: nombre en Fraunces display sobre ciruela, subtitulado
  con la etiqueta del rubro (`manicurista`) concordada en género.
- `tarjeta-servicio`: foto/icono + nombre + duración + precio en dorado
  texto; seleccionada = borde ciruela + fondo rosa.
- `calendario`: grilla de días, estado deshabilitado al 40% de opacidad,
  día hoy marcado con anillo dorado.
- `slot`: chip de hora; ocupado = tachado + `aria-disabled`.
- `resumen-reserva`: bloque rosa con datos del turno y botón primario
  ciruela.
- `boton-whatsapp`: flotante, `--color-whatsapp`, sólo en móvil.

**Panel:**
- `sidebar`/`nav` con etiqueta de rubro configurable
  (`aplicarEtiquetaEspecialista_`: "Manicurista/s").
- `kpi`: valor en Fraunces 700 + label `--texto-xs` en `--color-texto-suave`.
- `tarjeta-reserva`: hora + cliente + servicio + badge de estado.
- `tabla`: cabecera `--color-fondo-tenue`, filas 1px `--color-borde`,
  hover `--color-fondo-tenue`; en móvil se vuelve ficha.
- `modal` y `editor-catalogo` para alta de servicios/manicuristas.
- `empty` y `skeleton` en toda lista que depende de red.

## 7. Estados

- **Loading**: skeleton con shimmer (`--color-fondo-tenue`), nunca un
  spinner solo. El wizard muestra skeleton en calendario y slots.
- **Empty**: ícono + una línea de qué pasa acá + acción sugerida
  ("Todavía no hay reservas para hoy · Ver catálogo").
- **Error**: mensaje en `--color-peligro` junto al campo (inline), no sólo
  toast. Reintentar cuando falla `google.script.run`.
- **Éxito**: toast abajo con `--color-exito`, auto-cierra a 4s, con
  `role="status"` y `aria-live="polite"`.
- **Optimista**: guardar cambia el botón a "Guardando…" y deshabilita el
  doble submit.

## 8. Accesibilidad

- **Focus visible** siempre: `outline: 2px solid var(--color-secundario);
  outline-offset: 2px` sobre `:focus-visible`. Nunca `outline: none` sin
  reemplazo.
- Contraste mínimo AA: texto `#1A1A1A`/`#6B6B6B` sobre `#FBFAF7`;
  blanco sobre `#4A1F3D`; dorado sólo como `#8A6A32` en texto.
- Targets táctiles ≥ 44×44px (slots, botones del wizard, nav móvil).
- Labels asociados con `for`/`id` en todos los inputs; errores con
  `aria-describedby`.
- Estados de reserva comunicados **también por texto**, no sólo por color.
- Sin bloquear zoom (`initial-scale=1` sin `maximum-scale`).

## 9. Cómo implementarlo

1. **Primero tokens y `EstiloBase`**: unificar `CONFIG_DEFAULT` con los
   fallbacks de los HTML y matar los hex sueltos. Correr `npm test`.
2. **Después la extracción de `Admin.html`**: shell + `EstiloApp` +
   `AppCore` + `Componentes` + 5 `Vista*.html`, verificando tras cada
   archivo que `npm run check` y `npm test` sigan verdes y que el panel
   cargue igual en el navegador.
3. **Al final `Index.html`** con `EstiloReserva` + `VistaReserva`, imponiendo
   BEM en los 16 selectores planos que hoy tiene.
4. Skills a usar en fase de código: `frontend-design` (dirección,
   tipografía), `emil-design-eng` (detalles de polish: transiciones,
   hover, microinteracciones), `web-design-guidelines` (revisión final de
   accesibilidad y UX).
5. QA: recorrer wizard completo y panel a 390px y 1440px, sin overflow y
   sin errores de consola; mantener los 46 tests verdes.

### Convención BEM (obligatoria)

```css
.tarjeta-reserva__hora { }        /* elemento */
.tarjeta-reserva--cancelada { }   /* modificador */
```

- Prohibido selectores de una sola palabra (`.campo`, `.empty`,
  `.eliminar`) y estilos por `#id`.
- Los bloques se nombran por **componente de negocio**, no por utilidad
  (`__hora`, no `__text-right`).
- En JS se agregan clases o `data-*`; nunca `style.width = …`.

### Desviaciones explícitas del baseline

- **Sin dark mode en v1**: los colores de marca vienen de la planilla del
  cliente (configurables), lo que hace un segundo tema inestable en una
  demo. Se compensa dejando los tokens semánticos (superficie/texto/borde)
  bien separados de los de marca, de modo que un bloque
  `@media (prefers-color-scheme: dark)` se pueda agregar después sin
  tocar componentes.
