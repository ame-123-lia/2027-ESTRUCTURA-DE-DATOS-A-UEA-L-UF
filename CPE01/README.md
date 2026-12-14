# Agenda Telefónica Web (CPE01)

Aplicación web desarrollada en **Python** con **Programación Orientada a Objetos (POO)** para gestionar una agenda telefónica utilizando **vectores**, **matrices** y **registros encapsulados** (sin uso de diccionarios ni conjuntos en la lógica de la agenda).

## Requisitos

- **Python 3.10 o superior** (no requiere instalar paquetes externos; utiliza únicamente la biblioteca estándar de Python).

## Estructura del proyecto

- `main.py`: Punto de entrada que inicia el servidor web local en `http://127.0.0.1:8080/`.
- `contacto.py`: Clase `Contacto` (registro con atributos encapsulados, validaciones y conversiones de tipos).
- `agenda.py`: Clases `AgendaTelefonica` y `ReporteResumen` (vector fijo de contactos, matriz `3×2` de resumen, búsquedas por criterio y persistencia en `contactos.csv`).
- `servidor_web.py`: Clases `PlantillaWeb` y `ServidorAgendaWeb` (servidor HTTP e interfaz web con el menú completo).
- `excepciones.py`: Excepciones personalizadas para validación y control de errores.
- `test_agenda.py`: Pruebas unitarias y de integración HTTP.

## Cómo levantar el proyecto

1. Abre una terminal en la raíz del repositorio (o dentro de la carpeta `CPE01`).
2. Ejecuta:

```bash
python CPE01/main.py
```

*(Si ya estás dentro de `CPE01`, ejecuta `python main.py`.)*

3. Se abrirá automáticamente el navegador en:

```text
http://127.0.0.1:8080/
```

4. Para detener la aplicación, usa la opción **5. Salir** en el menú web o presiona `Ctrl + C` en la terminal.

## Opciones del menú web

1. **Registrar:** Agrega un contacto validando nombres, teléfono (7 a 10 dígitos, sin duplicados), correo, categoría (`F` Familia, `T` Trabajo, `O` Otro), edad (`1` a `120`) y favorito (`S` / `N`).
2. **Visualizar:** Muestra los registros almacenados en el vector en formato tabular.
3. **Consultar:** Permite buscar contactos por nombre, teléfono, categoría o estado de favorito.
4. **Reporte de Resumen:** Presenta la matriz `3×2` (*Categoría × Favorito*), totales, porcentaje de favoritos, porcentaje por categoría y promedio de edad.
5. **Salir:** Detiene el servidor web de forma ordenada.

## Ejecutar las pruebas

Desde la raíz del repositorio:

```bash
python -m unittest discover -s CPE01 -p "test_*.py" -v
```
