"""Definición del registro encapsulado Contacto y sus conversiones de tipo."""

import re
from excepciones import ErrorValidacionAgenda


# Vectores paralelos constantes (sin uso de diccionarios ni conjuntos)
CODIGOS_CATEGORIA = ["F", "T", "O"]
NOMBRES_CATEGORIA = ["Familia", "Trabajo", "Otro"]


class Contacto:
    """Registro (estructura) encapsulado que representa un contacto telefónico.

    Atributos encapsulados según su naturaleza de datos:
    - Texto (str): __nombres, __telefono, __correo, __categoria
    - Carácter (str de longitud 1): __codigo_categoria ('F'/'T'/'O'), __inicial
    - Entero (int): __edad
    - Lógico (bool): __favorito
    """

    def __init__(
        self,
        nombres: str,
        telefono: str,
        correo: str,
        codigo_categoria: str,
        edad: str | int,
        favorito: str | bool,
    ) -> None:
        self.nombres = nombres
        self.telefono = telefono
        self.correo = correo
        self.codigo_categoria = codigo_categoria
        self.edad = edad
        self.favorito = favorito

    @property
    def nombres(self) -> str:
        return self.__nombres

    @nombres.setter
    def nombres(self, valor: str) -> None:
        texto = str(valor).strip()
        if len(texto) < 2:
            raise ErrorValidacionAgenda(
                "El nombre debe tener al menos 2 caracteres."
            )
        if not re.fullmatch(r"[A-Za-zÁÉÍÓÚáéíóúÑñÜü\s]+", texto):
            raise ErrorValidacionAgenda(
                "El nombre solo debe contener letras y espacios."
            )
        # Normaliza espacios múltiples entre palabras
        self.__nombres: str = " ".join(texto.split())
        # Dato de tipo carácter (longitud 1): inicial del nombre
        self.__inicial: str = self.__nombres[0].upper()

    @property
    def inicial(self) -> str:
        """Retorna el carácter inicial del contacto (longitud 1)."""
        return self.__inicial

    @property
    def telefono(self) -> str:
        return self.__telefono

    @telefono.setter
    def telefono(self, valor: str) -> None:
        texto = str(valor).strip()
        if not texto.isdigit():
            raise ErrorValidacionAgenda(
                "El número telefónico debe contener únicamente dígitos numéricos."
            )
        if len(texto) < 7 or len(texto) > 10:
            raise ErrorValidacionAgenda(
                "El número telefónico debe tener entre 7 y 10 dígitos."
            )
        self.__telefono: str = texto

    @property
    def correo(self) -> str:
        return self.__correo

    @correo.setter
    def correo(self, valor: str) -> None:
        texto = str(valor).strip().lower()
        if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[A-Za-z]{2,}", texto):
            raise ErrorValidacionAgenda(
                "El correo electrónico no tiene un formato válido (ej. nombre@dominio.com)."
            )
        self.__correo: str = texto

    @property
    def codigo_categoria(self) -> str:
        """Carácter identificador de categoría: 'F', 'T' u 'O'."""
        return self.__codigo_categoria

    @codigo_categoria.setter
    def codigo_categoria(self, valor: str) -> None:
        texto = str(valor).strip().upper()
        # Si llega el nombre completo ("Familia", "Trabajo", "Otro"), toma el código correspondiente
        indice = self._buscar_indice_categoria_por_nombre(texto)
        if indice != -1:
            caracter = CODIGOS_CATEGORIA[indice]
        else:
            caracter = texto

        if len(caracter) != 1:
            raise ErrorValidacionAgenda(
                "El código de categoría debe ser un solo carácter: 'F', 'T' u 'O'."
            )

        indice_codigo = self._buscar_indice_por_codigo(caracter)
        if indice_codigo == -1:
            raise ErrorValidacionAgenda(
                "Categoría inválida. Use 'F' (Familia), 'T' (Trabajo) u 'O' (Otro)."
            )

        self.__codigo_categoria: str = caracter
        self.__categoria: str = NOMBRES_CATEGORIA[indice_codigo]

    @property
    def categoria(self) -> str:
        return self.__categoria

    @property
    def indice_categoria(self) -> int:
        """Retorna el índice entero (0, 1 o 2) para indexar vectores y matrices."""
        return self._buscar_indice_por_codigo(self.__codigo_categoria)

    @property
    def edad(self) -> int:
        return self.__edad

    @edad.setter
    def edad(self, valor: str | int) -> None:
        # Conversión explícita de texto/entrada a entero (int)
        try:
            if isinstance(valor, bool):
                raise ValueError
            edad_entera = int(str(valor).strip())
        except (ValueError, TypeError) as exc:
            raise ErrorValidacionAgenda(
                "La edad debe ser un número entero válido."
            ) from exc

        if edad_entera < 1 or edad_entera > 120:
            raise ErrorValidacionAgenda(
                "La edad debe estar comprendida entre 1 y 120 años."
            )
        self.__edad: int = edad_entera

    @property
    def favorito(self) -> bool:
        return self.__favorito

    @favorito.setter
    def favorito(self, valor: str | bool) -> None:
        self.__favorito: bool = self.convertir_a_logico(valor)

    @property
    def codigo_favorito(self) -> str:
        """Retorna representación en carácter ('S' o 'N') del booleano favorito."""
        return "S" if self.__favorito else "N"

    @staticmethod
    def convertir_a_logico(valor: str | bool) -> bool:
        """Convierte explícitamente una entrada carácter/texto a dato lógico (bool)."""
        if isinstance(valor, bool):
            return valor
        texto = str(valor).strip().upper()
        if texto in ("S", "SI", "SÍ", "TRUE", "1"):
            return True
        if texto in ("N", "NO", "FALSE", "0"):
            return False
        raise ErrorValidacionAgenda(
            "La condición de favorito debe ser un carácter válido: 'S' (Sí) o 'N' (No)."
        )

    @staticmethod
    def _buscar_indice_por_codigo(codigo: str) -> int:
        for i in range(len(CODIGOS_CATEGORIA)):
            if CODIGOS_CATEGORIA[i] == codigo:
                return i
        return -1

    @staticmethod
    def _buscar_indice_categoria_por_nombre(nombre_upper: str) -> int:
        for i in range(len(NOMBRES_CATEGORIA)):
            if NOMBRES_CATEGORIA[i].upper() == nombre_upper:
                return i
        return -1

    def a_vector_fila(self) -> list[str]:
        """Convierte el registro en un vector de texto para visualización tabular o CSV."""
        return [
            self.__inicial,
            self.__nombres,
            self.__telefono,
            self.__correo,
            self.__codigo_categoria,
            self.__categoria,
            str(self.__edad),
            self.codigo_favorito,
        ]
