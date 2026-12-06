"""Arranca el servidor y abre la interfaz en el navegador.

    python run.py                  # http://localhost:5000
    python run.py --puerto 8000
    python run.py --sin-navegador
"""

import argparse
import threading
import webbrowser

from backend.app import crear_app


def main() -> None:
    parser = argparse.ArgumentParser(description="Sokoban: búsqueda con restricciones")
    parser.add_argument("--puerto", type=int, default=5000)
    parser.add_argument("--sin-navegador", action="store_true", help="no abrir el navegador")
    args = parser.parse_args()

    url = f"http://localhost:{args.puerto}"
    if not args.sin_navegador:
        threading.Timer(1.0, webbrowser.open, args=(url,)).start()
    print(f"Servidor en {url}  (Ctrl+C para detener)")
    # threaded=True: una búsqueda larga no bloquea las demás peticiones.
    crear_app().run(host="127.0.0.1", port=args.puerto, threaded=True, debug=False)


if __name__ == "__main__":
    main()
