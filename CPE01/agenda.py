"""Lógica de negocio de la Agenda Telefónica usando vectores, matrices y registros."""

import csv
import os
from contacto import CODIGOS_CATEGORIA, NOMBRES_CATEGORIA, Contacto
from excepciones import (
    AgendaLlenaError,
    ContactoDuplicadoError,
    ContactoNoEncontradoError,
    CriterioInvalidoError,
    ErrorValidacionAgenda,
)


class ReporteResumen:
    """Registro encapsulado para el reporte estadístico de la agenda.

    Contiene la matriz 3x2 (Categoría x Condición de Favorito), vectores de
    totales y métricas reales (float) como promedio de edad y porcentajes.
    """

    def __init__(
        self,
        matriz_conteo: list[list[int]],
        totales_categoria: list[int],
        totales_favorito: list[int],
        total_contactos: int,
        promedio_edad: float,
        porcentaje_favoritos: float,
        porcentajes_categoria: list[float],
    ) -> None:
        self.__matriz_conteo: list[list[int]] = matriz_conteo
        self.__totales_categoria: list[int] = totales_categoria
        self.__totales_favorito: list[int] = totales_favorito
        self.__total_contactos: int = total_contactos
        self.__promedio_edad: float = promedio_edad
        self.__porcentaje_favoritos: float = porcentaje_favoritos
        self.__porcentajes_categoria: list[float] = porcentajes_categoria

    @property
    def matriz_conteo(self) -> list[list[int]]:
        """Matriz 3x2: filas=[Familia, Trabajo, Otro], cols=[No favorito, Favorito]."""
        return [
            [self.__matriz_conteo[i][0], self.__matriz_conteo[i][1]]
            for i in range(len(self.__matriz_conteo))
        ]

    @property
    def totales_categoria(self) -> list[int]:
        return [self.__totales_categoria[i] for i in range(len(self.__totales_categoria))]

    @property
    def totales_favorito(self) -> list[int]:
        return [self.__totales_favorito[0], self.__totales_favorito[1]]

    @property
    def total_contactos(self) -> int:
        return self.__total_contactos

    @property
    def promedio_edad(self) -> float:
        return self.__promedio_edad

    @property
    def porcentaje_favoritos(self) -> float:
        return self.__porcentaje_favoritos

    @property
    def porcentajes_categoria(self) -> list[float]:
        return [
            self.__porcentajes_categoria[i]
            for i in range(len(self.__porcentajes_categoria))
        ]


class AgendaTelefonica:
    """Gestiona los contactos mediante un vector fijo y una matriz 3x2 de resumen."""

    CRITERIOS_VALIDOS = ["nombre", "telefono", "categoria", "favorito"]

    def __init__(self, capacidad_maxima: int = 100, ruta_archivo: str = "") -> None:
        if capacidad_maxima <= 0:
            raise ErrorValidacionAgenda("La capacidad máxima debe ser un entero positivo.")

        self.__capacidad: int = int(capacidad_maxima)
        # Vector unidimensional de tamaño fijo preasignado para registros Contacto
        self.__contactos: list[Contacto | None] = [None] * self.__capacidad
        self.__cantidad: int = 0

        # Matriz 3x2 (3 categorías x 2 estados de favorito: [No favorito, Favorito])
        self.__matriz_resumen: list[list[int]] = [
            [0, 0],
            [0, 0],
            [0, 0],
        ]

        if ruta_archivo:
            self.__ruta_archivo: str = ruta_archivo
        else:
            directorio_actual = os.path.dirname(os.path.abspath(__file__))
            self.__ruta_archivo = os.path.join(directorio_actual, "contactos.csv")

        self._cargar_desde_archivo()

    @property
    def capacidad(self) -> int:
        return self.__capacidad

    @property
    def cantidad(self) -> int:
        return self.__cantidad

    def esta_llena(self) -> bool:
        return self.__cantidad >= self.__capacidad

    def registrar_contacto(
        self,
        nombres: str,
        telefono: str,
        correo: str,
        codigo_categoria: str,
        edad: str | int,
        favorito: str | bool,
    ) -> Contacto:
        """Valida, crea y almacena un nuevo registro Contacto en el vector."""
        if self.esta_llena():
            raise AgendaLlenaError(
                f"La agenda alcanzó su capacidad máxima ({self.__capacidad} contactos)."
            )

        nuevo = Contacto(nombres, telefono, correo, codigo_categoria, edad, favorito)

        if self._existe_telefono(nuevo.telefono):
            raise ContactoDuplicadoError(
                f"Ya existe un contacto registrado con el número {nuevo.telefono}."
            )

        self.__contactos[self.__cantidad] = nuevo
        self.__cantidad += 1
        self._recalcular_matriz_resumen()
        self._guardar_en_archivo()
        return nuevo

    def obtener_contactos(self) -> list[Contacto]:
        """Retorna un vector con los contactos actualmente registrados."""
        resultado: list[Contacto] = []
        for i in range(self.__cantidad):
            contacto = self.__contactos[i]
            if contacto is not None:
                resultado.append(contacto)
        return resultado

    def obtener_contactos_con_indice(self) -> list[tuple[int, Contacto]]:
        """Retorna pares (indice_vector, Contacto) para operaciones sobre registros."""
        resultado: list[tuple[int, Contacto]] = []
        for i in range(self.__cantidad):
            contacto = self.__contactos[i]
            if contacto is not None:
                resultado.append((i, contacto))
        return resultado

    def obtener_contacto_por_indice(self, indice: str | int) -> Contacto:
        """Obtiene un contacto validando su índice entero en el vector fijo."""
        idx = self._validar_indice(indice)
        contacto = self.__contactos[idx]
        if contacto is None:
            raise ContactoNoEncontradoError("El contacto solicitado no existe.")
        return contacto

    def editar_contacto(
        self,
        indice: str | int,
        nombres: str,
        telefono: str,
        correo: str,
        codigo_categoria: str,
        edad: str | int,
        favorito: str | bool,
    ) -> Contacto:
        """Valida, verifica teléfono duplicado y actualiza un registro del vector."""
        idx = self._validar_indice(indice)
        actualizado = Contacto(nombres, telefono, correo, codigo_categoria, edad, favorito)

        if self._existe_telefono(actualizado.telefono, excluir_indice=idx):
            raise ContactoDuplicadoError(
                f"Ya existe otro contacto registrado con el número {actualizado.telefono}."
            )

        self.__contactos[idx] = actualizado
        self._recalcular_matriz_resumen()
        self._guardar_en_archivo()
        return actualizado

    def eliminar_contacto(self, indice: str | int) -> Contacto:
        """Elimina un registro del vector desplazando elementos y actualiza la matriz."""
        idx = self._validar_indice(indice)
        eliminado = self.__contactos[idx]
        if eliminado is None:
            raise ContactoNoEncontradoError("El contacto solicitado no existe.")

        for i in range(idx, self.__cantidad - 1):
            self.__contactos[i] = self.__contactos[i + 1]
        self.__contactos[self.__cantidad - 1] = None
        self.__cantidad -= 1

        self._recalcular_matriz_resumen()
        self._guardar_en_archivo()
        return eliminado

    def alternar_favorito(self, indice: str | int) -> Contacto:
        """Invierte la condición lógica de favorito de un contacto y recalcula."""
        idx = self._validar_indice(indice)
        contacto = self.__contactos[idx]
        if contacto is None:
            raise ContactoNoEncontradoError("El contacto solicitado no existe.")

        contacto.favorito = not contacto.favorito
        self._recalcular_matriz_resumen()
        self._guardar_en_archivo()
        return contacto

    def obtener_matriz_contactos(self) -> list[list[str]]:
        """Construye una matriz N x 8 de texto con todos los registros para visualización."""
        matriz: list[list[str]] = []
        for i in range(self.__cantidad):
            contacto = self.__contactos[i]
            if contacto is not None:
                matriz.append(contacto.a_vector_fila())
        return matriz

    def consultar_por_criterio(self, criterio: str, valor: str) -> list[Contacto]:
        """Busca en el vector de contactos según el criterio indicado."""
        pares = self.consultar_por_criterio_con_indice(criterio, valor)
        return [c for _, c in pares]

    def consultar_por_criterio_con_indice(
        self, criterio: str, valor: str
    ) -> list[tuple[int, Contacto]]:
        """Busca por criterio único y devuelve pares (indice_vector, Contacto)."""
        criterio_norm = str(criterio).strip().lower()
        valor_norm = str(valor).strip()

        if not self._es_criterio_valido(criterio_norm):
            raise CriterioInvalidoError(
                "Criterio inválido. Seleccione: nombre, telefono, categoria o favorito."
            )

        if not valor_norm:
            raise CriterioInvalidoError(
                "Debe ingresar un valor de búsqueda para realizar la consulta."
            )

        coincidencias: list[tuple[int, Contacto]] = []

        if criterio_norm == "nombre":
            patron = valor_norm.lower()
            for i in range(self.__cantidad):
                c = self.__contactos[i]
                if c is not None and patron in c.nombres.lower():
                    coincidencias.append((i, c))

        elif criterio_norm == "telefono":
            if not valor_norm.isdigit():
                raise CriterioInvalidoError(
                    "Para consultar por teléfono ingrese únicamente dígitos numéricos."
                )
            for i in range(self.__cantidad):
                c = self.__contactos[i]
                if c is not None and valor_norm in c.telefono:
                    coincidencias.append((i, c))

        elif criterio_norm == "categoria":
            cat_upper = valor_norm.upper()
            indice_cat = self._resolver_indice_categoria(cat_upper)
            if indice_cat == -1:
                raise CriterioInvalidoError(
                    "Categoría inválida. Use F (Familia), T (Trabajo) u O (Otro)."
                )
            codigo_objetivo = CODIGOS_CATEGORIA[indice_cat]
            for i in range(self.__cantidad):
                c = self.__contactos[i]
                if c is not None and c.codigo_categoria == codigo_objetivo:
                    coincidencias.append((i, c))

        elif criterio_norm == "favorito":
            estado_buscado: bool = Contacto.convertir_a_logico(valor_norm)
            for i in range(self.__cantidad):
                c = self.__contactos[i]
                if c is not None and c.favorito is estado_buscado:
                    coincidencias.append((i, c))

        return coincidencias

    def consultar_avanzado(
        self,
        texto: str = "",
        telefono: str = "",
        categoria: str = "",
        favorito: str = "",
        edad_min: str = "",
        edad_max: str = "",
    ) -> list[tuple[int, Contacto]]:
        """Filtra el vector combinando múltiples criterios simultáneos."""
        texto_norm = str(texto).strip().lower()
        tel_norm = str(telefono).strip()
        cat_norm = str(categoria).strip().upper()
        fav_norm = str(favorito).strip().upper()
        emin_norm = str(edad_min).strip()
        emax_norm = str(edad_max).strip()

        if (
            not texto_norm
            and not tel_norm
            and not cat_norm
            and not fav_norm
            and not emin_norm
            and not emax_norm
        ):
            raise CriterioInvalidoError(
                "Ingresa al menos un filtro para ejecutar la búsqueda avanzada."
            )

        if tel_norm and not tel_norm.isdigit():
            raise CriterioInvalidoError(
                "El filtro de teléfono debe contener únicamente dígitos numéricos."
            )

        codigo_objetivo = ""
        if cat_norm:
            idx_cat = self._resolver_indice_categoria(cat_norm)
            if idx_cat == -1:
                raise CriterioInvalidoError(
                    "Categoría inválida. Use F (Familia), T (Trabajo) u O (Otro)."
                )
            codigo_objetivo = CODIGOS_CATEGORIA[idx_cat]

        estado_fav: bool | None = None
        if fav_norm:
            estado_fav = Contacto.convertir_a_logico(fav_norm)

        min_edad: int | None = None
        max_edad: int | None = None
        if emin_norm:
            try:
                min_edad = int(emin_norm)
            except ValueError as exc:
                raise CriterioInvalidoError("La edad mínima debe ser un entero.") from exc
        if emax_norm:
            try:
                max_edad = int(emax_norm)
            except ValueError as exc:
                raise CriterioInvalidoError("La edad máxima debe ser un entero.") from exc
        if min_edad is not None and (min_edad < 1 or min_edad > 120):
            raise CriterioInvalidoError("La edad mínima debe estar entre 1 y 120.")
        if max_edad is not None and (max_edad < 1 or max_edad > 120):
            raise CriterioInvalidoError("La edad máxima debe estar entre 1 y 120.")
        if min_edad is not None and max_edad is not None and min_edad > max_edad:
            raise CriterioInvalidoError("La edad mínima no puede superar a la edad máxima.")

        coincidencias: list[tuple[int, Contacto]] = []
        for i in range(self.__cantidad):
            c = self.__contactos[i]
            if c is None:
                continue
            if texto_norm and (
                texto_norm not in c.nombres.lower() and texto_norm not in c.correo.lower()
            ):
                continue
            if tel_norm and tel_norm not in c.telefono:
                continue
            if codigo_objetivo and c.codigo_categoria != codigo_objetivo:
                continue
            if estado_fav is not None and c.favorito is not estado_fav:
                continue
            if min_edad is not None and c.edad < min_edad:
                continue
            if max_edad is not None and c.edad > max_edad:
                continue
            coincidencias.append((i, c))

        return coincidencias

    def generar_reporte_resumen(self) -> ReporteResumen:
        """Calcula la matriz 3x2 y los indicadores reales (float) de la agenda."""
        self._recalcular_matriz_resumen()

        totales_categoria: list[int] = [0, 0, 0]
        totales_favorito: list[int] = [0, 0]

        for fila in range(len(NOMBRES_CATEGORIA)):
            no_fav = self.__matriz_resumen[fila][0]
            fav = self.__matriz_resumen[fila][1]
            totales_categoria[fila] = no_fav + fav
            totales_favorito[0] += no_fav
            totales_favorito[1] += fav

        suma_edades: int = 0
        for i in range(self.__cantidad):
            c = self.__contactos[i]
            if c is not None:
                suma_edades += c.edad

        # Conversiones explícitas a tipo real (float) para promedios y porcentajes
        if self.__cantidad > 0:
            total_real: float = float(self.__cantidad)
            promedio_edad: float = float(suma_edades) / total_real
            porcentaje_favoritos: float = (float(totales_favorito[1]) * 100.0) / total_real
            porcentajes_categoria: list[float] = [
                (float(totales_categoria[0]) * 100.0) / total_real,
                (float(totales_categoria[1]) * 100.0) / total_real,
                (float(totales_categoria[2]) * 100.0) / total_real,
            ]
        else:
            promedio_edad = 0.0
            porcentaje_favoritos = 0.0
            porcentajes_categoria = [0.0, 0.0, 0.0]

        matriz_copia: list[list[int]] = [
            [self.__matriz_resumen[i][0], self.__matriz_resumen[i][1]]
            for i in range(len(self.__matriz_resumen))
        ]

        return ReporteResumen(
            matriz_conteo=matriz_copia,
            totales_categoria=totales_categoria,
            totales_favorito=totales_favorito,
            total_contactos=self.__cantidad,
            promedio_edad=promedio_edad,
            porcentaje_favoritos=porcentaje_favoritos,
            porcentajes_categoria=porcentajes_categoria,
        )

    def _recalcular_matriz_resumen(self) -> None:
        """Llena la matriz 3x2 recorriendo el vector de registros Contacto."""
        for fila in range(3):
            self.__matriz_resumen[fila][0] = 0
            self.__matriz_resumen[fila][1] = 0

        for i in range(self.__cantidad):
            c = self.__contactos[i]
            if c is not None:
                fila = c.indice_categoria
                columna = 1 if c.favorito else 0
                self.__matriz_resumen[fila][columna] += 1

    def _validar_indice(self, indice: str | int) -> int:
        try:
            if isinstance(indice, bool):
                raise ValueError
            idx = int(str(indice).strip())
        except (ValueError, TypeError) as exc:
            raise ContactoNoEncontradoError("El índice de contacto es inválido.") from exc

        if idx < 0 or idx >= self.__cantidad:
            raise ContactoNoEncontradoError("El contacto solicitado no existe en el vector.")
        return idx

    def _existe_telefono(self, telefono: str, excluir_indice: int = -1) -> bool:
        for i in range(self.__cantidad):
            if i == excluir_indice:
                continue
            c = self.__contactos[i]
            if c is not None and c.telefono == telefono:
                return True
        return False

    def _es_criterio_valido(self, criterio: str) -> bool:
        for i in range(len(self.CRITERIOS_VALIDOS)):
            if self.CRITERIOS_VALIDOS[i] == criterio:
                return True
        return False

    @staticmethod
    def _resolver_indice_categoria(valor_upper: str) -> int:
        for i in range(len(CODIGOS_CATEGORIA)):
            if CODIGOS_CATEGORIA[i] == valor_upper or NOMBRES_CATEGORIA[i].upper() == valor_upper:
                return i
        return -1

    def _guardar_en_archivo(self) -> None:
        """Persiste los registros en formato CSV usando únicamente vectores de filas."""
        try:
            with open(self.__ruta_archivo, mode="w", newline="", encoding="utf-8") as archivo:
                escritor = csv.writer(archivo)
                escritor.writerow(
                    [
                        "Inicial",
                        "Nombres",
                        "Telefono",
                        "Correo",
                        "CodigoCategoria",
                        "Categoria",
                        "Edad",
                        "Favorito",
                    ]
                )
                for i in range(self.__cantidad):
                    c = self.__contactos[i]
                    if c is not None:
                        escritor.writerow(c.a_vector_fila())
        except OSError as exc:
            raise ErrorValidacionAgenda(
                f"No se pudo guardar el archivo de contactos: {exc}"
            ) from exc

    def _cargar_desde_archivo(self) -> None:
        """Carga registros previos desde CSV si el archivo existe."""
        if not os.path.exists(self.__ruta_archivo):
            return

        try:
            with open(self.__ruta_archivo, mode="r", newline="", encoding="utf-8") as archivo:
                lector = csv.reader(archivo)
                es_primera_fila = True
                for fila in lector:
                    if es_primera_fila:
                        es_primera_fila = False
                        continue
                    if len(fila) < 8 or self.esta_llena():
                        continue
                    try:
                        contacto = Contacto(
                            nombres=fila[1],
                            telefono=fila[2],
                            correo=fila[3],
                            codigo_categoria=fila[4],
                            edad=fila[6],
                            favorito=fila[7],
                        )
                        if not self._existe_telefono(contacto.telefono):
                            self.__contactos[self.__cantidad] = contacto
                            self.__cantidad += 1
                    except ErrorValidacionAgenda:
                        # Ignora filas corruptas sin detener el arranque
                        continue
            self._recalcular_matriz_resumen()
        except OSError:
            # Si no se puede leer al iniciar, continúa con agenda vacía
            return
