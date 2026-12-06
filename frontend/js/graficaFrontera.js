// Gráfica del tamaño de la frontera (por revisar) contra los estados revisados.
// Dibuja la serie completa en tenue y resalta hasta el paso actual.

const COLOR = { linea: "#2f6fde", relleno: "rgba(47, 111, 222, 0.12)", tenue: "#c9d6ee",
                ejes: "#9aa3b2", texto: "#5b6576", marca: "#d64545" };

export class GraficaFrontera {
  constructor(canvas) {
    this.canvas = canvas;
    this.ctx = canvas.getContext("2d");
    this.puntos = [];
    this.actual = -1;
    new ResizeObserver(() => this._ajustar()).observe(canvas);
  }

  /** pasos: [{ expandidos, frontera }]; x = revisados, y = por revisar. */
  setDatos(pasos) {
    this.puntos = pasos.map((p) => [p.expandidos, p.frontera]);
    this.maxX = Math.max(1, ...this.puntos.map((p) => p[0]));
    this.maxY = Math.max(1, ...this.puntos.map((p) => p[1]));
    this.actual = -1;
    this.dibujar(-1);
  }

  limpiar() { this.setDatos([]); }

  _ajustar() {
    const dpr = window.devicePixelRatio || 1;
    const { width, height } = this.canvas.getBoundingClientRect();
    if (!width || !height) return;
    this.ancho = width;
    this.alto = height;
    this.canvas.width = width * dpr;
    this.canvas.height = height * dpr;
    this.ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    this.dibujar(this.actual);
  }

  /** indice: hasta qué paso resaltar (-1 = ninguno; puntos.length - 1 = todos). */
  dibujar(indice) {
    this.actual = indice;
    const { ctx, ancho: w, alto: h } = this;
    if (!w) return;
    ctx.clearRect(0, 0, w, h);
    const m = { izq: 46, der: 10, arr: 10, aba: 24 };
    const X = (x) => m.izq + (x / this.maxX) * (w - m.izq - m.der);
    const Y = (y) => h - m.aba - (y / this.maxY) * (h - m.arr - m.aba);

    // Ejes y escala
    ctx.strokeStyle = COLOR.ejes;
    ctx.lineWidth = 1;
    ctx.beginPath();
    ctx.moveTo(m.izq, m.arr);
    ctx.lineTo(m.izq, h - m.aba);
    ctx.lineTo(w - m.der, h - m.aba);
    ctx.stroke();
    ctx.fillStyle = COLOR.texto;
    ctx.font = "11px system-ui, sans-serif";
    ctx.textAlign = "right";
    ctx.textBaseline = "middle";
    ctx.fillText(formato(this.maxY ?? 0), m.izq - 6, Y(this.maxY ?? 0));
    ctx.fillText("0", m.izq - 6, h - m.aba);
    ctx.textAlign = "center";
    ctx.textBaseline = "top";
    ctx.fillText("0", m.izq, h - m.aba + 5);
    ctx.fillText(formato(this.maxX ?? 0), w - m.der - 12, h - m.aba + 5);

    if (!this.puntos.length) {
      ctx.textBaseline = "middle";
      ctx.fillText("Sin datos", (w + m.izq) / 2, (h - m.aba) / 2);
      return;
    }

    // Serie completa, tenue
    this._linea(this.puntos, X, Y, COLOR.tenue, 1.5);

    // Hasta el paso actual, resaltada y con relleno
    const hasta = this.puntos.slice(0, indice + 1);
    if (hasta.length) {
      ctx.fillStyle = COLOR.relleno;
      ctx.beginPath();
      ctx.moveTo(X(hasta[0][0]), Y(0));
      for (const [x, y] of hasta) ctx.lineTo(X(x), Y(y));
      ctx.lineTo(X(hasta[hasta.length - 1][0]), Y(0));
      ctx.closePath();
      ctx.fill();
      this._linea(hasta, X, Y, COLOR.linea, 2);
      const [ux, uy] = hasta[hasta.length - 1];
      ctx.fillStyle = COLOR.marca;
      ctx.beginPath();
      ctx.arc(X(ux), Y(uy), 3.5, 0, Math.PI * 2);
      ctx.fill();
    }
  }

  _linea(puntos, X, Y, color, grosor) {
    const { ctx } = this;
    ctx.strokeStyle = color;
    ctx.lineWidth = grosor;
    ctx.beginPath();
    puntos.forEach(([x, y], i) => (i ? ctx.lineTo(X(x), Y(y)) : ctx.moveTo(X(x), Y(y))));
    ctx.stroke();
  }
}

const formato = (n) => new Intl.NumberFormat("es-MX").format(n);
