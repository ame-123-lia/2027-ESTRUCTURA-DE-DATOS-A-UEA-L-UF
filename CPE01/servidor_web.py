"""Interfaz web moderna y servidor HTTP orientado a objetos para la Agenda Telefónica."""

from datetime import datetime, timedelta, timezone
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


class IconosSVG:
    """Colección de iconos SVG inline reutilizables para la interfaz web."""

    USER_PLUS = (
        '<svg class="ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
        '<path d="M16 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"/>'
        '<circle cx="8.5" cy="7" r="4"/><line x1="20" y1="8" x2="20" y2="14"/>'
        '<line x1="23" y1="11" x2="17" y2="11"/></svg>'
    )
    USERS = (
        '<svg class="ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
        '<path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"/>'
        '<circle cx="9" cy="7" r="4"/><path d="M23 21v-2a4 4 0 0 0-3-3.87"/>'
        '<path d="M16 3.13a4 4 0 0 1 0 7.75"/></svg>'
    )
    SEARCH = (
        '<svg class="ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
        '<circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/></svg>'
    )
    CHART = (
        '<svg class="ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
        '<line x1="18" y1="20" x2="18" y2="10"/><line x1="12" y1="20" x2="12" y2="4"/>'
        '<line x1="6" y1="20" x2="6" y2="14"/></svg>'
    )
    POWER = (
        '<svg class="ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
        '<path d="M18.36 6.64a9 9 0 1 1-12.73 0"/><line x1="12" y1="2" x2="12" y2="12"/></svg>'
    )
    EDIT = (
        '<svg class="ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
        '<path d="M11 4H4a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7"/>'
        '<path d="M18.5 2.5a2.121 2.121 0 0 1 3 3L12 15l-4 1 1-4 9.5-9.5z"/></svg>'
    )
    TRASH = (
        '<svg class="ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
        '<polyline points="3 6 5 6 21 6"/>'
        '<path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"/>'
        '<line x1="10" y1="11" x2="10" y2="17"/><line x1="14" y1="11" x2="14" y2="17"/></svg>'
    )
    STAR_SOLID = (
        '<svg class="ico" viewBox="0 0 24 24" fill="currentColor" stroke="currentColor" '
        'stroke-width="1.5">'
        '<polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 '
        '5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"/></svg>'
    )
    STAR_OUTLINE = (
        '<svg class="ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
        '<polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 '
        '5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"/></svg>'
    )
    PHONE = (
        '<svg class="ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
        '<path d="M22 16.92v3a2 2 0 0 1-2.18 2 19.79 19.79 0 0 1-8.63-3.07 '
        '19.5 19.5 0 0 1-6-6 19.79 19.79 0 0 1-3.07-8.67A2 2 0 0 1 4.11 2h3a2 2 0 0 1 2 1.72 '
        '12.84 12.84 0 0 0 .7 2.81 2 2 0 0 1-.45 2.11L8.09 9.91a16 16 0 0 0 6 6l1.27-1.27 '
        'a2 2 0 0 1 2.11-.45 12.84 12.84 0 0 0 2.81.7A2 2 0 0 1 22 16.92z"/></svg>'
    )
    PERCENT = (
        '<svg class="ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
        '<line x1="19" y1="5" x2="5" y2="19"/><circle cx="6.5" cy="6.5" r="2.5"/>'
        '<circle cx="17.5" cy="17.5" r="2.5"/></svg>'
    )
    CLOCK = (
        '<svg class="ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
        '<circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/></svg>'
    )


class PlantillaWeb:
    """Genera las vistas HTML5/CSS3 para el menú web de la Agenda Telefónica."""

    @staticmethod
    def _obtener_fecha_hora_ecuador() -> str:
        """Retorna la fecha y hora actual de Ecuador (UTC-5)."""
        zona_ecuador = timezone(timedelta(hours=-5))
        ahora = datetime.now(zona_ecuador)
        return ahora.strftime("%d/%m/%Y · %H:%M:%S")

    @staticmethod
    def renderizar_pagina(
        vista_activa: str,
        agenda: AgendaTelefonica,
        mensaje: str = "",
        tipo_mensaje: str = "",
        resultados_consulta: list[tuple[int, Contacto]] | None = None,
        criterio_actual: str = "nombre",
        valor_actual: str = "",
        hubo_consulta: bool = False,
        filtros_avanzados: list[str] | None = None,
        modo_consulta: str = "simple",
        valores_formulario: list[str] | None = None,
        indice_edicion: int = -1,
        indice_eliminar: int = -1,
    ) -> str:
        """Renderiza la página completa según la opción seleccionada en el menú."""
        alerta_html = ""
        if mensaje:
            clase_alerta = "alerta-exito" if tipo_mensaje == "exito" else "alerta-error"
            alerta_html = f'<div class="alerta {clase_alerta}">{escape(mensaje)}</div>'

        contenido_html = ""
        if vista_activa == "registrar":
            contenido_html = PlantillaWeb._vista_registrar(agenda, valores_formulario)
        elif vista_activa == "editar":
            contenido_html = PlantillaWeb._vista_editar(
                agenda, indice_edicion, valores_formulario
            )
        elif vista_activa == "confirmar_eliminar":
            contenido_html = PlantillaWeb._vista_confirmar_eliminar(agenda, indice_eliminar)
        elif vista_activa == "visualizar":
            contenido_html = PlantillaWeb._vista_visualizar(agenda)
        elif vista_activa == "consultar":
            contenido_html = PlantillaWeb._vista_consultar(
                resultados_consulta,
                criterio_actual,
                valor_actual,
                hubo_consulta,
                filtros_avanzados,
                modo_consulta,
            )
        elif vista_activa == "reporte":
            reporte = agenda.generar_reporte_resumen()
            contenido_html = PlantillaWeb._vista_reporte(reporte)
        elif vista_activa == "salir":
            contenido_html = PlantillaWeb._vista_salir()
        else:
            contenido_html = PlantillaWeb._vista_registrar(agenda, valores_formulario)

        nav_items = [
            ("registrar", "1. Registrar", IconosSVG.USER_PLUS),
            ("visualizar", "2. Visualizar", IconosSVG.USERS),
            ("consultar", "3. Consultar", IconosSVG.SEARCH),
            ("reporte", "4. Reporte de Resumen", IconosSVG.CHART),
            ("salir", "5. Salir", IconosSVG.POWER),
        ]
        nav_clave_resaltada = (
            "visualizar"
            if vista_activa in ("editar", "confirmar_eliminar")
            else vista_activa
        )
        nav_html = ""
        for clave, etiqueta, icono in nav_items:
            clase_activa = "activo" if nav_clave_resaltada == clave else ""
            clase_salir = " btn-salir-nav" if clave == "salir" else ""
            nav_html += (
                f'<a class="nav-btn {clase_activa}{clase_salir}" '
                f'href="/?vista={escape(clave)}">{icono}<span>{escape(etiqueta)}</span></a>'
            )

        return f"""<!DOCTYPE html>
<html lang="es">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Agenda Telefónica | Estructura de Datos</title>
  <style>
    :root {{
      --bg: #07110d;
      --surface: #0d1d17;
      --surface-alt: #132a21;
      --border: #1f4435;
      --text: #f0fdf4;
      --muted: #9dc1b1;
      --primary: #34d399;
      --primary-dark: #059669;
      --success: #22c55e;
      --danger: #ef4444;
      --warn: #f59e0b;
    }}
    * {{ box-sizing: border-box; margin: 0; padding: 0; }}
    body {{
      font-family: 'Segoe UI', system-ui, -apple-system, sans-serif;
      background: radial-gradient(circle at top right, #063829 0%, #07110d 55%, #040a08 100%);
      color: var(--text);
      min-height: 100vh;
      padding: 24px 16px;
    }}
    .ico {{
      width: 16px;
      height: 16px;
      flex-shrink: 0;
      vertical-align: middle;
    }}
    .contenedor {{
      max-width: 1100px;
      margin: 0 auto;
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 16px;
      box-shadow: 0 24px 60px rgba(0, 0, 0, 0.55), 0 0 0 1px rgba(52, 211, 153, 0.08);
      overflow: hidden;
    }}
    header {{
      padding: 22px 28px;
      background: rgba(7, 17, 13, 0.85);
      border-bottom: 1px solid var(--border);
      display: flex;
      justify-content: space-between;
      align-items: center;
      flex-wrap: wrap;
      gap: 14px;
    }}
    .marca {{
      display: flex;
      align-items: center;
      gap: 12px;
    }}
    .marca-icono {{
      width: 44px;
      height: 44px;
      border-radius: 12px;
      background: linear-gradient(135deg, rgba(16, 185, 129, 0.24), rgba(5, 150, 105, 0.08));
      border: 1px solid rgba(52, 211, 153, 0.45);
      color: var(--primary);
      display: flex;
      align-items: center;
      justify-content: center;
    }}
    .marca-icono .ico {{ width: 22px; height: 22px; }}
    header h1 {{
      font-size: 1.45rem;
      font-weight: 700;
      letter-spacing: -0.02em;
    }}
    header p {{
      color: var(--muted);
      font-size: 0.88rem;
      margin-top: 3px;
    }}
    .header-badges {{
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 10px;
    }}
    .badge-capacidad, .badge-reloj {{
      background: var(--surface-alt);
      border: 1px solid var(--border);
      padding: 8px 14px;
      border-radius: 999px;
      font-size: 0.84rem;
      color: var(--primary);
      font-weight: 600;
      display: inline-flex;
      align-items: center;
      gap: 8px;
    }}
    .badge-reloj {{
      color: var(--text);
      border-color: rgba(52, 211, 153, 0.35);
    }}
    .badge-reloj .ico {{ color: var(--primary); }}
    nav {{
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      padding: 14px 28px;
      background: #091712;
      border-bottom: 1px solid var(--border);
    }}
    .nav-btn {{
      text-decoration: none;
      color: var(--muted);
      padding: 9px 15px;
      border-radius: 10px;
      font-size: 0.9rem;
      font-weight: 600;
      transition: all 0.18s ease;
      border: 1px solid transparent;
      display: inline-flex;
      align-items: center;
      gap: 7px;
    }}
    .nav-btn:hover {{
      color: var(--text);
      background: var(--surface-alt);
      border-color: var(--border);
    }}
    .nav-btn.activo {{
      background: linear-gradient(135deg, #10b981 0%, #059669 100%);
      color: #ffffff;
      border-color: #34d399;
      box-shadow: 0 4px 14px rgba(16, 185, 129, 0.28);
    }}
    .nav-btn.btn-salir-nav {{
      margin-left: auto;
      color: #fca5a5;
    }}
    .nav-btn.btn-salir-nav:hover {{
      background: rgba(220, 38, 38, 0.14);
      border-color: rgba(239, 68, 68, 0.4);
    }}
    .nav-btn.btn-salir-nav.activo {{
      background: linear-gradient(135deg, #ef4444 0%, #b91c1c 100%);
      border-color: var(--danger);
      color: #fff;
      box-shadow: 0 4px 14px rgba(220, 38, 38, 0.28);
    }}
    main {{
      padding: 28px;
    }}
    h2 {{
      font-size: 1.25rem;
      margin-bottom: 6px;
      display: flex;
      align-items: center;
      gap: 8px;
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
      font-size: 0.94rem;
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
      grid-template-columns: repeat(auto-fit, minmax(230px, 1fr));
      gap: 16px;
    }}
    .campo label {{
      display: block;
      font-size: 0.85rem;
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
      box-shadow: 0 0 0 3px rgba(52, 211, 153, 0.18);
    }}
    .acciones {{
      margin-top: 22px;
      display: flex;
      gap: 12px;
      flex-wrap: wrap;
    }}
    .btn {{
      border: none;
      padding: 10px 18px;
      border-radius: 10px;
      font-size: 0.92rem;
      font-weight: 600;
      letter-spacing: 0.01em;
      cursor: pointer;
      text-decoration: none;
      display: inline-flex;
      align-items: center;
      justify-content: center;
      gap: 7px;
      transition: all 0.18s ease;
    }}
    .btn:active {{ transform: scale(0.98); }}
    .btn-primario {{
      background: linear-gradient(135deg, #10b981 0%, #059669 100%);
      color: #ffffff;
      border: 1px solid rgba(52, 211, 153, 0.45);
      box-shadow: 0 4px 14px rgba(5, 150, 105, 0.3);
    }}
    .btn-primario:hover {{
      background: linear-gradient(135deg, #059669 0%, #047857 100%);
      transform: translateY(-1px);
      box-shadow: 0 6px 18px rgba(5, 150, 105, 0.42);
    }}
    .btn-secundario {{
      background: var(--surface-alt);
      color: var(--text);
      border: 1px solid var(--border);
    }}
    .btn-secundario:hover {{
      background: #1a382c;
      border-color: rgba(52, 211, 153, 0.45);
    }}
    .btn-peligro {{
      background: linear-gradient(135deg, #ef4444 0%, #dc2626 100%);
      color: #ffffff;
      box-shadow: 0 4px 12px rgba(220, 38, 38, 0.28);
    }}
    .btn-peligro:hover {{
      background: linear-gradient(135deg, #dc2626 0%, #b91c1c 100%);
      transform: translateY(-1px);
    }}
    .btn-mini {{
      padding: 6px 10px;
      font-size: 0.8rem;
      border-radius: 6px;
    }}
    .btn-fav-activo {{
      background: rgba(245, 158, 11, 0.2);
      color: #fcd34d;
      border: 1px solid rgba(245, 158, 11, 0.5);
    }}
    .btn-fav-inactivo {{
      background: rgba(148, 163, 184, 0.12);
      color: #cbd5e1;
      border: 1px solid var(--border);
    }}
    .grupo-acciones {{
      display: flex;
      gap: 6px;
      align-items: center;
      flex-wrap: nowrap;
    }}
    .tabla-wrap {{
      overflow-x: auto;
      border: 1px solid var(--border);
      border-radius: 10px;
      background: var(--bg);
      -webkit-overflow-scrolling: touch;
    }}
    table {{
      width: 100%;
      border-collapse: collapse;
      font-size: 0.9rem;
    }}
    th, td {{
      padding: 11px 12px;
      text-align: left;
      border-bottom: 1px solid var(--border);
      vertical-align: middle;
    }}
    th {{
      background: #091712;
      color: var(--muted);
      font-weight: 600;
      font-size: 0.78rem;
      text-transform: uppercase;
      letter-spacing: 0.04em;
      white-space: nowrap;
    }}
    tr:last-child td {{ border-bottom: none; }}
    tbody tr:hover {{ background: rgba(19, 42, 33, 0.6); }}
    .tag {{
      display: inline-block;
      padding: 3px 9px;
      border-radius: 999px;
      font-size: 0.78rem;
      font-weight: 600;
      white-space: nowrap;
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
      background: rgba(16, 185, 129, 0.16);
      color: #6ee7b7;
      border: 1px solid rgba(52, 211, 153, 0.4);
    }}
    .inicial {{
      display: inline-flex;
      align-items: center;
      justify-content: center;
      width: 30px;
      height: 30px;
      border-radius: 50%;
      background: linear-gradient(135deg, #10b981, #047857);
      color: #fff;
      font-weight: 700;
      font-size: 0.85rem;
    }}
    .tarjetas-kpi {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(190px, 1fr));
      gap: 14px;
      margin-bottom: 22px;
    }}
    .kpi {{
      background: var(--bg);
      border: 1px solid var(--border);
      border-radius: 12px;
      padding: 15px 16px;
      display: flex;
      justify-content: space-between;
      align-items: flex-start;
      gap: 10px;
    }}
    .kpi .etiqueta {{
      color: var(--muted);
      font-size: 0.8rem;
      margin-bottom: 6px;
    }}
    .kpi .valor {{
      font-size: 1.45rem;
      font-weight: 700;
      color: var(--primary);
    }}
    .kpi .kpi-ico {{
      padding: 8px;
      border-radius: 10px;
      background: rgba(16, 185, 129, 0.14);
      color: var(--primary);
    }}
    .kpi-warn .valor {{ color: var(--warn); }}
    .kpi-warn .kpi-ico {{ background: rgba(245, 158, 11, 0.14); color: var(--warn); }}
    .kpi-ok .valor {{ color: var(--success); }}
    .kpi-ok .kpi-ico {{ background: rgba(34, 197, 94, 0.14); color: var(--success); }}
    .panel-graficos {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
      gap: 16px;
      margin-bottom: 24px;
    }}
    .tarjeta-panel {{
      background: var(--bg);
      border: 1px solid var(--border);
      border-radius: 12px;
      padding: 18px;
    }}
    .tarjeta-panel h3 {{
      font-size: 1rem;
      margin-bottom: 14px;
      color: var(--text);
      display: flex;
      align-items: center;
      gap: 8px;
    }}
    .barra-item {{
      margin-bottom: 14px;
    }}
    .barra-item:last-child {{ margin-bottom: 0; }}
    .barra-cab {{
      display: flex;
      justify-content: space-between;
      font-size: 0.86rem;
      margin-bottom: 6px;
      color: var(--text);
    }}
    .barra-pista {{
      height: 12px;
      border-radius: 999px;
      background: var(--surface-alt);
      overflow: hidden;
      display: flex;
    }}
    .barra-seg-fav {{ background: var(--warn); height: 100%; }}
    .barra-seg-norm {{ background: var(--primary); height: 100%; }}
    .leyenda {{
      display: flex;
      gap: 14px;
      flex-wrap: wrap;
      margin-top: 12px;
      font-size: 0.8rem;
      color: var(--muted);
    }}
    .leyenda span {{
      display: inline-flex;
      align-items: center;
      gap: 6px;
    }}
    .punto {{
      width: 10px;
      height: 10px;
      border-radius: 50%;
      display: inline-block;
    }}
    .bloque-consulta {{
      background: var(--bg);
      border: 1px solid var(--border);
      border-radius: 12px;
      padding: 18px;
      margin-bottom: 18px;
    }}
    .bloque-consulta h3 {{
      font-size: 1rem;
      margin-bottom: 12px;
      color: var(--primary);
    }}
    .vacio {{
      padding: 28px 20px;
      text-align: center;
      color: var(--muted);
      border: 1px dashed var(--border);
      border-radius: 10px;
      background: rgba(7, 17, 13, 0.6);
    }}
    .ficha-confirmar {{
      background: var(--bg);
      border: 1px solid rgba(239, 68, 68, 0.45);
      border-radius: 12px;
      padding: 22px;
      max-width: 560px;
    }}
    .ficha-confirmar p {{
      color: var(--muted);
      margin-top: 6px;
      line-height: 1.5;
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
    @media (max-width: 768px) {{
      body {{ padding: 10px 8px; }}
      header {{ padding: 16px; }}
      header h1 {{ font-size: 1.2rem; }}
      nav {{
        padding: 10px 12px;
        gap: 6px;
      }}
      .nav-btn {{
        flex: 1 1 calc(50% - 6px);
        justify-content: center;
        font-size: 0.83rem;
        padding: 9px 8px;
      }}
      .nav-btn.btn-salir-nav {{
        margin-left: 0;
        flex: 1 1 100%;
      }}
      main {{ padding: 16px; }}
      .grid-form {{ grid-template-columns: 1fr; }}
      .tarjetas-kpi {{ grid-template-columns: repeat(2, 1fr); gap: 10px; }}
      .kpi {{ padding: 12px; }}
      .kpi .valor {{ font-size: 1.2rem; }}
      .acciones .btn {{ width: 100%; }}
      footer {{ padding: 12px 16px; }}
    }}
  </style>
</head>
<body>
  <div class="contenedor">
    <header>
      <div class="marca">
        <div class="marca-icono">{IconosSVG.PHONE}</div>
        <div>
          <h1>Agenda Telefónica POO</h1>
          <p>Vector fijo (100), Matriz 3×2 y Registros Encapsulados</p>
        </div>
      </div>
      <div class="header-badges">
        <div class="badge-reloj" title="Hora oficial de Ecuador (UTC-5)">
          {IconosSVG.CLOCK}
          <span>Ecuador: <span id="reloj-ecuador">{escape(PlantillaWeb._obtener_fecha_hora_ecuador())}</span> (UTC-5)</span>
        </div>
        <div class="badge-capacidad">
          {IconosSVG.USERS}
          <span>Vector: {agenda.cantidad} / {agenda.capacidad}</span>
        </div>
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
      <span>Tipos: int · float · char · str · bool</span>
    </footer>
  </div>
  <script>
    (function () {{
      var el = document.getElementById("reloj-ecuador");
      if (!el || typeof Intl === "undefined") return;
      function actualizar() {{
        try {{
          var ahora = new Date();
          var fmt = new Intl.DateTimeFormat("es-EC", {{
            timeZone: "America/Guayaquil",
            day: "2-digit",
            month: "2-digit",
            year: "numeric",
            hour: "2-digit",
            minute: "2-digit",
            second: "2-digit",
            hour12: false
          }});
          var partes = fmt.formatToParts(ahora);
          var dia = "", mes = "", anio = "", hora = "", min = "", seg = "";
          for (var i = 0; i < partes.length; i++) {{
            var p = partes[i];
            if (p.type === "day") dia = p.value;
            else if (p.type === "month") mes = p.value;
            else if (p.type === "year") anio = p.value;
            else if (p.type === "hour") hora = p.value;
            else if (p.type === "minute") min = p.value;
            else if (p.type === "second") seg = p.value;
          }}
          if (dia && mes && anio && hora) {{
            el.textContent = dia + "/" + mes + "/" + anio + " · " + hora + ":" + min + ":" + seg;
          }}
        }} catch (e) {{}}
      }}
      setInterval(actualizar, 1000);
    }})();
  </script>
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

        campos_html = PlantillaWeb._campos_contacto_html(
            v_nombres, v_telefono, v_correo, v_cat, v_edad, v_fav
        )
        deshabilitado = "disabled" if agenda.esta_llena() else ""

        return f"""
        <h2>{IconosSVG.USER_PLUS} Registrar Nuevo Contacto</h2>
        <p class="subtitulo">Todos los datos se validan en el servidor (incluyendo teléfonos duplicados).</p>
        <form method="POST" action="/registrar">
          {campos_html}
          <div class="acciones">
            <button class="btn btn-primario" type="submit" {deshabilitado}>
              {IconosSVG.USER_PLUS} Guardar en Vector
            </button>
            <a class="btn btn-secundario" href="/?vista=visualizar">
              {IconosSVG.USERS} Ver Contactos
            </a>
          </div>
        </form>"""

    @staticmethod
    def _vista_editar(
        agenda: AgendaTelefonica,
        indice: int,
        valores: list[str] | None,
    ) -> str:
        try:
            contacto = agenda.obtener_contacto_por_indice(indice)
        except ErrorAgenda as exc:
            return f"""
            <h2>{IconosSVG.EDIT} Editar Contacto</h2>
            <div class="alerta alerta-error">{escape(str(exc))}</div>
            <a class="btn btn-secundario" href="/?vista=visualizar">Volver a Visualizar</a>"""

        if valores:
            v_nombres, v_telefono, v_correo, v_cat, v_edad, v_fav = valores
        else:
            v_nombres = contacto.nombres
            v_telefono = contacto.telefono
            v_correo = contacto.correo
            v_cat = contacto.codigo_categoria
            v_edad = str(contacto.edad)
            v_fav = contacto.codigo_favorito

        campos_html = PlantillaWeb._campos_contacto_html(
            escape(v_nombres),
            escape(v_telefono),
            escape(v_correo),
            v_cat,
            escape(v_edad),
            v_fav,
        )

        return f"""
        <h2>{IconosSVG.EDIT} Editar Contacto #{indice + 1}</h2>
        <p class="subtitulo">Modifica los campos del registro. Se valida que el teléfono no pertenezca a otro contacto.</p>
        <form method="POST" action="/editar">
          <input type="hidden" name="indice" value="{indice}">
          {campos_html}
          <div class="acciones">
            <button class="btn btn-primario" type="submit">
              {IconosSVG.EDIT} Guardar Cambios
            </button>
            <a class="btn btn-secundario" href="/?vista=visualizar">Cancelar</a>
          </div>
        </form>"""

    @staticmethod
    def _vista_confirmar_eliminar(agenda: AgendaTelefonica, indice: int) -> str:
        try:
            contacto = agenda.obtener_contacto_por_indice(indice)
        except ErrorAgenda as exc:
            return f"""
            <h2>{IconosSVG.TRASH} Eliminar Contacto</h2>
            <div class="alerta alerta-error">{escape(str(exc))}</div>
            <a class="btn btn-secundario" href="/?vista=visualizar">Volver a Visualizar</a>"""

        return f"""
        <h2>{IconosSVG.TRASH} Confirmar Eliminación</h2>
        <p class="subtitulo">Esta acción eliminará el registro del vector fijo y actualizará la matriz 3×2.</p>
        <div class="ficha-confirmar">
          <strong>{escape(contacto.nombres)}</strong>
          <p>Teléfono: {escape(contacto.telefono)} · Correo: {escape(contacto.correo)}</p>
          <p>Categoría: {escape(contacto.categoria)} ({escape(contacto.codigo_categoria)}) · Edad: {contacto.edad} años</p>
          <form method="POST" action="/eliminar">
            <input type="hidden" name="indice" value="{indice}">
            <div class="acciones">
              <button class="btn btn-peligro" type="submit">
                {IconosSVG.TRASH} Confirmar Eliminación
              </button>
              <a class="btn btn-secundario" href="/?vista=visualizar">Cancelar</a>
            </div>
          </form>
        </div>"""

    @staticmethod
    def _vista_visualizar(agenda: AgendaTelefonica) -> str:
        pares = agenda.obtener_contactos_con_indice()
        reporte = agenda.generar_reporte_resumen()
        tarjetas_html = PlantillaWeb._renderizar_tarjetas_kpi(reporte)

        if len(pares) == 0:
            return f"""
            <h2>{IconosSVG.USERS} Visualizar Contactos</h2>
            <p class="subtitulo">Listado tabular desde el vector fijo con edición, favoritos y eliminación.</p>
            {tarjetas_html}
            <div class="vacio">
              No hay contactos registrados en el vector todavía.
              <div class="acciones" style="justify-content:center;">
                <a class="btn btn-primario" href="/?vista=registrar">
                  {IconosSVG.USER_PLUS} Registrar primer contacto
                </a>
              </div>
            </div>"""

        filas_html = PlantillaWeb._construir_filas_tabla(pares, origen="visualizar")
        return f"""
        <h2>{IconosSVG.USERS} Visualizar Contactos ({len(pares)})</h2>
        <p class="subtitulo">Gestiona favoritos, edita registros o elimina contactos con confirmación.</p>
        {tarjetas_html}
        <div class="tabla-wrap">
          <table>
            <thead>
              <tr>
                <th>#</th>
                <th>Inicial</th>
                <th>Nombres</th>
                <th>Teléfono</th>
                <th>Correo</th>
                <th>Categoría</th>
                <th>Edad</th>
                <th>Favorito</th>
                <th>Acciones</th>
              </tr>
            </thead>
            <tbody>
              {filas_html}
            </tbody>
          </table>
        </div>"""

    @staticmethod
    def _vista_consultar(
        resultados: list[tuple[int, Contacto]] | None,
        criterio: str,
        valor: str,
        hubo_consulta: bool,
        filtros_avanzados: list[str] | None,
        modo_consulta: str,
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

        f_texto = escape(filtros_avanzados[0]) if filtros_avanzados else ""
        f_tel = escape(filtros_avanzados[1]) if filtros_avanzados else ""
        f_cat = filtros_avanzados[2] if filtros_avanzados else ""
        f_fav = filtros_avanzados[3] if filtros_avanzados else ""
        f_emin = escape(filtros_avanzados[4]) if filtros_avanzados else ""
        f_emax = escape(filtros_avanzados[5]) if filtros_avanzados else ""

        opciones_cat_av = '<option value="">Todas</option>'
        for i in range(len(CODIGOS_CATEGORIA)):
            cod = CODIGOS_CATEGORIA[i]
            nom = NOMBRES_CATEGORIA[i]
            sel = "selected" if f_cat == cod else ""
            opciones_cat_av += f'<option value="{cod}" {sel}>{cod} - {escape(nom)}</option>'

        sel_fav_all = "selected" if f_fav == "" else ""
        sel_fav_s = "selected" if f_fav == "S" else ""
        sel_fav_n = "selected" if f_fav == "N" else ""

        bloque_resultados = ""
        if hubo_consulta and resultados is not None:
            if len(resultados) == 0:
                bloque_resultados = (
                    '<div class="vacio" style="margin-top:20px;">'
                    "No se encontraron contactos que coincidan con la búsqueda."
                    "</div>"
                )
            else:
                filas_html = PlantillaWeb._construir_filas_tabla(resultados, origen="consultar")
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
                        <th>Categoría</th>
                        <th>Edad</th>
                        <th>Favorito</th>
                        <th>Acciones</th>
                      </tr>
                    </thead>
                    <tbody>
                      {filas_html}
                    </tbody>
                  </table>
                </div>"""

        etiqueta_modo = (
            "Resultado de búsqueda avanzada" if modo_consulta == "avanzado" else "Búsqueda simple"
        )

        return f"""
        <h2>{IconosSVG.SEARCH} Consultar Contactos</h2>
        <p class="subtitulo">Consulta por un criterio específico o combina múltiples filtros en la búsqueda avanzada ({escape(etiqueta_modo)}).</p>

        <div class="bloque-consulta">
          <h3>Búsqueda Rápida por Criterio</h3>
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
              <button class="btn btn-primario" type="submit">
                {IconosSVG.SEARCH} Buscar por Criterio
              </button>
            </div>
          </form>
        </div>

        <div class="bloque-consulta">
          <h3>Búsqueda Avanzada (Filtros Combinables)</h3>
          <form method="POST" action="/consultar_avanzado">
            <div class="grid-form">
              <div class="campo">
                <label for="texto">Nombre o correo contiene</label>
                <input id="texto" name="texto" type="text"
                       placeholder="Ej. arias o @uea.edu.ec" value="{f_texto}">
              </div>
              <div class="campo">
                <label for="av_telefono">Teléfono contiene (dígitos)</label>
                <input id="av_telefono" name="telefono" type="text"
                       placeholder="Ej. 099" value="{f_tel}">
              </div>
              <div class="campo">
                <label for="av_categoria">Categoría</label>
                <select id="av_categoria" name="categoria">
                  {opciones_cat_av}
                </select>
              </div>
              <div class="campo">
                <label for="av_favorito">Favorito</label>
                <select id="av_favorito" name="favorito">
                  <option value="" {sel_fav_all}>Todos</option>
                  <option value="S" {sel_fav_s}>S - Solo favoritos</option>
                  <option value="N" {sel_fav_n}>N - No favoritos</option>
                </select>
              </div>
              <div class="campo">
                <label for="edad_min">Edad mínima (1-120)</label>
                <input id="edad_min" name="edad_min" type="number" min="1" max="120"
                       placeholder="Ej. 18" value="{f_emin}">
              </div>
              <div class="campo">
                <label for="edad_max">Edad máxima (1-120)</label>
                <input id="edad_max" name="edad_max" type="number" min="1" max="120"
                       placeholder="Ej. 60" value="{f_emax}">
              </div>
            </div>
            <div class="acciones">
              <button class="btn btn-primario" type="submit">
                {IconosSVG.SEARCH} Aplicar Búsqueda Avanzada
              </button>
              <a class="btn btn-secundario" href="/?vista=consultar">Limpiar Filtros</a>
            </div>
          </form>
        </div>
        {bloque_resultados}"""

    @staticmethod
    def _vista_reporte(reporte: ReporteResumen) -> str:
        matriz = reporte.matriz_conteo
        totales_cat = reporte.totales_categoria
        totales_fav = reporte.totales_favorito
        porc_cat = reporte.porcentajes_categoria
        total = reporte.total_contactos

        tarjetas_html = PlantillaWeb._renderizar_tarjetas_kpi(reporte)

        barras_html = ""
        for i in range(len(NOMBRES_CATEGORIA)):
            no_fav = matriz[i][0]
            fav = matriz[i][1]
            tot_i = totales_cat[i]
            pct_total = porc_cat[i]
            pct_fav_cat = (float(fav) * 100.0 / float(total)) if total > 0 else 0.0
            pct_norm_cat = (float(no_fav) * 100.0 / float(total)) if total > 0 else 0.0
            barras_html += f"""
            <div class="barra-item">
              <div class="barra-cab">
                <span><strong>{escape(NOMBRES_CATEGORIA[i])}</strong> ({escape(CODIGOS_CATEGORIA[i])})</span>
                <span>{tot_i} contactos · {pct_total:.2f}%</span>
              </div>
              <div class="barra-pista" title="Favoritos: {fav} | No favoritos: {no_fav}">
                <div class="barra-seg-fav" style="width:{pct_fav_cat:.2f}%"></div>
                <div class="barra-seg-norm" style="width:{pct_norm_cat:.2f}%"></div>
              </div>
            </div>"""

        porc_fav = reporte.porcentaje_favoritos
        porc_no_fav = (100.0 - porc_fav) if total > 0 else 0.0
        radio = 42.0
        circunferencia = 2.0 * 3.14159265 * radio
        trazo_fav = (porc_fav / 100.0) * circunferencia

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
        <h2>{IconosSVG.CHART} Reporte de Resumen</h2>
        <p class="subtitulo">Matriz 3×2 (Categoría × Condición de Favorito), gráficos por categoría e indicadores reales (float).</p>
        {tarjetas_html}

        <div class="panel-graficos">
          <div class="tarjeta-panel">
            <h3>{IconosSVG.CHART} Distribución por Categoría</h3>
            {barras_html}
            <div class="leyenda">
              <span><i class="punto" style="background:var(--warn);"></i> Favoritos</span>
              <span><i class="punto" style="background:var(--primary);"></i> No favoritos</span>
            </div>
          </div>

          <div class="tarjeta-panel">
            <h3>{IconosSVG.STAR_SOLID} Proporción de Favoritos</h3>
            <div style="display:flex;align-items:center;gap:20px;flex-wrap:wrap;">
              <svg width="112" height="112" viewBox="0 0 112 112" aria-label="Gráfico de favoritos">
                <circle cx="56" cy="56" r="{radio}" fill="none" stroke="#132a21" stroke-width="14"/>
                <circle cx="56" cy="56" r="{radio}" fill="none" stroke="#f59e0b" stroke-width="14"
                        stroke-dasharray="{trazo_fav:.2f} {circunferencia:.2f}"
                        transform="rotate(-90 56 56)" stroke-linecap="round"/>
                <text x="56" y="60" text-anchor="middle" fill="#f0fdf4"
                      font-size="16" font-weight="700">{porc_fav:.1f}%</text>
              </svg>
              <div style="font-size:0.9rem;line-height:1.8;">
                <div><span class="tag tag-fav">★ Favoritos: {totales_fav[1]}</span> ({porc_fav:.2f}%)</div>
                <div><span class="tag tag-normal">No favoritos: {totales_fav[0]}</span> ({porc_no_fav:.2f}%)</div>
                <div style="color:var(--muted);margin-top:4px;">Promedio de edad: <strong style="color:var(--text);">{reporte.promedio_edad:.2f} años</strong></div>
              </div>
            </div>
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
              <tr style="background:#091712;font-weight:700;">
                <td>Total General</td>
                <td>{totales_fav[0]}</td>
                <td>{totales_fav[1]}</td>
                <td>{total}</td>
                <td>{"100.00%" if total > 0 else "0.00%"}</td>
              </tr>
            </tbody>
          </table>
        </div>"""

    @staticmethod
    def _vista_salir() -> str:
        return f"""
        <h2>{IconosSVG.POWER} Salir de la Aplicación</h2>
        <p class="subtitulo">Los contactos registrados permanecen guardados en contactos.csv.</p>
        <div class="vacio">
          <p style="margin-bottom:16px;color:#e2e8f0;">
            ¿Deseas finalizar la ejecución del servidor web de la Agenda Telefónica?
          </p>
          <form method="POST" action="/salir">
            <div class="acciones" style="justify-content:center;">
              <button class="btn btn-peligro" type="submit">
                {IconosSVG.POWER} Confirmar y Salir
              </button>
              <a class="btn btn-secundario" href="/?vista=registrar">Volver al Menú</a>
            </div>
          </form>
        </div>"""

    @staticmethod
    def renderizar_despedida() -> str:
        return """<!DOCTYPE html>
<html lang="es">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Sesión Finalizada | Agenda Telefónica</title>
  <style>
    body {
      font-family: 'Segoe UI', system-ui, sans-serif;
      background: radial-gradient(circle at top right, #063829 0%, #07110d 60%, #040a08 100%);
      color: #f0fdf4;
      display: flex;
      align-items: center;
      justify-content: center;
      min-height: 100vh;
      margin: 0;
      padding: 16px;
    }
    .caja {
      background: #0d1d17;
      border: 1px solid #1f4435;
      border-radius: 14px;
      padding: 32px;
      max-width: 460px;
      text-align: center;
      box-shadow: 0 20px 50px rgba(0, 0, 0, 0.55);
    }
    h1 { font-size: 1.4rem; margin-bottom: 10px; color: #34d399; }
    p { color: #9dc1b1; line-height: 1.5; }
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
    def _campos_contacto_html(
        nombres: str,
        telefono: str,
        correo: str,
        categoria: str,
        edad: str,
        favorito: str,
    ) -> str:
        opciones_cat = ""
        for i in range(len(CODIGOS_CATEGORIA)):
            cod = CODIGOS_CATEGORIA[i]
            nom = NOMBRES_CATEGORIA[i]
            sel = "selected" if categoria == cod else ""
            opciones_cat += f'<option value="{cod}" {sel}>{cod} - {escape(nom)}</option>'

        sel_fav_n = "selected" if favorito == "N" else ""
        sel_fav_s = "selected" if favorito == "S" else ""

        return f"""
          <div class="grid-form">
            <div class="campo">
              <label for="nombres">Nombres completos (texto)</label>
              <input id="nombres" name="nombres" type="text" required minlength="2"
                     placeholder="Ej. Adriana Arias" value="{nombres}">
            </div>
            <div class="campo">
              <label for="telefono">Número telefónico (7 a 10 dígitos, único)</label>
              <input id="telefono" name="telefono" type="text" required pattern="[0-9]{{7,10}}"
                     title="Ingresa entre 7 y 10 dígitos numéricos"
                     placeholder="Ej. 0991234567" value="{telefono}">
            </div>
            <div class="campo">
              <label for="correo">Correo electrónico</label>
              <input id="correo" name="correo" type="email" required
                     placeholder="Ej. adriana@correo.com" value="{correo}">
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
                     placeholder="Ej. 22" value="{edad}">
            </div>
            <div class="campo">
              <label for="favorito">Contacto favorito (lógico: S / N)</label>
              <select id="favorito" name="favorito">
                <option value="N" {sel_fav_n}>N - No</option>
                <option value="S" {sel_fav_s}>S - Sí (Favorito)</option>
              </select>
            </div>
          </div>"""

    @staticmethod
    def _renderizar_tarjetas_kpi(reporte: ReporteResumen) -> str:
        tot_fav = reporte.totales_favorito[1]
        tot_no_fav = reporte.totales_favorito[0]
        return f"""
        <div class="tarjetas-kpi">
          <div class="kpi">
            <div>
              <div class="etiqueta">Total de contactos</div>
              <div class="valor">{reporte.total_contactos}</div>
            </div>
            <div class="kpi-ico">{IconosSVG.USERS}</div>
          </div>
          <div class="kpi kpi-warn">
            <div>
              <div class="etiqueta">Favoritos / Normales</div>
              <div class="valor">{tot_fav} / {tot_no_fav}</div>
            </div>
            <div class="kpi-ico">{IconosSVG.STAR_SOLID}</div>
          </div>
          <div class="kpi kpi-ok">
            <div>
              <div class="etiqueta">Promedio de edad</div>
              <div class="valor">{reporte.promedio_edad:.2f} años</div>
            </div>
            <div class="kpi-ico">{IconosSVG.CLOCK}</div>
          </div>
          <div class="kpi kpi-warn">
            <div>
              <div class="etiqueta">% Favoritos</div>
              <div class="valor">{reporte.porcentaje_favoritos:.2f}%</div>
            </div>
            <div class="kpi-ico">{IconosSVG.PERCENT}</div>
          </div>
        </div>"""

    @staticmethod
    def _construir_filas_tabla(
        pares: list[tuple[int, Contacto]], origen: str
    ) -> str:
        filas_html = ""
        for idx_vector, contacto in pares:
            fila = contacto.a_vector_fila()
            es_fav = contacto.favorito
            clase_fav = "btn-fav-activo" if es_fav else "btn-fav-inactivo"
            ico_fav = IconosSVG.STAR_SOLID if es_fav else IconosSVG.STAR_OUTLINE
            texto_fav = "Sí (S)" if es_fav else "No (N)"
            titulo_fav = "Quitar de favoritos" if es_fav else "Marcar como favorito"

            filas_html += f"""
            <tr>
              <td>{idx_vector + 1}</td>
              <td><span class="inicial">{escape(fila[0])}</span></td>
              <td>{escape(fila[1])}</td>
              <td>{escape(fila[2])}</td>
              <td>{escape(fila[3])}</td>
              <td><span class="tag tag-cat">{escape(fila[4])}</span> {escape(fila[5])}</td>
              <td>{escape(fila[6])}</td>
              <td>
                <form method="POST" action="/favorito" style="display:inline;">
                  <input type="hidden" name="indice" value="{idx_vector}">
                  <input type="hidden" name="origen" value="{escape(origen)}">
                  <button type="submit" class="btn btn-mini {clase_fav}" title="{titulo_fav}">
                    {ico_fav} {texto_fav}
                  </button>
                </form>
              </td>
              <td>
                <div class="grupo-acciones">
                  <a class="btn btn-mini btn-secundario"
                     href="/?vista=editar&idx={idx_vector}" title="Editar contacto">
                    {IconosSVG.EDIT} Editar
                  </a>
                  <a class="btn btn-mini btn-peligro"
                     href="/?vista=confirmar_eliminar&idx={idx_vector}" title="Eliminar contacto">
                    {IconosSVG.TRASH} Eliminar
                  </a>
                </div>
              </td>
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
                idx_str = obtener_parametro(params, "idx", "-1")
                try:
                    idx_num = int(idx_str)
                except ValueError:
                    idx_num = -1

                html_doc = PlantillaWeb.renderizar_pagina(
                    vista_activa=vista,
                    agenda=agenda_ref,
                    indice_edicion=idx_num if vista == "editar" else -1,
                    indice_eliminar=idx_num if vista == "confirmar_eliminar" else -1,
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

                elif parsed.path == "/editar":
                    indice_str = obtener_parametro(params, "indice", "-1")
                    nombres = obtener_parametro(params, "nombres")
                    telefono = obtener_parametro(params, "telefono")
                    correo = obtener_parametro(params, "correo")
                    categoria = obtener_parametro(params, "categoria")
                    edad = obtener_parametro(params, "edad")
                    favorito = obtener_parametro(params, "favorito")

                    try:
                        idx_num = int(indice_str)
                    except ValueError:
                        idx_num = -1

                    try:
                        actualizado = agenda_ref.editar_contacto(
                            indice=indice_str,
                            nombres=nombres,
                            telefono=telefono,
                            correo=correo,
                            codigo_categoria=categoria,
                            edad=edad,
                            favorito=favorito,
                        )
                        html_doc = PlantillaWeb.renderizar_pagina(
                            vista_activa="visualizar",
                            agenda=agenda_ref,
                            mensaje=f"Contacto '{actualizado.nombres}' actualizado correctamente.",
                            tipo_mensaje="exito",
                        )
                        self._enviar_html(html_doc, 200)
                    except ErrorAgenda as exc:
                        html_doc = PlantillaWeb.renderizar_pagina(
                            vista_activa="editar",
                            agenda=agenda_ref,
                            mensaje=str(exc),
                            tipo_mensaje="error",
                            indice_edicion=idx_num,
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
                            vista_activa="visualizar",
                            agenda=agenda_ref,
                            mensaje=f"Error inesperado al editar: {exc}",
                            tipo_mensaje="error",
                        )
                        self._enviar_html(html_doc, 500)

                elif parsed.path == "/eliminar":
                    indice_str = obtener_parametro(params, "indice", "-1")
                    try:
                        eliminado = agenda_ref.eliminar_contacto(indice_str)
                        html_doc = PlantillaWeb.renderizar_pagina(
                            vista_activa="visualizar",
                            agenda=agenda_ref,
                            mensaje=f"Contacto '{eliminado.nombres}' eliminado correctamente.",
                            tipo_mensaje="exito",
                        )
                        self._enviar_html(html_doc, 200)
                    except ErrorAgenda as exc:
                        html_doc = PlantillaWeb.renderizar_pagina(
                            vista_activa="visualizar",
                            agenda=agenda_ref,
                            mensaje=str(exc),
                            tipo_mensaje="error",
                        )
                        self._enviar_html(html_doc, 400)

                elif parsed.path == "/favorito":
                    indice_str = obtener_parametro(params, "indice", "-1")
                    try:
                        contacto = agenda_ref.alternar_favorito(indice_str)
                        estado_txt = "agregado a favoritos" if contacto.favorito else "quitado de favoritos"
                        html_doc = PlantillaWeb.renderizar_pagina(
                            vista_activa="visualizar",
                            agenda=agenda_ref,
                            mensaje=f"Contacto '{contacto.nombres}' {estado_txt}.",
                            tipo_mensaje="exito",
                        )
                        self._enviar_html(html_doc, 200)
                    except ErrorAgenda as exc:
                        html_doc = PlantillaWeb.renderizar_pagina(
                            vista_activa="visualizar",
                            agenda=agenda_ref,
                            mensaje=str(exc),
                            tipo_mensaje="error",
                        )
                        self._enviar_html(html_doc, 400)

                elif parsed.path == "/consultar":
                    criterio = obtener_parametro(params, "criterio", "nombre")
                    valor = obtener_parametro(params, "valor", "")
                    try:
                        resultados = agenda_ref.consultar_por_criterio_con_indice(
                            criterio, valor
                        )
                        html_doc = PlantillaWeb.renderizar_pagina(
                            vista_activa="consultar",
                            agenda=agenda_ref,
                            resultados_consulta=resultados,
                            criterio_actual=criterio,
                            valor_actual=valor,
                            hubo_consulta=True,
                            modo_consulta="simple",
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
                            modo_consulta="simple",
                        )
                        self._enviar_html(html_doc, 400)

                elif parsed.path == "/consultar_avanzado":
                    texto = obtener_parametro(params, "texto")
                    telefono = obtener_parametro(params, "telefono")
                    categoria = obtener_parametro(params, "categoria")
                    favorito = obtener_parametro(params, "favorito")
                    edad_min = obtener_parametro(params, "edad_min")
                    edad_max = obtener_parametro(params, "edad_max")
                    filtros = [texto, telefono, categoria, favorito, edad_min, edad_max]
                    try:
                        resultados = agenda_ref.consultar_avanzado(
                            texto=texto,
                            telefono=telefono,
                            categoria=categoria,
                            favorito=favorito,
                            edad_min=edad_min,
                            edad_max=edad_max,
                        )
                        html_doc = PlantillaWeb.renderizar_pagina(
                            vista_activa="consultar",
                            agenda=agenda_ref,
                            resultados_consulta=resultados,
                            hubo_consulta=True,
                            filtros_avanzados=filtros,
                            modo_consulta="avanzado",
                        )
                        self._enviar_html(html_doc, 200)
                    except ErrorAgenda as exc:
                        html_doc = PlantillaWeb.renderizar_pagina(
                            vista_activa="consultar",
                            agenda=agenda_ref,
                            mensaje=str(exc),
                            tipo_mensaje="error",
                            hubo_consulta=False,
                            filtros_avanzados=filtros,
                            modo_consulta="avanzado",
                        )
                        self._enviar_html(html_doc, 400)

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
