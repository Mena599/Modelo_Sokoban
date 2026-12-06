// Arranque y controles. Une la API, el tablero 2D, el reproductor, la gráfica,
// los paneles de métricas y (de forma diferida) la escena 3D.
//
// Parámetros de URL (útiles para la demo y para las capturas del artículo):
//   ?escenario=dificil/3_tres_cajas   escenario inicial
//   &config=astar_hE_esq_est    configuración (clave de /api/configuraciones)
//   &auto=1                     ejecutar al abrir
//   &fin=1                      saltar al final (ruta completa) en cuanto llegue el resultado
//   &velocidad=60               posición del control de velocidad (0 a 100)
//   &vista=3d                   con auto=1, abrir la escena 3D al terminar
//   &paso=96                    con auto=1, detenerse en ese paso de la exploración (fila de la traza)

import * as api from "./api.js";
import { Tablero2D } from "./tablero2d.js";
import { Reproductor, velocidadDesdeControl } from "./reproductor.js";
import { GraficaFrontera } from "./graficaFrontera.js";
import { TablaTraza } from "./tablaTraza.js";
import { mostrarAnimacion, mostrarBusqueda, mostrarContadores, textoResultado } from "./panelMetricas.js";

const $ = (id) => document.getElementById(id);
const TEXTO_PROPIO = "__texto__";
const PERSONALIZADA = "__personalizada__";
const FLECHAS = { arriba: "↑", abajo: "↓", izquierda: "←", derecha: "→" };
const NIVELES = { facil: "Fácil", medio: "Medio", dificil: "Difícil", demo: "Demostración (sin solución)" };

/** "1_destinos_cercanos" (semilla 103) -> "1 · Destinos cercanos (semilla 103)". */
function etiquetaMapa({ nombre, origen }) {
  const m = nombre.match(/^(\d+)_(.*)$/);
  const texto = (m ? m[2] : nombre).replaceAll("_", " ");
  const base = (m ? `${m[1]} · ` : "") + texto.charAt(0).toUpperCase() + texto.slice(1);
  if (origen === "mano") return `${base} (a mano)`;
  if (typeof origen === "number") return `${base} (semilla ${origen})`;
  return base;
}
const numero = new Intl.NumberFormat("es-MX");

const tablero = new Tablero2D($("tablero"));
const grafica = new GraficaFrontera($("grafica"));
const traza = new TablaTraza($("traza-marco"), $("nota-traza"), (i) => {
  reproductor.pausar();
  reproductor.ir(i);
});
const contadores = { porRevisar: $("c-por-revisar"), revisados: $("c-revisados"), descartados: $("c-descartados") };

let respuesta = null;   // última respuesta de /api/ejecutar
let animacion = null;   // métricas de animación de la última respuesta
let opciones = null;    // /api/configuraciones
let textoActual = "";   // texto del escenario elegido, para precargar el mapa propio

const reproductor = new Reproductor({
  alCuadro: mostrarCuadro,
  alTerminarExploracion: terminarExploracion,
  alCambiarEstado: (r) => {
    $("btn-reproducir").textContent = r ? "⏸" : "▶";
    $("btn-reproducir").setAttribute("aria-label", r ? "Pausar" : "Reproducir");
  },
});

// --- Avisos ----------------------------------------------------------------------

function aviso(tipo, texto, detalle = "") {
  const el = $("aviso");
  el.className = `aviso ${tipo}`;
  el.textContent = texto;
  if (detalle) {
    const s = document.createElement("small");
    s.textContent = detalle;
    el.appendChild(s);
  }
}

function cargando(si) {
  $("btn-ejecutar").disabled = si;
  $("girador").hidden = !si;
  $("txt-ejecutar").textContent = si ? "Buscando…" : "Ejecutar búsqueda";
  $("cubierta").hidden = !si;
}

// --- Selectores --------------------------------------------------------------------

async function iniciar() {
  try {
    const [escenarios, configs] = await Promise.all([api.obtenerEscenarios(), api.obtenerConfiguraciones()]);
    opciones = configs;
    llenarEscenarios(escenarios);
    llenarConfiguraciones(configs);
  } catch (e) {
    aviso("error", "No se pudo cargar la aplicación.", e.message);
    return;
  }

  const url = new URLSearchParams(location.search);
  if (url.get("escenario")) $("sel-escenario").value = url.get("escenario");
  if (url.get("config")) $("sel-config").value = url.get("config");
  if (url.get("velocidad")) $("velocidad").value = url.get("velocidad");
  actualizarVelocidad();
  actualizarPersonalizada();
  await elegirEscenario();
  if (url.get("auto") === "1") {
    await ejecutarBusqueda({ alFinal: url.get("fin") === "1" });
    if (url.get("paso")) {
      reproductor.pausar();
      reproductor.ir(Math.max(0, Number(url.get("paso")) - 1));
    }
    if (url.get("vista") === "3d") $("btn-3d").click();
  }
}

function llenarEscenarios(escenarios) {
  const sel = $("sel-escenario");
  for (const [nivel, lista] of Object.entries(escenarios)) {
    const grupo = document.createElement("optgroup");
    grupo.label = NIVELES[nivel] ?? nivel;
    for (const e of lista) grupo.appendChild(new Option(etiquetaMapa(e), e.id));
    sel.appendChild(grupo);
  }
  const otro = document.createElement("optgroup");
  otro.label = "Otro";
  otro.appendChild(new Option("Pegar un mapa en texto…", TEXTO_PROPIO));
  sel.appendChild(otro);
}

function llenarConfiguraciones(c) {
  const sel = $("sel-config");
  const grupo = (etiqueta, lista) => {
    const g = document.createElement("optgroup");
    g.label = etiqueta;
    for (const x of lista) g.appendChild(new Option(x.etiqueta, x.clave));
    sel.appendChild(g);
  };
  grupo("Configuraciones medidas", c.medidas);
  grupo("Referencia (no se mide)", c.referencia);
  const otra = document.createElement("optgroup");
  otra.label = "Otra";
  otra.appendChild(new Option("Personalizada…", PERSONALIZADA));
  sel.appendChild(otra);
  sel.value = c.medidas[c.medidas.length - 1].clave;

  const nombres = { bfs: "BFS (anchura)", astar: "A*", dfs: "DFS (profundidad)" };
  for (const a of c.opciones.algoritmos) $("sel-algoritmo").appendChild(new Option(nombres[a] ?? a, a));
  for (const h of c.opciones.heuristicas) $("sel-heuristica").appendChild(new Option(h, h));
  $("sel-algoritmo").value = "astar";
  $("sel-heuristica").value = "hE";
}

function actualizarPersonalizada() {
  const propia = $("sel-config").value === PERSONALIZADA;
  $("personalizada").hidden = !propia;
  const conH = opciones?.opciones.con_heuristica.includes($("sel-algoritmo").value);
  $("sel-heuristica").disabled = !conH;
}

async function elegirEscenario() {
  const id = $("sel-escenario").value;
  const propio = id === TEXTO_PROPIO;
  $("grupo-texto").hidden = !propio;
  if (propio) {
    if (!$("texto-mapa").value) $("texto-mapa").value = textoActual;
    return;
  }
  try {
    const t = await api.obtenerEscenario(id);
    textoActual = t.texto;
    limpiarResultados();
    tablero.setTablero(t);
    tablero.dibujar({ montacargas: t.montacargas, cajas: t.cajas });
    aviso("info", `${NIVELES[t.nivel] ?? t.nivel} · ${etiquetaMapa(t)}`,
          `${t.filas} × ${t.columnas}, ${t.n_cajas} ${t.n_cajas === 1 ? "caja" : "cajas"}, ${t.celdas_libres} celdas libres.`);
  } catch (e) {
    aviso("error", "No se pudo cargar el escenario.", e.message);
  }
}

function configuracionElegida() {
  const v = $("sel-config").value;
  if (v !== PERSONALIZADA) return v;
  const algoritmo = $("sel-algoritmo").value;
  return {
    algoritmo,
    heuristica: opciones.opciones.con_heuristica.includes(algoritmo) ? $("sel-heuristica").value : null,
    esquina: $("chk-esquina").checked,
    estatica: $("chk-estatica").checked,
  };
}

// --- Ejecución -----------------------------------------------------------------------

function limpiarResultados() {
  respuesta = null;
  animacion = null;
  reproductor.cargar([], []);
  grafica.limpiar();
  traza.limpiar();
  mostrarContadores(contadores, null);
  mostrarBusqueda($("metricas-busqueda"), null);
  mostrarAnimacion($("metricas-animacion"), null);
  $("tarjeta-ruta").hidden = true;
  $("btn-3d").hidden = true;
  $("barra").max = 0;
  $("barra").value = 0;
  $("fase").textContent = "Sin datos";
}

async function ejecutarBusqueda({ alFinal = false } = {}) {
  const id = $("sel-escenario").value;
  const cuerpo = { configuracion: configuracionElegida() };
  if (id === TEXTO_PROPIO) cuerpo.texto = $("texto-mapa").value;
  else cuerpo.escenario = id;

  limpiarResultados();
  cargando(true);
  aviso("info", "Buscando…", "El servidor hace la corrida de medición y luego la de visualización.");
  try {
    respuesta = await api.ejecutar(cuerpo);
  } catch (e) {
    cargando(false);
    aviso("error", "No se pudo ejecutar la búsqueda.", e.message);
    return;
  }
  cargando(false);

  const { escenario, configuracion, medicion, visualizacion: vis } = respuesta;
  tablero.setTablero(escenario);
  mostrarBusqueda($("metricas-busqueda"), medicion, configuracion);
  grafica.setDatos(vis.pasos);
  traza.setTraza(vis.traza);
  $("nota-grafica").textContent = vis.recortado
    ? `Eje horizontal: estados revisados. Se muestra uno de cada ${vis.k} pasos.`
    : "Eje horizontal: estados revisados.";

  const ruta = vis.camino.length
    ? [{ montacargas: escenario.montacargas, cajas: escenario.cajas }, ...vis.camino]
    : [];
  mostrarRuta(vis.camino);

  animacion = { tiempoMs: 0, terminada: false, conSaltos: false, pasosMostrados: vis.pasos.length,
                totalPasos: vis.total_pasos, k: vis.k, velocidad: reproductor.velocidad };
  mostrarAnimacion($("metricas-animacion"), animacion);

  const recorte = vis.recortado
    ? `La animación muestra uno de cada ${vis.k} pasos (${numero.format(vis.pasos.length)} de ${numero.format(vis.total_pasos)}).`
    : "";
  aviso(vis.recortado ? "advertencia" : "info", `Explorando con ${configuracion.etiqueta}…`, recorte);

  $("barra").max = Math.max(0, vis.pasos.length + ruta.length - 1);
  reproductor.cargar(vis.pasos, ruta);
  if (!vis.pasos.length) terminarExploracion({ tiempoMs: 0, conSaltos: false });
  if (alFinal) reproductor.irAlFinal();
  else reproductor.reproducir();
}

function terminarExploracion({ tiempoMs, conSaltos }) {
  if (!respuesta) return;
  const { medicion, visualizacion: vis } = respuesta;
  animacion = { ...animacion, tiempoMs, conSaltos, terminada: true, velocidad: reproductor.velocidad };
  mostrarAnimacion($("metricas-animacion"), animacion);
  traza.mostrarFinal(true);
  if (!vis.pasos.length) {  // sin pasos animados (p. ej., h = ∞ en el inicial): contadores desde la medición
    $("c-descartados").textContent = numero.format(Object.values(medicion.descartados).reduce((x, y) => x + y, 0));
  }

  if (medicion.resultado === "solucion") {
    aviso("exito", `Solución encontrada: ${medicion.costo} movimientos, ${medicion.empujes} empujes.`,
          `${numero.format(medicion.expandidos)} estados revisados en ${medicion.tiempo_busqueda_ms.toFixed(2)} ms de búsqueda.`);
    $("btn-3d").hidden = false;
    $("tarjeta-ruta").hidden = !vis.camino.length;
  } else if (medicion.resultado === "sin_solucion") {
    const detalle = medicion.expandidos === 0
      ? "La heurística vale ∞ desde el estado inicial: detecta que no hay solución sin revisar ningún estado."
      : `Se revisaron ${numero.format(medicion.expandidos)} estados sin llegar a la meta.`;
    aviso("error", "No hay solución para este escenario.", detalle);
  } else {
    aviso("advertencia", `${textoResultado(medicion.resultado)}: la búsqueda se detuvo sin encontrar solución.`,
          `${numero.format(medicion.expandidos)} estados revisados.`);
  }
  if (vis.resultado !== medicion.resultado) {
    aviso("advertencia", "La corrida de visualización se cortó antes que la de medición.",
          `Medición: ${textoResultado(medicion.resultado)}. Visualización: ${textoResultado(vis.resultado)} (su límite de tiempo es menor).`);
  }
}

// --- Dibujo de cada cuadro ----------------------------------------------------------------

function mostrarCuadro(c) {
  if (!respuesta) return;
  const vis = respuesta.visualizacion;
  $("barra").value = reproductor.indice;

  if (c.fase === "exploracion") {
    const p = c.dato;
    tablero.dibujar({ montacargas: p.montacargas, cajas: p.cajas });
    mostrarContadores(contadores, p);
    grafica.dibujar(c.indice);
    traza.resaltar(c.indice);
    $("fase").textContent = `Exploración: ${numero.format(p.expandidos)} de ${numero.format(vis.total_pasos)} revisados`;
    marcarRuta(-1);
  } else {
    const rastro = [];
    const ruta = reproductor.ruta;
    for (let j = 0; j <= c.indice; j++) rastro.push(ruta[j].montacargas);
    tablero.dibujar({ montacargas: c.dato.montacargas, cajas: c.dato.cajas, rastro });
    mostrarContadores(contadores, vis.pasos[vis.pasos.length - 1]);
    grafica.dibujar(vis.pasos.length - 1);
    traza.resaltar(vis.pasos.length);  // fila final: ruta y costo
    $("fase").textContent = `Ruta final: movimiento ${c.indice} de ${c.total - 1}`;
    marcarRuta(c.indice - 1);
  }
  if (animacion && !animacion.terminada) {
    animacion.tiempoMs = reproductor.tiempoMs;
    animacion.velocidad = reproductor.velocidad;
    mostrarAnimacion($("metricas-animacion"), animacion);
  }
}

function mostrarRuta(camino) {
  const cont = $("ruta");
  cont.replaceChildren();
  $("tarjeta-ruta").hidden = true;  // se muestra al terminar la exploración
  if (!camino.length) return;
  const empujes = camino.filter((p) => p.empuje).length;
  $("resumen-ruta").textContent = `· ${camino.length} movimientos, ${empujes} empujes`;
  for (const p of camino) {
    const s = document.createElement("span");
    s.textContent = FLECHAS[p.direccion];
    s.title = `${p.direccion}${p.empuje ? " (empuje)" : ""}`;
    if (p.empuje) s.className = "empuje";
    cont.appendChild(s);
  }
}

function marcarRuta(hasta) {
  const spans = $("ruta").children;
  for (let i = 0; i < spans.length; i++) {
    spans[i].classList.toggle("hecho", i < hasta);
    spans[i].classList.toggle("actual", i === hasta);
  }
  const s = spans[hasta];
  if (s) {  // desplaza solo la lista de la ruta, no la página
    const c = $("ruta");
    if (s.offsetTop < c.scrollTop) c.scrollTop = s.offsetTop;
    else if (s.offsetTop + s.offsetHeight > c.scrollTop + c.clientHeight) c.scrollTop = s.offsetTop + s.offsetHeight - c.clientHeight;
  }
}

// --- Velocidad y controles -----------------------------------------------------------------

function actualizarVelocidad() {
  reproductor.velocidad = velocidadDesdeControl(Number($("velocidad").value));
  $("txt-velocidad").textContent = `${numero.format(reproductor.velocidad)} pasos/s`;
}

$("sel-escenario").addEventListener("change", elegirEscenario);
$("sel-config").addEventListener("change", actualizarPersonalizada);
$("sel-algoritmo").addEventListener("change", actualizarPersonalizada);
$("btn-ejecutar").addEventListener("click", () => ejecutarBusqueda());
$("btn-reproducir").addEventListener("click", () => reproductor.alternar());
$("btn-inicio").addEventListener("click", () => reproductor.irAlInicio());
$("btn-final").addEventListener("click", () => reproductor.irAlFinal());
$("btn-atras").addEventListener("click", () => reproductor.avanzar(-1));
$("btn-adelante").addEventListener("click", () => reproductor.avanzar(1));
$("barra").addEventListener("input", (e) => { reproductor.pausar(); reproductor.ir(Number(e.target.value)); });
$("velocidad").addEventListener("input", actualizarVelocidad);

// --- Escena 3D (carga diferida) -------------------------------------------------------------

let escena3d = null;

$("btn-3d").addEventListener("click", async () => {
  if (!respuesta?.visualizacion.camino.length) return;
  reproductor.pausar();
  const dialogo = $("dialogo-3d");
  dialogo.showModal();
  try {
    const { crearEscena3D } = await import("./escena3d.js");
    escena3d?.destruir();
    escena3d = crearEscena3D($("contenedor-3d"), respuesta.escenario, respuesta.visualizacion.camino,
      (i, total) => { $("fase-3d").textContent = `Movimiento ${i} de ${total}`; });
    $("btn-3d-reproducir").textContent = "Pausa";
  } catch (e) {
    $("contenedor-3d").textContent = `No se pudo crear la escena 3D (${e.message}). El navegador necesita WebGL.`;
  }
});

$("btn-3d-reproducir").addEventListener("click", () => {
  if (!escena3d) return;
  if (escena3d.reproduciendo) { escena3d.pausar(); $("btn-3d-reproducir").textContent = "Reproducir"; }
  else { escena3d.reproducir(); $("btn-3d-reproducir").textContent = "Pausa"; }
});
$("btn-3d-reiniciar").addEventListener("click", () => { escena3d?.reiniciar(); $("btn-3d-reproducir").textContent = "Pausa"; });
$("btn-3d-cerrar").addEventListener("click", () => $("dialogo-3d").close());
$("dialogo-3d").addEventListener("close", () => { escena3d?.destruir(); escena3d = null; });

traza.limpiar();
iniciar();
