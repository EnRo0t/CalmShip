// Abre el juego en Firefox sin ventana y ejecuta una prueba. Antes, una vez: npm install --prefix herramientas
//   node herramientas/probar.mjs NOMBRE "código" [ancho] [alto]
// En el código: g (página de Puppeteer), wait(ms), st(función, argumento) y shot(nombre), que guarda en herramientas/capturas/
import p from "puppeteer-core"; import http from "http"; import fs from "fs"; import path from "path"; import { fileURLToPath } from "url";
const [, , name = "prueba", js = "await shot('" + "cabina')", w = 1280, h = 720] = process.argv, here = path.dirname(fileURLToPath(import.meta.url)), root = path.join(here, ".."), out = path.join(here, "capturas");
fs.mkdirSync(out, { recursive: true });
const files = fs.readdirSync(root).filter(f => /^barco.*\.(js|html)$/.test(f));
const srv = http.createServer((q, r) => { const f = files.find(f => q.url.split("?")[0] === "/" + f) || "barco.html"; r.setHeader("content-type", f.endsWith("js") ? "text/javascript" : "text/html"); r.end(fs.readFileSync(path.join(root, f))); });
await new Promise(r => srv.listen(0, "127.0.0.1", r));
const b = await p.launch({ browser: "firefox", executablePath: process.env.FIREFOX || "/usr/bin/firefox", headless: true }), wait = ms => new Promise(r => setTimeout(r, ms)); let bad = 0;
try {
  const g = await b.newPage(); g.on("pageerror", e => { if (bad++ < 3) console.log(name, "ERROR", e.message); }); await g.setViewport({ width: +w, height: +h });
  await g.goto(`http://127.0.0.1:${srv.address().port}/#max`); await g.waitForFunction(() => !document.getElementById("msg").textContent, { timeout: 30000 });
  const Fn = Object.getPrototypeOf(async () => {}).constructor;
  await new Fn("g", "wait", "st", "shot", js)(g, wait, (f, a) => g.evaluate(f, a), n => g.screenshot({ path: path.join(out, n + ".png") }));
} catch (e) { bad++; console.log(name, "FALLO", e.message); } finally { await b.close(); process.exit(bad ? 1 : 0); }
