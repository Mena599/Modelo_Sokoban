// Tabla de traza, como la de clase: Paso | Nodo actual | Lista abierta | Lista cerrada | Descartados | Ruta final y costo.
// Solo dibuja lo que manda el backend (visualizacion.traza, ver backend/nucleo/traza.py).
// Cada fila corresponde al paso del reproductor con el mismo índice.

const numero = new Intl.NumberFormat("es-MX");

function escapar(t) {
  return String(t).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
}

function valor(x) {
  return x === null || x === undefined ? "—" : x;
}

// "M(4,2) B{(3,2),(4,1)}": cada parte sin cortes, pero B{…} puede bajar de línea si falta espacio.
function partes(t) {
  return String(t).split(" ").map((p) => `<span class="np">${escapar(p)}</span>`).join(" ");
}

function nodoHTML(n) {
  // Espacio entre nodo y g/h/f: si no cabe en una línea, g/h/f baja a la siguiente.
  const h = n.h === null || n.h === undefined ? "" : ` h=${n.h}`;
  return `<span class="nodo">${partes(n.nodo)}</span> `
    + `<span class="ghf">g=${valor(n.g)}${h} <b>f=${valor(n.f)}</b></span>`;
}

const REGLAS = { esquina: "esquina", estatica: "estática", h_inf: "h = ∞" };

function descartadosHTML(d) {
  const acum = `<div class="acumulado">acumulados: ${numero.format(d.acumulado)}</div>`;
  if (!d.total_paso) return `<span class="vacia">—</span>${acum}`;
  const nodos = d.nodos.map((n) => `<li><span class="nodo">${partes(n.nodo)}</span> `
    + `<span class="regla regla-${escapar(n.regla)}">${REGLAS[n.regla] ?? escapar(n.regla)}</span></li>`).join("");
  const mas = d.mas ? `<li class="mas">y ${numero.format(d.mas)} más</li>` : "";
  return `<div class="total">${numero.format(d.total_paso)} en este paso</div><ul>${nodos}${mas}</ul>${acum}`;
}

function filaHTML(f, i) {
  const ab = f.lista_abierta;
  const abiertos = ab.nodos.map((n) => `<li>${nodoHTML(n)}</li>`).join("");
  const mas = ab.mas ? `<li class="mas">y ${numero.format(ab.mas)} más</li>` : "";
  const ce = f.lista_cerrada;
  const ultimos = ce.ultimos.slice().reverse().map((n) => `<li><span class="nodo">${partes(n)}</span></li>`).join("");
  return `<tr data-i="${i}">`
    + `<td class="paso">${numero.format(f.paso)}</td>`
    + `<td class="actual">${nodoHTML(f)}</td>`
    + `<td><div class="total">${numero.format(ab.total)} ${ab.total === 1 ? "nodo" : "nodos"}</div>`
    + (ab.total ? `<ol>${abiertos}${mas}</ol>` : "") + `</td>`
    + `<td><div class="total">${numero.format(ce.total)} ${ce.total === 1 ? "nodo" : "nodos"}</div>`
    + (ce.total ? `<ul>${ultimos}${ce.total > ce.ultimos.length ? '<li class="mas">…</li>' : ""}</ul>` : "")
    + `</td><td class="descartes">${descartadosHTML(f.descartados)}</td><td class="vacia">—</td></tr>`;
}

function notaFinal(fin) {
  if (fin.inicial_descartado) {
    return `El estado inicial se descartó (${REGLAS[fin.inicial_descartado] ?? escapar(fin.inicial_descartado)}): `
      + "la heurística detecta que no hay solución sin expandir ningún nodo.";
  }
  return fin.costo === null ? "La búsqueda terminó sin llegar a la meta." : "Meta alcanzada: todas las cajas en su destino.";
}

function finalHTML(fin, i) {
  const flechas = fin.movimientos.length
    ? fin.movimientos.map((m) => `<span class="${m.empuje ? "empuje" : ""}">${m.flecha}</span>`).join(" ")
    : `<span class="sin-solucion">${escapar(fin.texto)}</span>`;
  const costo = fin.costo === null ? "" : `<div class="costo">Costo = ${numero.format(fin.costo)} ${fin.costo === 1 ? "movimiento" : "movimientos"} · ${numero.format(fin.empujes)} ${fin.empujes === 1 ? "empuje" : "empujes"}</div>`;
  return `<tr class="final" data-i="${i}"><td class="paso">Fin</td>`
    + `<td class="nota-final">${notaFinal(fin)}</td>`
    + `<td colspan="4" class="ruta-final">${costo}<div class="flechas">${flechas}</div></td></tr>`;
}

export class TablaTraza {
  /** contenedor: elemento con scroll; nota: párrafo para avisos; alElegir(i) al hacer clic en una fila. */
  constructor(contenedor, nota, alElegir) {
    this.contenedor = contenedor;
    this.nota = nota;
    this.cuerpo = contenedor.querySelector("tbody");
    this.filas = [];
    this.final = null;
    this.actual = -1;
    this.cuerpo.addEventListener("click", (e) => {
      const tr = e.target.closest("tr[data-i]");
      if (tr) alElegir(Number(tr.dataset.i));
    });
  }

  limpiar() {
    this.cuerpo.innerHTML = '<tr><td colspan="6" class="vacio">Ejecuta una búsqueda para ver la traza.</td></tr>';
    this.filas = [];
    this.final = null;
    this.actual = -1;
    this.nota.textContent = "";
  }

  /** traza: visualizacion.traza del backend. */
  setTraza(traza) {
    const html = traza.filas.map(filaHTML).join("") + finalHTML(traza.final, traza.filas.length);
    this.cuerpo.innerHTML = html || '<tr><td colspan="6" class="vacio">No se expandió ningún nodo.</td></tr>';
    this.filas = Array.from(this.cuerpo.querySelectorAll("tr[data-i]"));
    this.final = this.cuerpo.querySelector("tr.final");
    this.mostrarFinal(false);
    this.actual = -1;
    const base = `Lista abierta: los ${traza.max_abierta} primeros en salir, sin entradas obsoletas. `
      + `Lista cerrada: total y los ${traza.max_cerrada} más recientes. `
      + "Descartados: sucesores que ese paso eliminó y la regla (esquina → estática → h = ∞).";
    this.nota.textContent = traza.recortado
      ? `${base} Registro recortado: se muestra uno de cada ${traza.k} pasos (${numero.format(traza.filas.length)} de ${numero.format(traza.total_pasos)}); las listas siguen siendo exactas.`
      : base;
  }

  /** La fila final (ruta y costo) se muestra solo al terminar la exploración. */
  mostrarFinal(si) {
    if (this.final) this.final.hidden = !si;
  }

  /** Resalta la fila i (índice del reproductor) y la desplaza dentro de la tabla, sin mover la página. */
  resaltar(i) {
    if (i === this.actual) return;
    this.filas[this.actual]?.classList.remove("resaltada");
    this.actual = i;
    const tr = this.filas[i];
    if (!tr || tr.hidden) return;
    tr.classList.add("resaltada");
    const c = this.contenedor;
    const cabecera = c.querySelector("thead")?.offsetHeight ?? 0;
    // Si no se ve completa, se alinea por arriba: así siempre se ven el paso y el nodo actual.
    const fuera = tr.offsetTop < c.scrollTop + cabecera
      || tr.offsetTop + tr.offsetHeight > c.scrollTop + c.clientHeight;
    if (fuera) c.scrollTop = tr.offsetTop - cabecera;
  }
}
