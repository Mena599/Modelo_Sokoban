// Escena 3D con Three.js: SOLO reproduce la solución final (la exploración se ve en 2D).
// Se carga de forma diferida desde main.js, así que si WebGL falla el resto sigue funcionando.

import * as THREE from "three";
import { OrbitControls } from "../vendor/three/OrbitControls.js";

const COLORES = {
  suelo: 0xe9e3d5, pared: 0x3a414b, destino: 0x2e9e5b,
  caja: 0xc47a35, cajaOk: 0x2e9e5b, cuerpo: 0xffc20e, mastil: 0x2b3038, fondo: 0xd9d4c8,
};
const DURACION_MOVIMIENTO = 0.28; // segundos por movimiento
const ANGULO = { arriba: Math.PI, abajo: 0, izquierda: -Math.PI / 2, derecha: Math.PI / 2 };

/**
 * Crea la escena dentro de `contenedor`.
 * tablero: { filas, columnas, paredes, destinos, montacargas, cajas }
 * camino: [{ direccion, empuje, montacargas, cajas }]
 * alAvanzar(i, total): para mostrar el progreso.
 * Devuelve { reproducir, pausar, reiniciar, reproduciendo, destruir }.
 */
export function crearEscena3D(contenedor, tablero, camino, alAvanzar) {
  const { filas, columnas } = tablero;
  const centro = (f, c) => new THREE.Vector3(c - columnas / 2 + 0.5, 0, f - filas / 2 + 0.5);
  const destinos = new Set(tablero.destinos.map(([f, c]) => `${f},${c}`));

  // --- Escena, cámara, luces -----------------------------------------------
  const escena = new THREE.Scene();
  escena.background = new THREE.Color(COLORES.fondo);

  const ancho = contenedor.clientWidth, alto = contenedor.clientHeight;
  const camara = new THREE.PerspectiveCamera(45, ancho / alto, 0.1, 100);
  const lado = Math.max(filas, columnas);
  camara.position.set(0, lado * 1.45, lado * 0.8);

  const render = new THREE.WebGLRenderer({ antialias: true });
  render.setPixelRatio(window.devicePixelRatio || 1);
  render.setSize(ancho, alto);
  render.shadowMap.enabled = true;
  contenedor.replaceChildren(render.domElement);

  const controles = new OrbitControls(camara, render.domElement);
  controles.target.set(0, 0, 0);
  controles.enableDamping = true;
  controles.maxPolarAngle = Math.PI / 2.1;
  controles.update();

  escena.add(new THREE.HemisphereLight(0xffffff, 0x8899aa, 1.6));
  const sol = new THREE.DirectionalLight(0xffffff, 1.8);
  sol.position.set(-lado * 0.6, lado * 1.4, lado * 0.8);
  sol.castShadow = true;
  sol.shadow.mapSize.set(1024, 1024);
  Object.assign(sol.shadow.camera, { left: -lado, right: lado, top: lado, bottom: -lado });
  escena.add(sol);

  // --- Almacén ---------------------------------------------------------------
  const geometrias = [], materiales = [];
  const geo = (g) => (geometrias.push(g), g);
  const mat = (m) => (materiales.push(m), m);

  const sueloGeo = geo(new THREE.BoxGeometry(0.98, 0.1, 0.98));
  const sueloMat = mat(new THREE.MeshStandardMaterial({ color: COLORES.suelo }));
  const paredGeo = geo(new THREE.BoxGeometry(1, 0.6, 1));
  const paredMat = mat(new THREE.MeshStandardMaterial({ color: COLORES.pared }));
  const paredes = new Set(tablero.paredes.map(([f, c]) => `${f},${c}`));
  for (let f = 0; f < filas; f++) {
    for (let c = 0; c < columnas; c++) {
      const p = centro(f, c);
      if (paredes.has(`${f},${c}`)) {
        const m = new THREE.Mesh(paredGeo, paredMat);
        m.position.set(p.x, 0.3, p.z);
        m.castShadow = m.receiveShadow = true;
        escena.add(m);
      } else {
        const m = new THREE.Mesh(sueloGeo, sueloMat);
        m.position.set(p.x, -0.05, p.z);
        m.receiveShadow = true;
        escena.add(m);
      }
    }
  }

  const destinoGeo = geo(new THREE.RingGeometry(0.28, 0.4, 32));
  const destinoMat = mat(new THREE.MeshBasicMaterial({ color: COLORES.destino, side: THREE.DoubleSide }));
  for (const [f, c] of tablero.destinos) {
    const m = new THREE.Mesh(destinoGeo, destinoMat);
    const p = centro(f, c);
    m.rotation.x = -Math.PI / 2;
    m.position.set(p.x, 0.005, p.z);
    escena.add(m);
  }

  // --- Cajas -------------------------------------------------------------------
  const cajaGeo = geo(new THREE.BoxGeometry(0.72, 0.72, 0.72));
  const cajaMat = mat(new THREE.MeshStandardMaterial({ color: COLORES.caja }));
  const cajaOkMat = mat(new THREE.MeshStandardMaterial({ color: COLORES.cajaOk }));
  const cajas = new Map(); // "f,c" -> mesh
  function ponerCajas(lista) {
    for (const m of cajas.values()) escena.remove(m);
    cajas.clear();
    for (const [f, c] of lista) {
      const m = new THREE.Mesh(cajaGeo, destinos.has(`${f},${c}`) ? cajaOkMat : cajaMat);
      const p = centro(f, c);
      m.position.set(p.x, 0.36, p.z);
      m.castShadow = m.receiveShadow = true;
      escena.add(m);
      cajas.set(`${f},${c}`, m);
    }
  }

  // --- Montacargas ----------------------------------------------------------------
  const montacargas = new THREE.Group();
  const cuerpoMat = mat(new THREE.MeshStandardMaterial({ color: COLORES.cuerpo }));
  const mastilMat = mat(new THREE.MeshStandardMaterial({ color: COLORES.mastil }));
  const cuerpo = new THREE.Mesh(geo(new THREE.BoxGeometry(0.55, 0.35, 0.5)), cuerpoMat);
  cuerpo.position.set(0, 0.25, -0.05);
  const cabina = new THREE.Mesh(geo(new THREE.BoxGeometry(0.4, 0.3, 0.3)), cuerpoMat);
  cabina.position.set(0, 0.55, -0.1);
  const mastil = new THREE.Mesh(geo(new THREE.BoxGeometry(0.5, 0.7, 0.06)), mastilMat);
  mastil.position.set(0, 0.42, 0.22);
  const horquillaGeo = geo(new THREE.BoxGeometry(0.07, 0.04, 0.28));
  const h1 = new THREE.Mesh(horquillaGeo, mastilMat);
  const h2 = new THREE.Mesh(horquillaGeo, mastilMat);
  h1.position.set(-0.13, 0.08, 0.38);
  h2.position.set(0.13, 0.08, 0.38);
  for (const parte of [cuerpo, cabina, mastil, h1, h2]) {
    parte.castShadow = true;
    montacargas.add(parte);
  }
  escena.add(montacargas);

  // --- Animación de la ruta ---------------------------------------------------------
  // estados[0] es el inicial; estados[i] el resultado del movimiento i.
  const estados = [{ montacargas: tablero.montacargas, cajas: tablero.cajas, direccion: "abajo" }, ...camino];
  let i = 0;          // estado mostrado
  let t = 0;          // fracción del movimiento i -> i + 1
  let reproduciendo = true;
  let anguloActual = 0;

  function colocar(estado) {
    const p = centro(...estado.montacargas);
    montacargas.position.set(p.x, 0, p.z);
    ponerCajas(estado.cajas);
  }

  function reiniciar() {
    i = 0;
    t = 0;
    anguloActual = ANGULO[estados[1]?.direccion ?? "abajo"];
    montacargas.rotation.y = anguloActual;
    colocar(estados[0]);
    alAvanzar?.(0, camino.length);
  }

  function interpolar(a, b, s) {
    // Montacargas
    const pa = centro(...a.montacargas), pb = centro(...b.montacargas);
    montacargas.position.lerpVectors(pa, pb, s);
    const objetivo = ANGULO[b.direccion];
    let d = objetivo - anguloActual;
    d = Math.atan2(Math.sin(d), Math.cos(d)); // giro corto
    montacargas.rotation.y = anguloActual + d * Math.min(1, s * 3);
    // Caja empujada: la que está en la celda a la que entra el montacargas
    if (b.empuje) {
      const caja = cajas.get(`${b.montacargas[0]},${b.montacargas[1]}`);
      if (caja) {
        const [df, dc] = [b.montacargas[0] - a.montacargas[0], b.montacargas[1] - a.montacargas[1]];
        const desde = centro(...b.montacargas), hasta = centro(b.montacargas[0] + df, b.montacargas[1] + dc);
        caja.position.lerpVectors(desde, hasta, s);
        caja.position.y = 0.36;
      }
    }
  }

  const reloj = new THREE.Clock();
  let activo = true;
  function cuadro() {
    if (!activo) return;
    const dt = Math.min(reloj.getDelta(), 0.1);
    if (reproduciendo && i < estados.length - 1) {
      t += dt / DURACION_MOVIMIENTO;
      if (t >= 1) {
        i += 1;
        t = 0;
        anguloActual = ANGULO[estados[i].direccion];
        montacargas.rotation.y = anguloActual;
        colocar(estados[i]);
        alAvanzar?.(i, camino.length);
      } else {
        interpolar(estados[i], estados[i + 1], t);
      }
    }
    controles.update();
    render.render(escena, camara);
    requestAnimationFrame(cuadro);
  }

  function redimensionar() {
    const w = contenedor.clientWidth, h = contenedor.clientHeight;
    if (!w || !h) return;
    camara.aspect = w / h;
    camara.updateProjectionMatrix();
    render.setSize(w, h);
  }
  const observador = new ResizeObserver(redimensionar);
  observador.observe(contenedor);

  reiniciar();
  requestAnimationFrame(cuadro);

  return {
    reproducir() { if (i >= estados.length - 1) reiniciar(); reproduciendo = true; },
    pausar() { reproduciendo = false; },
    reiniciar() { reiniciar(); reproduciendo = true; },
    get reproduciendo() { return reproduciendo && i < estados.length - 1; },
    destruir() {
      activo = false;
      observador.disconnect();
      controles.dispose();
      for (const g of geometrias) g.dispose();
      for (const m of materiales) m.dispose();
      render.dispose();
      contenedor.replaceChildren();
    },
  };
}
