"""Pruebas unitarias y de integración HTTP para la Agenda Telefónica Web."""

import os
import sys
import tempfile
import threading
import unittest
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

DIRECTORIO_CPE01 = os.path.dirname(os.path.abspath(__file__))
if DIRECTORIO_CPE01 not in sys.path:
    sys.path.insert(0, DIRECTORIO_CPE01)

from agenda import AgendaTelefonica
from contacto import Contacto
from excepciones import (
    AgendaLlenaError,
    ContactoDuplicadoError,
    ContactoNoEncontradoError,
    CriterioInvalidoError,
    ErrorValidacionAgenda,
)
from servidor_web import ServidorAgendaWeb


class TestAgendaTelefonica(unittest.TestCase):
    """Valida reglas POO, tipos de datos, conversiones, vector y matriz 3x2."""

    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.csv_path = os.path.join(self.temp_dir.name, "test_contactos.csv")
        self.agenda = AgendaTelefonica(capacidad_maxima=3, ruta_archivo=self.csv_path)

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def test_tipos_y_conversiones_en_contacto(self) -> None:
        c = Contacto("  Adriana   Arias ", "0991234567", "ADRIANA@UEA.EDU.EC", "f", "21", "s")
        self.assertEqual(c.nombres, "Adriana Arias")
        self.assertEqual(c.inicial, "A")
        self.assertEqual(len(c.inicial), 1)
        self.assertEqual(c.codigo_categoria, "F")
        self.assertEqual(c.categoria, "Familia")
        self.assertIsInstance(c.edad, int)
        self.assertEqual(c.edad, 21)
        self.assertIsInstance(c.favorito, bool)
        self.assertTrue(c.favorito)
        self.assertEqual(c.codigo_favorito, "S")

    def test_validaciones_de_entrada(self) -> None:
        with self.assertRaises(ErrorValidacionAgenda):
            Contacto("A", "0991234567", "a@b.com", "F", "20", "S")
        with self.assertRaises(ErrorValidacionAgenda):
            Contacto("Luis Perez", "12345", "a@b.com", "F", "20", "S")
        with self.assertRaises(ErrorValidacionAgenda):
            Contacto("Luis Perez", "0991234567", "correo_invalido", "F", "20", "S")
        with self.assertRaises(ErrorValidacionAgenda):
            Contacto("Luis Perez", "0991234567", "a@b.com", "X", "20", "S")
        with self.assertRaises(ErrorValidacionAgenda):
            Contacto("Luis Perez", "0991234567", "a@b.com", "F", "abc", "S")
        with self.assertRaises(ErrorValidacionAgenda):
            Contacto("Luis Perez", "0991234567", "a@b.com", "F", "150", "S")
        with self.assertRaises(ErrorValidacionAgenda):
            Contacto("Luis Perez", "0991234567", "a@b.com", "F", "20", "Z")

    def test_vector_fijo_duplicados_y_persistencia(self) -> None:
        self.agenda.registrar_contacto("Ana Vera", "0990000001", "ana@mail.com", "F", "20", "S")
        with self.assertRaises(ContactoDuplicadoError):
            self.agenda.registrar_contacto("Ana Dos", "0990000001", "ana2@mail.com", "T", "25", "N")

        self.agenda.registrar_contacto("Carlos Ruiz", "0990000002", "carlos@mail.com", "T", "30", "N")
        self.agenda.registrar_contacto("Elena Mora", "0990000003", "elena@mail.com", "O", "40", "S")

        with self.assertRaises(AgendaLlenaError):
            self.agenda.registrar_contacto("Extra Uno", "0990000004", "extra@mail.com", "F", "19", "N")

        # Recarga desde CSV en nueva instancia
        recargada = AgendaTelefonica(capacidad_maxima=5, ruta_archivo=self.csv_path)
        self.assertEqual(recargada.cantidad, 3)

    def test_consultas_y_matriz_resumen(self) -> None:
        self.agenda.registrar_contacto("Ana Vera", "0990000001", "ana@mail.com", "F", "20", "S")
        self.agenda.registrar_contacto("Carlos Ruiz", "0990000002", "carlos@mail.com", "T", "30", "N")
        self.agenda.registrar_contacto("Elena Mora", "0990000003", "elena@mail.com", "F", "40", "N")

        self.assertEqual(len(self.agenda.consultar_por_criterio("nombre", "ana")), 1)
        self.assertEqual(len(self.agenda.consultar_por_criterio("telefono", "000002")), 1)
        self.assertEqual(len(self.agenda.consultar_por_criterio("categoria", "F")), 2)
        self.assertEqual(len(self.agenda.consultar_por_criterio("favorito", "S")), 1)

        with self.assertRaises(CriterioInvalidoError):
            self.agenda.consultar_por_criterio("ciudad", "Puyo")

        rep = self.agenda.generar_reporte_resumen()
        # Matriz 3x2: Familia=[1 no_fav, 1 fav], Trabajo=[1 no_fav, 0 fav], Otro=[0, 0]
        self.assertEqual(rep.matriz_conteo, [[1, 1], [1, 0], [0, 0]])
        self.assertEqual(rep.totales_categoria, [2, 1, 0])
        self.assertEqual(rep.totales_favorito, [2, 1])
        self.assertIsInstance(rep.promedio_edad, float)
        self.assertAlmostEqual(rep.promedio_edad, 30.0, places=2)
        self.assertAlmostEqual(rep.porcentaje_favoritos, 33.3333, places=2)

    def test_edicion_favorito_eliminacion_y_busqueda_avanzada(self) -> None:
        self.agenda.registrar_contacto("Ana Vera", "0990000001", "ana@mail.com", "F", "20", "S")
        self.agenda.registrar_contacto("Carlos Ruiz", "0990000002", "carlos@mail.com", "T", "35", "N")
        self.agenda.registrar_contacto("Elena Mora", "0990000003", "elena@mail.com", "O", "50", "N")

        # Edición manteniendo su propio teléfono -> válido
        editado = self.agenda.editar_contacto(1, "Carlos Alberto", "0990000002", "carlos@uea.edu.ec", "T", "36", "S")
        self.assertEqual(editado.nombres, "Carlos Alberto")
        self.assertTrue(editado.favorito)

        # Edición intentando usar teléfono de otro contacto -> ContactoDuplicadoError
        with self.assertRaises(ContactoDuplicadoError):
            self.agenda.editar_contacto(1, "Carlos Alberto", "0990000001", "carlos@uea.edu.ec", "T", "36", "S")

        # Alternar favorito
        toggled = self.agenda.alternar_favorito(2)
        self.assertTrue(toggled.favorito)

        # Búsqueda avanzada combinada + validación rango edad
        res_av = self.agenda.consultar_avanzado(categoria="T", favorito="S", edad_min="30", edad_max="40")
        self.assertEqual(len(res_av), 1)
        self.assertEqual(res_av[0][1].nombres, "Carlos Alberto")

        with self.assertRaises(CriterioInvalidoError):
            self.agenda.consultar_avanzado(edad_min="50", edad_max="20")

        # Eliminación y desplazamiento del vector fijo
        eliminado = self.agenda.eliminar_contacto(0)
        self.assertEqual(eliminado.nombres, "Ana Vera")
        self.assertEqual(self.agenda.cantidad, 2)
        self.assertEqual(self.agenda.obtener_contacto_por_indice(0).nombres, "Carlos Alberto")

        with self.assertRaises(ContactoNoEncontradoError):
            self.agenda.obtener_contacto_por_indice(5)


class TestServidorAgendaWeb(unittest.TestCase):
    """Pruebas de integración HTTP end-to-end para las 5 opciones del menú web."""

    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.csv_path = os.path.join(self.temp_dir.name, "web_contactos.csv")
        self.agenda = AgendaTelefonica(capacidad_maxima=10, ruta_archivo=self.csv_path)
        self.servidor = ServidorAgendaWeb(self.agenda, host="127.0.0.1", puerto=0)
        self.hilo = threading.Thread(
            target=self.servidor.iniciar,
            kwargs={"abrir_navegador": False},
            daemon=True,
        )
        self.hilo.start()
        # Espera breve hasta que el puerto efímero quede asignado
        while self.servidor.url.endswith(":0/"):
            threading.Event().wait(0.02)

    def tearDown(self) -> None:
        self.servidor.detener()
        self.hilo.join(timeout=2)
        self.temp_dir.cleanup()

    def test_flujo_completo_web(self) -> None:
        # 1. GET principal (Registrar)
        with urlopen(self.servidor.url) as resp:
            self.assertEqual(resp.status, 200)
            html_inicio = resp.read().decode("utf-8")
            self.assertIn("Registrar Nuevo Contacto", html_inicio)

        # 2. POST /registrar válido
        datos_validos = urlencode(
            [
                ("nombres", "María Gómez"),
                ("telefono", "0987654321"),
                ("correo", "maria@uea.edu.ec"),
                ("categoria", "T"),
                ("edad", "28"),
                ("favorito", "S"),
            ]
        ).encode("utf-8")
        req = Request(f"{self.servidor.url}registrar", data=datos_validos, method="POST")
        with urlopen(req) as resp:
            self.assertEqual(resp.status, 200)
            self.assertIn("registrado correctamente", resp.read().decode("utf-8"))

        # 3. POST /registrar inválido -> HTTP 400 controlado
        datos_invalidos = urlencode(
            [
                ("nombres", "María Gómez"),
                ("telefono", "0987654321"),
                ("correo", "maria@uea.edu.ec"),
                ("categoria", "T"),
                ("edad", "28"),
                ("favorito", "S"),
            ]
        ).encode("utf-8")
        req_dup = Request(f"{self.servidor.url}registrar", data=datos_invalidos, method="POST")
        with self.assertRaises(HTTPError) as ctx:
            urlopen(req_dup)
        self.assertEqual(ctx.exception.code, 400)
        self.assertIn("Ya existe un contacto", ctx.exception.read().decode("utf-8"))
        ctx.exception.close()

        # 4. GET visualizar
        with urlopen(f"{self.servidor.url}?vista=visualizar") as resp:
            html_vis = resp.read().decode("utf-8")
            self.assertIn("María Gómez", html_vis)
            self.assertIn("0987654321", html_vis)

        # 5. POST consultar
        datos_consulta = urlencode([("criterio", "categoria"), ("valor", "T")]).encode("utf-8")
        req_cons = Request(f"{self.servidor.url}consultar", data=datos_consulta, method="POST")
        with urlopen(req_cons) as resp:
            html_cons = resp.read().decode("utf-8")
            self.assertIn("Coincidencias encontradas: 1", html_cons)
            self.assertIn("María Gómez", html_cons)

        # 5b. POST consultar_avanzado
        datos_av = urlencode([("texto", "uea.edu.ec"), ("favorito", "S"), ("edad_min", "20"), ("edad_max", "35")]).encode("utf-8")
        req_av = Request(f"{self.servidor.url}consultar_avanzado", data=datos_av, method="POST")
        with urlopen(req_av) as resp:
            html_av = resp.read().decode("utf-8")
            self.assertIn("Coincidencias encontradas: 1", html_av)

        # 5c. POST favorito (alternar) y edición
        req_fav = Request(f"{self.servidor.url}favorito", data=urlencode([("indice", "0")]).encode("utf-8"), method="POST")
        with urlopen(req_fav) as resp:
            self.assertIn("quitado de favoritos", resp.read().decode("utf-8"))

        with urlopen(f"{self.servidor.url}?vista=editar&idx=0") as resp:
            self.assertIn("Editar Contacto #1", resp.read().decode("utf-8"))

        datos_edit = urlencode(
            [
                ("indice", "0"),
                ("nombres", "María Gómez Editada"),
                ("telefono", "0987654321"),
                ("correo", "maria@uea.edu.ec"),
                ("categoria", "F"),
                ("edad", "29"),
                ("favorito", "S"),
            ]
        ).encode("utf-8")
        req_edit = Request(f"{self.servidor.url}editar", data=datos_edit, method="POST")
        with urlopen(req_edit) as resp:
            html_edit = resp.read().decode("utf-8")
            self.assertIn("actualizado correctamente", html_edit)
            self.assertIn("María Gómez Editada", html_edit)

        # 6. GET reporte de resumen (gráficos y KPIs)
        with urlopen(f"{self.servidor.url}?vista=reporte") as resp:
            html_rep = resp.read().decode("utf-8")
            self.assertIn("Matriz 3×2", html_rep)
            self.assertIn("Distribución por Categoría", html_rep)
            self.assertIn("29.00 años", html_rep)
            self.assertIn("100.00%", html_rep)

        # 6b. Confirmación y eliminación
        with urlopen(f"{self.servidor.url}?vista=confirmar_eliminar&idx=0") as resp:
            self.assertIn("Confirmar Eliminación", resp.read().decode("utf-8"))

        req_del = Request(f"{self.servidor.url}eliminar", data=urlencode([("indice", "0")]).encode("utf-8"), method="POST")
        with urlopen(req_del) as resp:
            self.assertIn("eliminado correctamente", resp.read().decode("utf-8"))
            self.assertEqual(self.agenda.cantidad, 0)

        # 7. POST salir
        req_salir = Request(f"{self.servidor.url}salir", data=b"", method="POST")
        with urlopen(req_salir) as resp:
            self.assertEqual(resp.status, 200)
            self.assertIn("Aplicación Finalizada", resp.read().decode("utf-8"))


if __name__ == "__main__":
    unittest.main()
