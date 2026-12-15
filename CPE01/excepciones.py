"""Excepciones personalizadas para la Agenda Telefónica."""


class ErrorAgenda(Exception):
    """Excepción base para los errores controlados de la agenda."""


class ErrorValidacionAgenda(ErrorAgenda, ValueError):
    """Se lanza cuando un dato ingresado no cumple las reglas de validación."""


class AgendaLlenaError(ErrorAgenda):
    """Se lanza cuando el vector de contactos alcanza su capacidad máxima."""


class ContactoDuplicadoError(ErrorAgenda):
    """Se lanza al intentar registrar un número telefónico ya existente."""


class CriterioInvalidoError(ErrorAgenda, ValueError):
    """Se lanza cuando el criterio o valor de consulta no es válido."""


class ContactoNoEncontradoError(ErrorAgenda, IndexError):
    """Se lanza cuando el índice de contacto solicitado no existe en el vector."""
