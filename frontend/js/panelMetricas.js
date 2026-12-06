// Paneles de métricas. Los de búsqueda y los de animación son independientes:
// los primeros vienen de Python (corrida de medición) y los segundos se miden aquí.

const numero = new Intl.NumberFormat("es-MX");
const decimal = (n, d = 2) => new Intl.NumberFormat("es-MX", { minimumFractionDigits: d, maximumFractionDigits: d }).format(n);

const RESULTADOS = {
  solucion: "Solución encontrada",
  sin_solucion: "Sin solución",
  limite_tiempo: "Límite de tiempo",
  limite_memoria: "Límite de memoria",
};

const REGLAS = { esquina: "Poda de esquinas", estatica: "Muerte estática", h_inf: "h = ∞" };

/** Número con su unidad, en singular o plural: con(1, "nodo") -> "1 nodo"; con(5, "nodo") -> "5 nodos". */
function con(n, singular, plural = `${singular}s`) {
  return `${numero.format(n)} ${n === 1 ? singular : plural}`;
}

/** Segundos legibles: "12.34 s", o "2 min 05.3 s" desde un minuto. */
function segundos(s) {
  if (s < 60) return `${decimal(s)} s`;
  const min = Math.floor(s / 60);
  return `${min} min ${decimal(s - 60 * min, 1).padStart(4, "0")} s`;
}

/** Tiempo de búsqueda: siempre en ms (lo pide la rúbrica) y, si pasa de un segundo, también en s o min. */
function milisegundos(ms, d = 2) {
  return ms < 1000 ? `${decimal(ms, d)} ms` : `${decimal(ms, d)} ms (${segundos(ms / 1000)})`;
}

export function textoResultado(clave) {
  return RESULTADOS[clave] ?? clave;
}

function tabla(filas) {
  const t = document.createElement("table");
  t.className = "metricas";
  for (const [etiqueta, valor, sub] of filas) {
    const tr = t.insertRow();
    if (sub) tr.className = "sub";
    const th = document.createElement("th");
    th.textContent = etiqueta;
    tr.appendChild(th);
    tr.insertCell().textContent = valor;
  }
  return t;
}

function poner(contenedor, nodo) {
  contenedor.replaceChildren(nodo);
}

function vacio(contenedor, texto) {
  const p = document.createElement("p");
  p.className = "vacio";
  p.textContent = texto;
  poner(contenedor, p);
}

/** Métricas de la corrida de medición (Tabla 4 del PDF). */
export function mostrarBusqueda(contenedor, medicion, configuracion) {
  if (!medicion) return vacio(contenedor, "Aún no hay resultados.");
  const nd = (v, f = (x) => numero.format(x)) => (v === null || v === undefined ? "—" : f(v));
  const filas = [
    ["Configuración", configuracion.etiqueta],
    ["Resultado", textoResultado(medicion.resultado)],
    ["Costo", nd(medicion.costo, (x) => con(x, "movimiento"))],
    ["Empujes", nd(medicion.empujes, (x) => con(x, "empuje"))],
    ["Nodos expandidos", nd(medicion.expandidos, (x) => con(x, "nodo"))],
    ["Nodos generados", nd(medicion.generados, (x) => con(x, "nodo"))],
    ["Memoria máxima", nd(medicion.memoria_max, (x) => con(x, "estado"))],
    // Qué tan rápido se ramifica la búsqueda: b* = 1 si va directo a la meta; más alto = explora más.
    ["Ramificación efectiva b*", nd(medicion.ramificacion_efectiva, (x) => `${decimal(x, 3)} hijos/nodo`)],
    ["Ramificación promedio (gen. / exp.)", nd(medicion.ramificacion_promedio, (x) => `${decimal(x, 2)} hijos/nodo`)],
    // Penetrancia: fracción de los nodos generados que forman parte de la solución.
    ["Penetrancia ℓ / N", nd(medicion.penetrancia, (x) => `${decimal(x, 4)} (${decimal(100 * x, 2)} %)`)],
  ];
  const reglas = Object.entries(medicion.descartados);
  filas.push(["Descartados", con(reglas.reduce((s, [, v]) => s + v, 0), "estado")]);
  for (const [regla, n] of reglas) filas.push([REGLAS[regla] ?? regla, con(n, "estado"), true]);
  filas.push(["Tiempo de búsqueda", milisegundos(medicion.tiempo_busqueda_ms)]);
  filas.push(["incluye preparación", milisegundos(medicion.tiempo_preparacion_ms, 3), true]);
  poner(contenedor, tabla(filas));
}

/** Métricas de animación, medidas en el navegador. */
export function mostrarAnimacion(contenedor, datos) {
  if (!datos) return vacio(contenedor, "Aún no hay animación.");
  const { tiempoMs, terminada, conSaltos, pasosMostrados, totalPasos, k, velocidad } = datos;
  let tiempo = "—";
  if (terminada) tiempo = `${segundos(tiempoMs / 1000)}${conSaltos ? " (con saltos)" : ""}`;
  else if (tiempoMs > 0) tiempo = `${segundos(tiempoMs / 1000)}…`;
  poner(contenedor, tabla([
    ["Tiempo de animación", tiempo],
    ["Pasos animados", `${numero.format(pasosMostrados)} de ${con(totalPasos, "paso")}`],
    ["Se muestra uno de cada", k > 1 ? `${k} pasos` : "1 paso (completo)"],
    ["Velocidad", `${numero.format(velocidad)} pasos/s`],
  ]));
}

/** Contadores del paso actual. */
export function mostrarContadores(elementos, paso) {
  elementos.porRevisar.textContent = numero.format(paso?.frontera ?? 0);
  elementos.revisados.textContent = numero.format(paso?.expandidos ?? 0);
  elementos.descartados.textContent = numero.format(paso?.descartados ?? 0);
}
