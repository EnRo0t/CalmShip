# CalmShip

Juego tranquilo en three.js: la cabina de un barco de vapor con una estufa de leña que hace de temporizador. Todo ocurre en tiempo real, también con la página cerrada. Textos del juego, comentarios y respuestas, en español.

## Normas de trabajo

- Los commits y los pushes los hace el usuario. No hacerlos ni ofrecerlos.
- El juego se ejecuta en local. No publicarlo en ningún sitio salvo que lo pida.
- Sí se puede abrir el juego en Firefox sin ventana para probar un cambio (ver «Probar»).
- Lo reutilizable va en `herramientas/`; lo que pese, al `.gitignore`.

## Archivos

- `barco.html`: todo el juego (HTML, CSS y un módulo JS). No hay compilación. three.js 0.188 y la letra Zilla Slab vienen de internet.
- `barco-recursos.js`, `barco-maquinas.js`, `barco-bodega.js`: texturas (`window.TEX`) y modelos (`window.GLB`) en data URI.
- `barco-mapa.js`: costas, rejilla de mar navegable y puertos (`window.MAPA`).
- `barco-retratos.js`: siete retratos (`window.RETRATOS`), de más a menos energía.
- `herramientas/`: `probar.mjs` (pruebas) y `oleo.py` (convierte fotos en retratos al óleo; `--juego` rehace los siete).

Los `barco-*.js` pesan megas en pocas líneas: no leerlos enteros. En `barco.html`, usar `grep` y recortar las líneas con `cut`, que las hay muy largas.

## Mapa de `barco.html`

Las secciones van entre líneas `// ====`; las subsecciones, como `// ---------- Nombre ----------`. Por orden: temporizador, temperatura y energía · Escena (cabina, ojo de buey, gato, estufa, leños) · Sonido sintetizado · Interfaz · Hora del día y clima · Travesía (caldera, productos y precios) · Mesa (carta, barquito, cuaderno y lápiz) · Carta y bitácora · Sala de máquinas · Bodega · Comercio · Cocina · Retrato · Trabajo en el muelle · Exterior · Exportar e importar · Bucle.

- Cada 250 ms, un `setInterval` llama a `settle()` (estufa, calor, hambre, cocina), `sail()` (viaje) y a las funciones `...UI()`.
- `renderer.setAnimationLoop` mueve la escena con las funciones `step...()`.
- Salas (`room`): `cabina`, `maquinas`, `bodega` y `exterior`, cada una con su escena (`scene`, `maqS`, `holdS`, `outS`). Se cambia con `goRoom()`.
- El cielo, el mar, la lluvia, la nieve y los rayos están en `marGLSL`, que comparten el ojo de buey y el exterior (con `FUERA` definido). Cambiar el tiempo ahí lo cambia en los dos sitios.
- En el exterior, la proa mira a +x y el muelle queda en −z. El mar se calcula aparte (`drawSea`) y escribe la profundidad, para que el casco quede metido en el agua. Amarrado o navegando sale de `portNow()`.
- El módulo se ejecuta de arriba abajo y algunas `...UI()` se llaman al cargar: una `const` definida más abajo todavía no existe en ese momento. Los nombres son globales al módulo, así que comprobar con `grep` que uno nuevo no esté ya usado.

## Reglas del juego

- **Leños** (`state.logs`): caben 5; por defecto duran 10 min (`state.per`). Tras el último quedan 10 min de brasas (`EMBERS`), que abrigan como medio leño y no sirven para cocinar.
- **Energía** (`state.food`): baja un 1 % cada 9,6 min; por debajo de 15 °C, hasta un 60 % más rápido (`chill`), salvo que abrigue una bebida (`state.cosy`). Con la página cerrada no baja del 25 %. Por debajo del 20 % se palea más despacio.
- **Raciones:** cada plato (`DISHES`) gasta una de cada ingrediente. Primero la despensa (`state.pantry`), luego abre un bulto de la bodega: 4 raciones, o 12 tazas si es té o café (`DRINKS`).
- **Viaje** (`voy.trip`): gasta carbón, se para sin él y atraca en cada escala.
- **Suministros en alta mar:** solo carbón y leña.
- **Muelle** (`JOBS`, `voy.job`): 5, 15, 30 o 60 min por 30, 100, 220 o 480 de oro. Si se deja antes, 5 por minuto entero. Impide zarpar.
- **Bitácora** (`voy.log`): una anotación por tramo entre puertos, máximo 500. `ms` es el tiempo real navegado.
- **Tablón de estado:** la lata se arruga al bajar la energía; el dibujo cambia con la temperatura (palmera ≥ 20°, montaña 15–19°, nevada 12–14°, iglú ≤ 11°); el barco de la botella avanza con el viaje.

## Partida guardada

En `localStorage`: `estufa-barco` (`state`), `estufa-barco-viaje` (`voy`), `estufa-barco-clima2` y `estufa-barco-luz`.

Al añadir un dato nuevo a `state` o `voy`:

1. Darle un valor por defecto al cargar, para las partidas antiguas.
2. Añadirlo a `readSave()`, que rehace la partida campo a campo: **lo que no esté ahí se pierde al importar**. Validar tipo y límites.
3. Si es una fecha límite, exportar el tiempo que falta y no la hora, como `voy.job`: una partida exportada queda congelada.
4. Si usa una clave nueva de `localStorage`, añadirla a `loadSave()` y a `newGame()`.

## Probar

```sh
npm install --prefix herramientas   # solo la primera vez
node herramientas/probar.mjs NOMBRE "await shot('cabina')" 1280 720
```

El código recibe `g` (página de Puppeteer), `wait(ms)`, `st(función, argumento)` y `shot(nombre)`, que guarda en `herramientas/capturas/`. Probar también a 360 × 740.

- Tarda unos 20 s en cargar. Como mucho dos pruebas a la vez: con tres, el equipo se satura y se cortan.
- Antes, revisar la sintaxis: extraer el módulo a un `.mjs` temporal y pasarle `node --check`.
- Para adelantar el tiempo, sustituir `Date.now`. No tocar `performance.now`, que deforma la escena.
- Las variables del módulo no se ven desde `st()`. Para preparar una partida: escribir en `localStorage`, anular `Storage.prototype.setItem` para que el juego no la pise y recargar.
- Algunos `id` chocan con nombres del navegador (`stop`, `count`): usar `document.getElementById`.
- El sonido no se puede comprobar así: decírselo al usuario.
