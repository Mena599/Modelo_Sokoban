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
    ["Costo (movimientos)", nd(medicion.costo)],
    ["Empujes", nd(medicion.empujes)],
    ["Nodos expandidos", nd(medicion.expandidos)],
    ["Nodos generados", nd(medicion.generados)],
    ["Memoria máxima (estados)", nd(medicion.memoria_max)],
    // Qué tan rápido se ramifica la búsqueda: b* = 1 si va directo a la meta; más alto = explora más.
    ["Ramificación efectiva b*", nd(medicion.ramificacion_efectiva, (x) => decimal(x, 3))],
    ["Ramificación promedio (gen. / exp.)", nd(medicion.ramificacion_promedio, (x) => decimal(x, 2))],
    ["Penetrancia ℓ / N", nd(medicion.penetrancia, (x) => decimal(x, 4))],
  ];
  const reglas = Object.entries(medicion.descartados);
  filas.push(["Descartados", numero.format(reglas.reduce((s, [, v]) => s + v, 0))]);
  for (const [regla, n] of reglas) filas.push([REGLAS[regla] ?? regla, numero.format(n), true]);
  filas.push(["Tiempo de búsqueda", `${decimal(medicion.tiempo_busqueda_ms)} ms`]);
  filas.push(["incluye preparación", `${decimal(medicion.tiempo_preparacion_ms, 3)} ms`, true]);
  poner(contenedor, tabla(filas));
}

/** Métricas de animación, medidas en el navegador. */
export function mostrarAnimacion(contenedor, datos) {
  if (!datos) return vacio(contenedor, "Aún no hay animación.");
  const { tiempoMs, terminada, conSaltos, pasosMostrados, totalPasos, k, velocidad } = datos;
  let tiempo = "—";
  if (terminada) tiempo = `${decimal(tiempoMs / 1000)} s${conSaltos ? " (con saltos)" : ""}`;
  else if (tiempoMs > 0) tiempo = `${decimal(tiempoMs / 1000)} s…`;
  poner(contenedor, tabla([
    ["Tiempo de animación", tiempo],
    ["Pasos animados", `${numero.format(pasosMostrados)} de ${numero.format(totalPasos)}`],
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
