"""Interfaz web y servidor HTTP orientado a objetos para la Agenda Telefónica."""

from html import escape
from http.server import BaseHTTPRequestHandler, HTTPServer
import threading
from urllib.parse import parse_qsl, urlparse
import webbrowser

from agenda import AgendaTelefonica, ReporteResumen
from contacto import CODIGOS_CATEGORIA, NOMBRES_CATEGORIA, Contacto
from excepciones import ErrorAgenda


def obtener_parametro(pares: list[tuple[str, str]], nombre: str, defecto: str = "") -> str:
    """Obtiene el valor de un parámetro desde una lista de tuplas (sin diccionarios)."""
    for clave, valor in pares:
        if clave == nombre:
            return valor
    return defecto


class PlantillaWeb:
    """Genera las vistas HTML5/CSS3 para el menú web de la Agenda Telefónica."""

    @staticmethod
    def renderizar_pagina(
        vista_activa: str,
        agenda: AgendaTelefonica,
        mensaje: str = "",
        tipo_mensaje: str = "",
        resultados_consulta: list[Contacto] | None = None,
        criterio_actual: str = "nombre",
        valor_actual: str = "",
        hubo_consulta: bool = False,
        valores_formulario: list[str] | None = None,
    ) -> str:
        """Renderiza la página completa según la opción seleccionada en el menú."""
        alerta_html = ""
        if mensaje:
            clase_alerta = "alerta-exito" if tipo_mensaje == "exito" else "alerta-error"
            alerta_html = f'<div class="alerta {clase_alerta}">{escape(mensaje)}</div>'

        contenido_html = ""
        if vista_activa == "registrar":
            contenido_html = PlantillaWeb._vista_registrar(agenda, valores_formulario)
        elif vista_activa == "visualizar":
            contenido_html = PlantillaWeb._vista_visualizar(agenda)
        elif vista_activa == "consultar":
            contenido_html = PlantillaWeb._vista_consultar(
                resultados_consulta, criterio_actual, valor_actual, hubo_consulta
            )
        elif vista_activa == "reporte":
            reporte = agenda.generar_reporte_resumen()
            contenido_html = PlantillaWeb._vista_reporte(reporte)
        elif vista_activa == "salir":
            contenido_html = PlantillaWeb._vista_salir()
        else:
            contenido_html = PlantillaWeb._vista_registrar(agenda, valores_formulario)

        nav_items = [
            ("registrar", "1. Registrar"),
            ("visualizar", "2. Visualizar"),
            ("consultar", "3. Consultar"),
            ("reporte", "4. Reporte de Resumen"),
            ("salir", "5. Salir"),
        ]
        nav_html = ""
        for clave, etiqueta in nav_items:
            clase_activa = "activo" if vista_activa == clave else ""
            clase_salir = " btn-salir-nav" if clave == "salir" else ""
            nav_html += (
                f'<a class="nav-btn {clase_activa}{clase_salir}" '
                f'href="/?vista={escape(clave)}">{escape(etiqueta)}</a>'
            )

        return f"""<!DOCTYPE html>
<html lang="es">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Agenda Telefónica | Estructura de Datos</title>
  <style>
    :root {{
      --bg: #0f172a;
      --surface: #1e293b;
      --surface-alt: #273449;
      --border: #334155;
      --text: #f1f5f9;
      --muted: #94a3b8;
      --primary: #38bdf8;
      --primary-dark: #0284c7;
      --success: #22c55e;
      --danger: #ef4444;
      --warn: #f59e0b;
    }}
    * {{ box-sizing: border-box; margin: 0; padding: 0; }}
    body {{
      font-family: 'Segoe UI', system-ui, -apple-system, sans-serif;
      background: linear-gradient(135deg, #0f172a 0%, #172554 100%);
      color: var(--text);
      min-height: 100vh;
      padding: 24px 16px;
    }}
    .contenedor {{
      max-width: 1040px;
      margin: 0 auto;
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 16px;
      box-shadow: 0 20px 50px rgba(0, 0, 0, 0.45);
      overflow: hidden;
    }}
    header {{
      padding: 24px 28px;
      background: rgba(15, 23, 42, 0.7);
      border-bottom: 1px solid var(--border);
      display: flex;
      justify-content: space-between;
      align-items: center;
      flex-wrap: wrap;
      gap: 12px;
    }}
    header h1 {{
      font-size: 1.5rem;
      font-weight: 700;
      letter-spacing: -0.02em;
    }}
    header p {{
      color: var(--muted);
      font-size: 0.9rem;
      margin-top: 4px;
    }}
    .badge-capacidad {{
      background: var(--surface-alt);
      border: 1px solid var(--border);
      padding: 8px 14px;
      border-radius: 999px;
      font-size: 0.85rem;
      color: var(--primary);
      font-weight: 600;
    }}
    nav {{
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      padding: 14px 28px;
      background: #162033;
      border-bottom: 1px solid var(--border);
    }}
    .nav-btn {{
      text-decoration: none;
      color: var(--muted);
      padding: 9px 16px;
      border-radius: 8px;
      font-size: 0.92rem;
      font-weight: 600;
      transition: all 0.15s ease;
      border: 1px solid transparent;
    }}
    .nav-btn:hover {{
      color: var(--text);
      background: var(--surface-alt);
    }}
    .nav-btn.activo {{
      background: var(--primary-dark);
      color: #ffffff;
      border-color: var(--primary);
    }}
    .nav-btn.btn-salir-nav {{
      margin-left: auto;
      color: #fca5a5;
    }}
    .nav-btn.btn-salir-nav.activo {{
      background: #b91c1c;
      border-color: var(--danger);
      color: #fff;
    }}
    main {{
      padding: 28px;
    }}
    h2 {{
      font-size: 1.25rem;
      margin-bottom: 6px;
    }}
    .subtitulo {{
      color: var(--muted);
      font-size: 0.92rem;
      margin-bottom: 20px;
    }}
    .alerta {{
      padding: 12px 16px;
      border-radius: 10px;
      margin-bottom: 20px;
      font-size: 0.95rem;
      font-weight: 500;
    }}
    .alerta-exito {{
      background: rgba(34, 197, 94, 0.14);
      border: 1px solid rgba(34, 197, 94, 0.5);
      color: #86efac;
    }}
    .alerta-error {{
      background: rgba(239, 68, 68, 0.14);
      border: 1px solid rgba(239, 68, 68, 0.5);
      color: #fca5a5;
    }}
    .grid-form {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
      gap: 16px;
    }}
    .campo label {{
      display: block;
      font-size: 0.86rem;
      color: var(--muted);
      margin-bottom: 6px;
      font-weight: 600;
    }}
    .campo input, .campo select {{
      width: 100%;
      padding: 10px 12px;
      border-radius: 8px;
      border: 1px solid var(--border);
      background: var(--bg);
      color: var(--text);
      font-size: 0.95rem;
    }}
    .campo input:focus, .campo select:focus {{
      outline: none;
      border-color: var(--primary);
    }}
    .acciones {{
      margin-top: 22px;
      display: flex;
      gap: 12px;
      flex-wrap: wrap;
    }}
    .btn {{
      border: none;
      padding: 11px 20px;
      border-radius: 8px;
      font-size: 0.95rem;
      font-weight: 600;
      cursor: pointer;
      text-decoration: none;
      display: inline-block;
    }}
    .btn-primario {{
      background: var(--primary-dark);
      color: #ffffff;
    }}
    .btn-primario:hover {{
      background: #0369a1;
    }}
    .btn-secundario {{
      background: var(--surface-alt);
      color: var(--text);
      border: 1px solid var(--border);
    }}
    .btn-peligro {{
      background: #dc2626;
      color: #ffffff;
    }}
    .btn-peligro:hover {{
      background: #b91c1c;
    }}
    .tabla-wrap {{
      overflow-x: auto;
      border: 1px solid var(--border);
      border-radius: 10px;
      background: var(--bg);
    }}
    table {{
      width: 100%;
      border-collapse: collapse;
      font-size: 0.92rem;
    }}
    th, td {{
      padding: 12px 14px;
      text-align: left;
      border-bottom: 1px solid var(--border);
    }}
    th {{
      background: #162033;
      color: var(--muted);
      font-weight: 600;
      font-size: 0.82rem;
      text-transform: uppercase;
      letter-spacing: 0.04em;
    }}
    tr:last-child td {{ border-bottom: none; }}
    .tag {{
      display: inline-block;
      padding: 3px 10px;
      border-radius: 999px;
      font-size: 0.8rem;
      font-weight: 600;
    }}
    .tag-fav {{
      background: rgba(245, 158, 11, 0.18);
      color: #fcd34d;
      border: 1px solid rgba(245, 158, 11, 0.45);
    }}
    .tag-normal {{
      background: rgba(148, 163, 184, 0.15);
      color: #cbd5e1;
      border: 1px solid rgba(148, 163, 184, 0.35);
    }}
    .tag-cat {{
      background: rgba(56, 189, 248, 0.14);
      color: #7dd3fc;
      border: 1px solid rgba(56, 189, 248, 0.4);
    }}
    .inicial {{
      display: inline-flex;
      align-items: center;
      justify-content: center;
      width: 28px;
      height: 28px;
      border-radius: 50%;
      background: var(--primary-dark);
      color: #fff;
      font-weight: 700;
      font-size: 0.85rem;
    }}
    .tarjetas-kpi {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
      gap: 14px;
      margin-bottom: 24px;
    }}
    .kpi {{
      background: var(--bg);
      border: 1px solid var(--border);
      border-radius: 12px;
      padding: 16px;
    }}
    .kpi .etiqueta {{
      color: var(--muted);
      font-size: 0.82rem;
      margin-bottom: 6px;
    }}
    .kpi .valor {{
      font-size: 1.5rem;
      font-weight: 700;
      color: var(--primary);
    }}
    .vacio {{
      padding: 32px;
      text-align: center;
      color: var(--muted);
      border: 1px dashed var(--border);
      border-radius: 10px;
      background: rgba(15, 23, 42, 0.45);
    }}
    footer {{
      padding: 14px 28px;
      border-top: 1px solid var(--border);
      color: var(--muted);
      font-size: 0.8rem;
      display: flex;
      justify-content: space-between;
      flex-wrap: wrap;
      gap: 8px;
    }}
  </style>
</head>
<body>
  <div class="contenedor">
    <header>
      <div>
        <h1>Agenda Telefónica POO</h1>
        <p>Estructuras de datos en Python: Vectores, Matrices 3×2 y Registros Encapsulados</p>
      </div>
      <div class="badge-capacidad">
        Vector: {agenda.cantidad} / {agenda.capacidad} contactos
      </div>
    </header>
    <nav>
      {nav_html}
    </nav>
    <main>
      {alerta_html}
      {contenido_html}
    </main>
    <footer>
      <span>CPE01 · Programación Orientada a Objetos en Python</span>
      <span>Tipos activos: entero (int), real (float), carácter (char), texto (str), lógico (bool)</span>
    </footer>
  </div>
</body>
</html>"""

    @staticmethod
    def _vista_registrar(
        agenda: AgendaTelefonica, valores: list[str] | None
    ) -> str:
        v_nombres = escape(valores[0]) if valores else ""
        v_telefono = escape(valores[1]) if valores else ""
        v_correo = escape(valores[2]) if valores else ""
        v_cat = valores[3] if valores else "F"
        v_edad = escape(valores[4]) if valores else ""
        v_fav = valores[5] if valores else "N"

        opciones_cat = ""
        for i in range(len(CODIGOS_CATEGORIA)):
            cod = CODIGOS_CATEGORIA[i]
            nom = NOMBRES_CATEGORIA[i]
            sel = "selected" if v_cat == cod else ""
            opciones_cat += f'<option value="{cod}" {sel}>{cod} - {escape(nom)}</option>'

        sel_fav_n = "selected" if v_fav == "N" else ""
        sel_fav_s = "selected" if v_fav == "S" else ""

        deshabilitado = "disabled" if agenda.esta_llena() else ""

        return f"""
        <h2>Registrar Nuevo Contacto</h2>
        <p class="subtitulo">Ingresa los datos del registro. Todos los campos son validados en el servidor Python.</p>
        <form method="POST" action="/registrar">
          <div class="grid-form">
            <div class="campo">
              <label for="nombres">Nombres completos (texto)</label>
              <input id="nombres" name="nombres" type="text" required minlength="2"
                     placeholder="Ej. Adriana Arias" value="{v_nombres}">
            </div>
            <div class="campo">
              <label for="telefono">Número telefónico (7 a 10 dígitos)</label>
              <input id="telefono" name="telefono" type="text" required
                     placeholder="Ej. 0991234567" value="{v_telefono}">
            </div>
            <div class="campo">
              <label for="correo">Correo electrónico</label>
              <input id="correo" name="correo" type="email" required
                     placeholder="Ej. adriana@correo.com" value="{v_correo}">
            </div>
            <div class="campo">
              <label for="categoria">Categoría (código carácter: F / T / O)</label>
              <select id="categoria" name="categoria">
                {opciones_cat}
              </select>
            </div>
            <div class="campo">
              <label for="edad">Edad (entero entre 1 y 120)</label>
              <input id="edad" name="edad" type="number" min="1" max="120" required
                     placeholder="Ej. 22" value="{v_edad}">
            </div>
            <div class="campo">
              <label for="favorito">Contacto favorito (lógico: S / N)</label>
              <select id="favorito" name="favorito">
                <option value="N" {sel_fav_n}>N - No</option>
                <option value="S" {sel_fav_s}>S - Sí (Favorito)</option>
              </select>
            </div>
          </div>
          <div class="acciones">
            <button class="btn btn-primario" type="submit" {deshabilitado}>Guardar en Vector</button>
            <a class="btn btn-secundario" href="/?vista=visualizar">Ir a Visualizar</a>
          </div>
        </form>"""

    @staticmethod
    def _vista_visualizar(agenda: AgendaTelefonica) -> str:
        matriz_filas = agenda.obtener_matriz_contactos()
        if len(matriz_filas) == 0:
            return """
            <h2>Visualizar Contactos</h2>
            <p class="subtitulo">Listado tabular generado desde la matriz de registros.</p>
            <div class="vacio">
              No hay contactos registrados en el vector todavía.
              <div class="acciones" style="justify-content:center;">
                <a class="btn btn-primario" href="/?vista=registrar">Registrar primer contacto</a>
              </div>
            </div>"""

        filas_html = PlantillaWeb._construir_filas_tabla_desde_matriz(matriz_filas)
        return f"""
        <h2>Visualizar Contactos ({len(matriz_filas)})</h2>
        <p class="subtitulo">Registros almacenados en el vector fijo y proyectados en tabla.</p>
        <div class="tabla-wrap">
          <table>
            <thead>
              <tr>
                <th>#</th>
                <th>Inicial</th>
                <th>Nombres</th>
                <th>Teléfono</th>
                <th>Correo</th>
                <th>Categoría (Cód.)</th>
                <th>Edad</th>
                <th>Favorito</th>
              </tr>
            </thead>
            <tbody>
              {filas_html}
            </tbody>
          </table>
        </div>"""

    @staticmethod
    def _vista_consultar(
        resultados: list[Contacto] | None,
        criterio: str,
        valor: str,
        hubo_consulta: bool,
    ) -> str:
        criterios = [
            ("nombre", "Nombre (subcadena)"),
            ("telefono", "Número telefónico"),
            ("categoria", "Categoría (F/T/O o nombre)"),
            ("favorito", "Favorito (S / N)"),
        ]
        opciones_crit = ""
        for clv, desc in criterios:
            sel = "selected" if criterio == clv else ""
            opciones_crit += f'<option value="{clv}" {sel}>{escape(desc)}</option>'

        bloque_resultados = ""
        if hubo_consulta and resultados is not None:
            if len(resultados) == 0:
                bloque_resultados = (
                    '<div class="vacio" style="margin-top:20px;">'
                    "No se encontraron contactos que coincidan con el criterio ingresado."
                    "</div>"
                )
            else:
                matriz_res = [c.a_vector_fila() for c in resultados]
                filas_html = PlantillaWeb._construir_filas_tabla_desde_matriz(matriz_res)
                bloque_resultados = f"""
                <h3 style="margin:22px 0 10px;">Coincidencias encontradas: {len(resultados)}</h3>
                <div class="tabla-wrap">
                  <table>
                    <thead>
                      <tr>
                        <th>#</th>
                        <th>Inicial</th>
                        <th>Nombres</th>
                        <th>Teléfono</th>
                        <th>Correo</th>
                        <th>Categoría (Cód.)</th>
                        <th>Edad</th>
                        <th>Favorito</th>
                      </tr>
                    </thead>
                    <tbody>
                      {filas_html}
                    </tbody>
                  </table>
                </div>"""

        return f"""
        <h2>Consultar por Criterio</h2>
        <p class="subtitulo">Búsqueda secuencial sobre el vector de contactos.</p>
        <form method="POST" action="/consultar">
          <div class="grid-form">
            <div class="campo">
              <label for="criterio">Criterio de búsqueda</label>
              <select id="criterio" name="criterio">
                {opciones_crit}
              </select>
            </div>
            <div class="campo">
              <label for="valor">Valor a buscar</label>
              <input id="valor" name="valor" type="text" required
                     placeholder="Ej. Adriana, 099, F, Trabajo, S o N"
                     value="{escape(valor)}">
            </div>
          </div>
          <div class="acciones">
            <button class="btn btn-primario" type="submit">Buscar Contactos</button>
          </div>
        </form>
        {bloque_resultados}"""

    @staticmethod
    def _vista_reporte(reporte: ReporteResumen) -> str:
        matriz = reporte.matriz_conteo
        totales_cat = reporte.totales_categoria
        totales_fav = reporte.totales_favorito
        porc_cat = reporte.porcentajes_categoria

        filas_matriz = ""
        for i in range(len(NOMBRES_CATEGORIA)):
            filas_matriz += f"""
            <tr>
              <td><span class="tag tag-cat">{escape(CODIGOS_CATEGORIA[i])}</span> {escape(NOMBRES_CATEGORIA[i])}</td>
              <td>{matriz[i][0]}</td>
              <td>{matriz[i][1]}</td>
              <td><strong>{totales_cat[i]}</strong></td>
              <td>{porc_cat[i]:.2f}%</td>
            </tr>"""

        return f"""
        <h2>Reporte de Resumen</h2>
        <p class="subtitulo">Matriz 3×2 (Categoría × Condición de Favorito) e indicadores reales (float).</p>
        <div class="tarjetas-kpi">
          <div class="kpi">
            <div class="etiqueta">Total de contactos (int)</div>
            <div class="valor">{reporte.total_contactos}</div>
          </div>
          <div class="kpi">
            <div class="etiqueta">Favoritos / No favoritos</div>
            <div class="valor">{totales_fav[1]} / {totales_fav[0]}</div>
          </div>
          <div class="kpi">
            <div class="etiqueta">Promedio de edad (float)</div>
            <div class="valor">{reporte.promedio_edad:.2f} años</div>
          </div>
          <div class="kpi">
            <div class="etiqueta">% Contactos favoritos (float)</div>
            <div class="valor">{reporte.porcentaje_favoritos:.2f}%</div>
          </div>
        </div>

        <div class="tabla-wrap">
          <table>
            <thead>
              <tr>
                <th>Categoría</th>
                <th>No Favorito (Col. 0)</th>
                <th>Favorito (Col. 1)</th>
                <th>Total Categoría</th>
                <th>Porcentaje (%)</th>
              </tr>
            </thead>
            <tbody>
              {filas_matriz}
              <tr style="background:#162033;font-weight:700;">
                <td>Total General</td>
                <td>{totales_fav[0]}</td>
                <td>{totales_fav[1]}</td>
                <td>{reporte.total_contactos}</td>
                <td>{"100.00%" if reporte.total_contactos > 0 else "0.00%"}</td>
              </tr>
            </tbody>
          </table>
        </div>"""

    @staticmethod
    def _vista_salir() -> str:
        return """
        <h2>Salir de la Aplicación</h2>
        <p class="subtitulo">Los contactos registrados permanecen guardados en contactos.csv.</p>
        <div class="vacio">
          <p style="margin-bottom:16px;color:#e2e8f0;">
            ¿Deseas finalizar la ejecución del servidor web de la Agenda Telefónica?
          </p>
          <form method="POST" action="/salir">
            <button class="btn btn-peligro" type="submit">Confirmar y Salir</button>
            <a class="btn btn-secundario" href="/?vista=registrar" style="margin-left:8px;">Volver al Menú</a>
          </form>
        </div>"""

    @staticmethod
    def renderizar_despedida() -> str:
        return """<!DOCTYPE html>
<html lang="es">
<head>
  <meta charset="UTF-8">
  <title>Sesión Finalizada | Agenda Telefónica</title>
  <style>
    body {
      font-family: 'Segoe UI', system-ui, sans-serif;
      background: #0f172a;
      color: #f1f5f9;
      display: flex;
      align-items: center;
      justify-content: center;
      min-height: 100vh;
      margin: 0;
    }
    .caja {
      background: #1e293b;
      border: 1px solid #334155;
      border-radius: 14px;
      padding: 32px;
      max-width: 460px;
      text-align: center;
    }
    h1 { font-size: 1.4rem; margin-bottom: 10px; color: #38bdf8; }
    p { color: #94a3b8; line-height: 1.5; }
  </style>
</head>
<body>
  <div class="caja">
    <h1>Aplicación Finalizada</h1>
    <p>El servidor web de la Agenda Telefónica se detuvo correctamente. Ya puedes cerrar esta pestaña del navegador.</p>
  </div>
</body>
</html>"""

    @staticmethod
    def _construir_filas_tabla_desde_matriz(matriz: list[list[str]]) -> str:
        filas_html = ""
        for idx in range(len(matriz)):
            fila = matriz[idx]
            # fila = [inicial, nombres, telefono, correo, cod_cat, categoria, edad, cod_fav]
            es_fav = fila[7] == "S"
            badge_fav = (
                '<span class="tag tag-fav">★ Sí (S)</span>'
                if es_fav
                else '<span class="tag tag-normal">No (N)</span>'
            )
            filas_html += f"""
            <tr>
              <td>{idx + 1}</td>
              <td><span class="inicial">{escape(fila[0])}</span></td>
              <td>{escape(fila[1])}</td>
              <td>{escape(fila[2])}</td>
              <td>{escape(fila[3])}</td>
              <td><span class="tag tag-cat">{escape(fila[4])}</span> {escape(fila[5])}</td>
              <td>{escape(fila[6])}</td>
              <td>{badge_fav}</td>
            </tr>"""
        return filas_html


class ServidorAgendaWeb:
    """Encapsula el servidor HTTP y conecta la interfaz web con AgendaTelefonica."""

    def __init__(
        self,
        agenda: AgendaTelefonica,
        host: str = "127.0.0.1",
        puerto: int = 8080,
    ) -> None:
        self.__agenda: AgendaTelefonica = agenda
        self.__host: str = host
        self.__puerto: int = int(puerto)
        self.__httpd: HTTPServer | None = None

    @property
    def url(self) -> str:
        return f"http://{self.__host}:{self.__puerto}/"

    def iniciar(self, abrir_navegador: bool = True) -> None:
        """Inicia el servidor web hasta recibir la orden de salir o Ctrl+C."""
        agenda_ref = self.__agenda
        servidor_ref = self

        class Manejador(BaseHTTPRequestHandler):
            def do_GET(self) -> None:
                parsed = urlparse(self.path)
                if parsed.path != "/":
                    self._enviar_html("<h1>404 - Página no encontrada</h1>", 404)
                    return

                params = parse_qsl(parsed.query, keep_blank_values=True)
                vista = obtener_parametro(params, "vista", "registrar")
                html_doc = PlantillaWeb.renderizar_pagina(
                    vista_activa=vista,
                    agenda=agenda_ref,
                )
                self._enviar_html(html_doc, 200)

            def do_POST(self) -> None:
                parsed = urlparse(self.path)
                longitud = int(self.headers.get("Content-Length", "0"))
                cuerpo = self.rfile.read(longitud).decode("utf-8", errors="replace")
                params = parse_qsl(cuerpo, keep_blank_values=True)

                if parsed.path == "/registrar":
                    nombres = obtener_parametro(params, "nombres")
                    telefono = obtener_parametro(params, "telefono")
                    correo = obtener_parametro(params, "correo")
                    categoria = obtener_parametro(params, "categoria")
                    edad = obtener_parametro(params, "edad")
                    favorito = obtener_parametro(params, "favorito")

                    try:
                        contacto = agenda_ref.registrar_contacto(
                            nombres=nombres,
                            telefono=telefono,
                            correo=correo,
                            codigo_categoria=categoria,
                            edad=edad,
                            favorito=favorito,
                        )
                        html_doc = PlantillaWeb.renderizar_pagina(
                            vista_activa="registrar",
                            agenda=agenda_ref,
                            mensaje=f"Contacto '{contacto.nombres}' registrado correctamente.",
                            tipo_mensaje="exito",
                        )
                        self._enviar_html(html_doc, 200)
                    except ErrorAgenda as exc:
                        html_doc = PlantillaWeb.renderizar_pagina(
                            vista_activa="registrar",
                            agenda=agenda_ref,
                            mensaje=str(exc),
                            tipo_mensaje="error",
                            valores_formulario=[
                                nombres,
                                telefono,
                                correo,
                                categoria,
                                edad,
                                favorito,
                            ],
                        )
                        self._enviar_html(html_doc, 400)
                    except Exception as exc:
                        html_doc = PlantillaWeb.renderizar_pagina(
                            vista_activa="registrar",
                            agenda=agenda_ref,
                            mensaje=f"Error inesperado al registrar: {exc}",
                            tipo_mensaje="error",
                        )
                        self._enviar_html(html_doc, 500)

                elif parsed.path == "/consultar":
                    criterio = obtener_parametro(params, "criterio", "nombre")
                    valor = obtener_parametro(params, "valor", "")
                    try:
                        resultados = agenda_ref.consultar_por_criterio(criterio, valor)
                        html_doc = PlantillaWeb.renderizar_pagina(
                            vista_activa="consultar",
                            agenda=agenda_ref,
                            resultados_consulta=resultados,
                            criterio_actual=criterio,
                            valor_actual=valor,
                            hubo_consulta=True,
                        )
                        self._enviar_html(html_doc, 200)
                    except ErrorAgenda as exc:
                        html_doc = PlantillaWeb.renderizar_pagina(
                            vista_activa="consultar",
                            agenda=agenda_ref,
                            mensaje=str(exc),
                            tipo_mensaje="error",
                            criterio_actual=criterio,
                            valor_actual=valor,
                            hubo_consulta=False,
                        )
                        self._enviar_html(html_doc, 400)
                    except Exception as exc:
                        html_doc = PlantillaWeb.renderizar_pagina(
                            vista_activa="consultar",
                            agenda=agenda_ref,
                            mensaje=f"Error inesperado al consultar: {exc}",
                            tipo_mensaje="error",
                        )
                        self._enviar_html(html_doc, 500)

                elif parsed.path == "/salir":
                    self._enviar_html(PlantillaWeb.renderizar_despedida(), 200)
                    threading.Thread(
                        target=servidor_ref.detener, daemon=True
                    ).start()
                else:
                    self._enviar_html("<h1>404 - Ruta no encontrada</h1>", 404)

            def _enviar_html(self, contenido: str, codigo: int) -> None:
                datos = contenido.encode("utf-8")
                self.send_response(codigo)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(datos)))
                self.end_headers()
                self.wfile.write(datos)

            def log_message(self, format: str, *args: object) -> None:
                # Silencia logs ruidosos de consola HTTP; deja la salida limpia
                return

        self.__httpd = HTTPServer((self.__host, self.__puerto), Manejador)
        self.__puerto = self.__httpd.server_address[1]
        print(f"Servidor web de Agenda Telefónica activo en: {self.url}")
        print("Presiona Ctrl+C o usa la opción '5. Salir' en la web para finalizar.")

        if abrir_navegador:
            threading.Timer(0.6, lambda: webbrowser.open(self.url)).start()

        try:
            self.__httpd.serve_forever()
        except KeyboardInterrupt:
            print("\nServidor detenido por el usuario.")
        finally:
            self.__httpd.server_close()

    def detener(self) -> None:
        if self.__httpd is not None:
            self.__httpd.shutdown()
