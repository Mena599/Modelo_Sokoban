// Tablero 2D en un canvas: dibuja el estado que se está expandiendo
// y, al final, la ruta de la solución con el recorrido del montacargas.

const COLORES = {
  // Tema almacén (los mismos tonos que las variables de estilo.css)
  pared: "#3a414b",
  paredLuz: "#4f5763",
  paredSombra: "#2b3038",
  suelo: "#e9e3d5",
  rejilla: "#d4cbb6",
  destino: "#2e9e5b",
  caja: "#c47a35",
  cajaBorde: "#7f4a19",
  cajaOk: "#2e9e5b",
  cajaOkBorde: "#1d6b3c",
  montacargas: "#ffc20e",
  montacargasBorde: "#5c4500",
  rastro: "#f08c2e",
};

const clave = ([f, c]) => `${f},${c}`;

export class Tablero2D {
  constructor(canvas, { tamMax = 72, tamMin = 26 } = {}) {
    this.canvas = canvas;
    this.ctx = canvas.getContext("2d");
    this.tamMax = tamMax;
    this.tamMin = tamMin;
    this.tablero = null;
    this.ultimo = null;
    new ResizeObserver(() => this._ajustar()).observe(canvas.parentElement);
  }

  /** tablero = { filas, columnas, paredes: [[f,c]], destinos: [[f,c]] } */
  setTablero(tablero) {
    this.tablero = tablero;
    this.paredes = new Set(tablero.paredes.map(clave));
    this.destinos = new Set(tablero.destinos.map(clave));
    this._ajustar();
  }

  _ajustar() {
    if (!this.tablero) return;
    const { filas, columnas } = this.tablero;
    // Se restan el relleno del marco y el borde de franjas del canvas (estilo.css).
    const ancho = (this.canvas.parentElement.clientWidth || 440) - 40;
    this.tam = Math.max(this.tamMin, Math.min(this.tamMax, Math.floor(ancho / columnas)));
    const dpr = window.devicePixelRatio || 1;
    this.canvas.width = columnas * this.tam * dpr;
    this.canvas.height = filas * this.tam * dpr;
    this.canvas.style.width = `${columnas * this.tam}px`;
    this.canvas.style.height = `${filas * this.tam}px`;
    this.ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    if (this.ultimo) this.dibujar(this.ultimo);
  }

  /**
   * estado = { montacargas: [f,c], cajas: [[f,c]], rastro?: [[f,c]] }
   * rastro: celdas por las que pasó el montacargas en la ruta final.
   */
  dibujar(estado) {
    this.ultimo = estado;
    if (!this.tablero) return;
    const { ctx, tam } = this;
    const { filas, columnas } = this.tablero;
    ctx.clearRect(0, 0, columnas * tam, filas * tam);

    for (let f = 0; f < filas; f++) {
      for (let c = 0; c < columnas; c++) {
        const x = c * tam, y = f * tam;
        if (this.paredes.has(`${f},${c}`)) {
          ctx.fillStyle = COLORES.pared;
          ctx.fillRect(x, y, tam, tam);
          // Bloque de acero con bisel: luz arriba e izquierda, sombra abajo y derecha.
          const b = Math.max(2, tam * 0.06);
          ctx.fillStyle = COLORES.paredLuz;
          ctx.fillRect(x, y, tam, b);
          ctx.fillRect(x, y, b, tam);
          ctx.fillStyle = COLORES.paredSombra;
          ctx.fillRect(x, y + tam - b, tam, b);
          ctx.fillRect(x + tam - b, y, b, tam);
        } else {
          ctx.fillStyle = COLORES.suelo;
          ctx.fillRect(x, y, tam, tam);
          ctx.strokeStyle = COLORES.rejilla;
          ctx.lineWidth = 1;
          ctx.strokeRect(x + 0.5, y + 0.5, tam - 1, tam - 1);
        }
      }
    }

    for (const k of this.destinos) this._destino(...k.split(",").map(Number));

    if (estado.rastro?.length) {
      ctx.fillStyle = COLORES.rastro;
      for (const [f, c] of estado.rastro) {
        ctx.beginPath();
        ctx.arc(c * tam + tam / 2, f * tam + tam / 2, tam * 0.12, 0, Math.PI * 2);
        ctx.fill();
      }
    }

    for (const caja of estado.cajas ?? []) this._caja(caja);
    if (estado.montacargas) this._montacargas(estado.montacargas);
  }

  _destino(f, c) {
    const { ctx, tam } = this;
    const cx = c * tam + tam / 2, cy = f * tam + tam / 2;
    ctx.strokeStyle = COLORES.destino;
    ctx.lineWidth = Math.max(2, tam * 0.06);
    ctx.setLineDash([tam * 0.1, tam * 0.08]);
    ctx.beginPath();
    ctx.arc(cx, cy, tam * 0.3, 0, Math.PI * 2);
    ctx.stroke();
    ctx.setLineDash([]);
  }

  _caja([f, c]) {
    const { ctx, tam } = this;
    const enDestino = this.destinos.has(`${f},${c}`);
    const m = tam * 0.12, x = c * tam + m, y = f * tam + m, l = tam - 2 * m;
    ctx.fillStyle = enDestino ? COLORES.cajaOk : COLORES.caja;
    ctx.strokeStyle = enDestino ? COLORES.cajaOkBorde : COLORES.cajaBorde;
    ctx.lineWidth = Math.max(2, tam * 0.05);
    redondeado(ctx, x, y, l, l, tam * 0.1);
    ctx.fill();
    ctx.stroke();
    // Cruz de la caja de madera
    ctx.beginPath();
    ctx.moveTo(x + l * 0.22, y + l * 0.22);
    ctx.lineTo(x + l * 0.78, y + l * 0.78);
    ctx.moveTo(x + l * 0.78, y + l * 0.22);
    ctx.lineTo(x + l * 0.22, y + l * 0.78);
    ctx.stroke();
  }

  _montacargas([f, c]) {
    const { ctx, tam } = this;
    const cx = c * tam + tam / 2, cy = f * tam + tam / 2;
    ctx.fillStyle = COLORES.montacargas;
    ctx.strokeStyle = COLORES.montacargasBorde;
    ctx.lineWidth = Math.max(2, tam * 0.05);
    ctx.beginPath();
    ctx.arc(cx, cy, tam * 0.32, 0, Math.PI * 2);
    ctx.fill();
    ctx.stroke();
    ctx.fillStyle = COLORES.montacargasBorde;
    ctx.font = `700 ${Math.round(tam * 0.32)}px system-ui, sans-serif`;
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.fillText("M", cx, cy + 1);
  }
}

function redondeado(ctx, x, y, w, h, r) {
  ctx.beginPath();
  ctx.moveTo(x + r, y);
  ctx.arcTo(x + w, y, x + w, y + h, r);
  ctx.arcTo(x + w, y + h, x, y + h, r);
  ctx.arcTo(x, y + h, x, y, r);
  ctx.arcTo(x, y, x + w, y, r);
  ctx.closePath();
}
