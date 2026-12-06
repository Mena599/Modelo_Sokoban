// Reproduce el registro de la corrida de visualización y después la ruta final.
//
// Línea de tiempo: primero los pasos de exploración (uno por expansión) y
// después los movimientos de la ruta. Mide el tiempo de animación de la
// exploración en el navegador: solo cuenta mientras se reproduce, y nunca se
// mezcla con el tiempo de búsqueda que mide Python.

const VELOCIDAD_RUTA = { min: 2, max: 10 }; // movimientos por segundo en la fase de ruta

export class Reproductor {
  /**
   * alCuadro(cuadro): se llama al cambiar de cuadro. cuadro = { fase, indice, total, dato }.
   * alTerminarExploracion({ tiempoMs, conSaltos }): una sola vez, al llegar al último paso de exploración.
   * alCambiarEstado(reproduciendo): para el botón de reproducir.
   */
  constructor({ alCuadro, alTerminarExploracion, alCambiarEstado }) {
    this.alCuadro = alCuadro;
    this.alTerminarExploracion = alTerminarExploracion;
    this.alCambiarEstado = alCambiarEstado;
    this.velocidad = 60; // pasos de exploración por segundo
    this._bucle = this._bucle.bind(this);
    this.cargar([], []);
  }

  /** pasos: registro compactado; ruta: estados de la ruta, empezando por el inicial. */
  cargar(pasos, ruta) {
    this.pausar();
    this.pasos = pasos;
    this.ruta = ruta;
    this.total = pasos.length + ruta.length;
    this.indice = 0;
    this.acumulado = 0;
    this.tiempoMs = 0;
    this.conSaltos = false;
    this.exploracionTerminada = pasos.length === 0;
    if (this.total) this._emitir();
  }

  get reproduciendo() { return this._reproduciendo === true; }

  reproducir() {
    if (!this.total || this.reproduciendo) return;
    if (this.indice >= this.total - 1) this.ir(0, false); // volver a empezar
    this._reproduciendo = true;
    this._anterior = performance.now();
    this.alCambiarEstado?.(true);
    requestAnimationFrame(this._bucle);
  }

  pausar() {
    if (!this._reproduciendo) return;
    this._reproduciendo = false;
    this.alCambiarEstado?.(false);
  }

  alternar() { this.reproduciendo ? this.pausar() : this.reproducir(); }

  /** Salto manual. Si se salta durante la exploración, el tiempo de animación ya no es completo. */
  ir(indice, manual = true) {
    if (!this.total) return;
    const nuevo = Math.max(0, Math.min(this.total - 1, indice));
    if (manual && !this.exploracionTerminada && nuevo !== this.indice) this.conSaltos = true;
    if (!manual && nuevo === 0) {
      this.tiempoMs = 0;
      this.conSaltos = false;
      this.exploracionTerminada = this.pasos.length === 0;
    }
    this.indice = nuevo;
    this.acumulado = 0;
    this._emitir();
  }

  avanzar(delta) { this.pausar(); this.ir(this.indice + delta); }
  irAlInicio() { this.pausar(); this.ir(0, false); }
  irAlFinal() { this.pausar(); this.ir(this.total - 1); }

  cuadro(indice = this.indice) {
    if (indice < this.pasos.length) {
      return { fase: "exploracion", indice, total: this.pasos.length, dato: this.pasos[indice] };
    }
    const j = indice - this.pasos.length;
    return { fase: "ruta", indice: j, total: this.ruta.length, dato: this.ruta[j] };
  }

  _velocidadActual() {
    if (this.indice < this.pasos.length) return this.velocidad;
    return Math.min(VELOCIDAD_RUTA.max, Math.max(VELOCIDAD_RUTA.min, this.velocidad));
  }

  _bucle(ahora) {
    if (!this._reproduciendo) return;
    const dt = Math.max(0, ahora - this._anterior);
    this._anterior = ahora;
    if (!this.exploracionTerminada) this.tiempoMs += dt;

    this.acumulado += (dt / 1000) * this._velocidadActual();
    const avance = Math.floor(this.acumulado);
    if (avance > 0) {
      this.acumulado -= avance;
      // No saltar de la exploración a la ruta en un solo cuadro: la ruta va a su propio ritmo.
      const limite = this.indice < this.pasos.length ? this.pasos.length - 1 : this.total - 1;
      const destino = Math.min(this.indice + avance, Math.max(limite, this.indice + 1), this.total - 1);
      this.indice = destino;
      this._emitir();
    }

    if (this.indice >= this.total - 1) {
      this.pausar();
      return;
    }
    requestAnimationFrame(this._bucle);
  }

  _emitir() {
    const c = this.cuadro();
    if (!this.exploracionTerminada && this.indice >= this.pasos.length - 1) {
      this.exploracionTerminada = true;
      this.alTerminarExploracion?.({ tiempoMs: this.tiempoMs, conSaltos: this.conSaltos });
    }
    this.alCuadro?.(c);
  }
}

/** Convierte la velocidad del control (0 a 100) en pasos por segundo, en escala logarítmica de 1 a 2 000. */
export function velocidadDesdeControl(valor) {
  return Math.round(Math.pow(10, (valor / 100) * Math.log10(2000)));
}
