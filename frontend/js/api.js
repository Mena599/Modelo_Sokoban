// Llamadas al backend. El frontend no tiene lógica de búsqueda: solo pide datos.

async function pedir(url, opciones = {}) {
  let respuesta;
  try {
    respuesta = await fetch(url, opciones);
  } catch {
    throw new Error("No hay conexión con el servidor. ¿Sigue corriendo python run.py?");
  }
  let datos = null;
  try {
    datos = await respuesta.json();
  } catch {
    // respuesta sin JSON
  }
  if (!respuesta.ok) {
    throw new Error(datos?.error ?? `Error ${respuesta.status} del servidor.`);
  }
  return datos;
}

/** { facil: [{id, nivel, nombre}], medio: [...], dificil: [...] } */
export function obtenerEscenarios() {
  return pedir("/api/escenarios");
}

/** Tablero de un escenario: filas, columnas, paredes, destinos, montacargas, cajas, texto. */
export function obtenerEscenario(id) {
  return pedir(`/api/escenarios/${id}`);
}

/** { medidas: [...], referencia: [...], opciones: {...}, max_pasos } */
export function obtenerConfiguraciones() {
  return pedir("/api/configuraciones");
}

/**
 * Ejecuta la búsqueda. cuerpo = { escenario | texto, configuracion, max_pasos? }.
 * Respuesta: { escenario, configuracion, medicion, visualizacion }.
 */
export function ejecutar(cuerpo) {
  return pedir("/api/ejecutar", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(cuerpo),
  });
}
