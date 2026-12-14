"""Punto de entrada principal de la Agenda Telefónica Web (CPE01)."""

import os
import sys

# Asegura resolución correcta de módulos locales sin importar el directorio de ejecución
DIRECTORIO_CPE01 = os.path.dirname(os.path.abspath(__file__))
if DIRECTORIO_CPE01 not in sys.path:
    sys.path.insert(0, DIRECTORIO_CPE01)

from agenda import AgendaTelefonica
from excepciones import ErrorAgenda
from servidor_web import ServidorAgendaWeb


def main() -> None:
    """Inicializa la agenda y arranca la aplicación web."""
    try:
        agenda = AgendaTelefonica(capacidad_maxima=100)
        servidor = ServidorAgendaWeb(agenda=agenda, host="127.0.0.1", puerto=8080)
        servidor.iniciar(abrir_navegador=True)
    except ErrorAgenda as exc:
        print(f"Error de configuración en la agenda: {exc}")
    except OSError as exc:
        print(f"No se pudo iniciar el servidor web en el puerto 8080: {exc}")


if __name__ == "__main__":
    main()
