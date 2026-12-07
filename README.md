# Graph Defense Simulator

**La derrota del dictador General P. Tardo** — Segundo proyecto de Estructuras de Datos.

Simulador de defensa en dos dimensiones desarrollado en Python y Pygame. El jugador administra soldados, transportes y torres para impedir que un convoy enemigo llegue a la salida del laberinto. La planificación y la navegación utilizan algoritmos de grafos implementados en el proyecto.

## Requisitos

- Python 3.13 recomendado (la aplicación utiliza sintaxis de Python 3.10 o posterior).
- Pygame 2.6.1, especificado en `requirements.txt`.
- Git, si se desea clonar el repositorio.
- Entorno de escritorio con pantalla, teclado y mouse. Tkinter es opcional y se utiliza para abrir el selector de archivos JSON externos.

## Instalación en Windows

1. Instalar Python desde [python.org](https://www.python.org/downloads/). Durante la instalación, habilitar **Add Python to PATH**.
2. Clonar el repositorio o descargarlo como ZIP desde GitHub y descomprimirlo. Si se utiliza Git, ejecutar:

   ```powershell
   git clone https://github.com/cyxxnChArX/GraphDefenseSimulatorv2.git
   cd GraphDefenseSimulatorv2
   ```

   Si se descargó un ZIP, abrir la carpeta descomprimida que contiene `main.py` y `requirements.txt` en VS Code o en una terminal.
3. Comprobar la instalación de Python e instalar las dependencias:

   ```powershell
   python --version
   python -m pip install -r requirements.txt
   ```
4. Iniciar la aplicación desde la raíz del proyecto:

   ```powershell
   python main.py
   ```

Si `python` no se reconoce, probar con `py` en los comandos anteriores o verificar que Python esté instalado y disponible en PATH.

### Entorno virtual (opcional)

Para aislar las dependencias del proyecto, ejecutar estos comandos desde su raíz en PowerShell. No es necesario activar el entorno:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

En macOS o Linux, el procedimiento equivalente es:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python main.py
```

## Inicio rápido

1. Seleccionar un escenario en el menú y pulsar **Configure selected (Enter)**. También se puede cargar un JSON externo con **Browse JSON file**.
2. Revisar o modificar los parámetros de configuración. **Restore JSON values** recupera los valores originales del archivo.
3. Pulsar **Generate plan** e inspeccionar la planificación defensiva en **Plan**.
4. Pulsar **Start (Space)** para iniciar la simulación. Comprar soldados con los botones superiores.
5. En **Transport**, seleccionar el origen, destino, medio de transporte y soldados. Si el medio es aéreo, seleccionar también el helicóptero. Pulsar **Authorize transport**.
6. Consultar **Details**, **Dijkstra** e **History** para observar el estado de las entidades, las decisiones de ruta y los acontecimientos.

| Control | Acción |
| --- | --- |
| Espacio / Start | Iniciar la partida; después, pausar o reanudar. |
| P / Pause / Resume | Pausar o reanudar el reloj lógico. |
| I | Comprar un soldado de infantería. |
| C / Coverage / RV | Mostrar u ocultar la vigilancia de las torres. |
| R / Combat ranges | Mostrar u ocultar los alcances de combate. |
| Initial MST | Mostrar u ocultar el árbol mínimo inicial. |
| Active routes | Mostrar u ocultar las rutas activas. |
| Edge IDs / weights | Mostrar u ocultar identificadores y tiempos de las aristas. |
| Rueda del mouse | Desplazarse por los paneles que contienen más información. |
| Exit to menu / Escape | Solicitar la salida de la partida y regresar al menú tras confirmar. |

La partida termina al eliminar todas las máquinas enemigas, al llegar una máquina viva a la salida (derrota) o al alcanzar 300 segundos sin una llegada enemiga (victoria por resistencia). Abandonar una partida no asigna una victoria ni una derrota.

## Escenarios incluidos

Los archivos de escenario están en `scenarios/`.

| Archivo | Descripción |
| --- | --- |
| `training.json` | Escenario inicial para aprender las mecánicas. |
| `extended.json` | Red ampliada con más rutas y recursos. |
| `strategic.json` | Mapa de mayor complejidad con distintas posiciones defensivas y especialidades útiles. |
| `bridge_test.json` | Destrucción de puentes, pérdida de conectividad y reconstrucción. |
| `endurance.json` | Desvío del convoy y victoria por resistencia. |
| `backtrack.json` | Navegación reactiva y prevención del retroceso inmediato. |

## Verificación opcional

Los algoritmos pueden inspeccionarse sin abrir la interfaz gráfica:

```powershell
python main.py scenarios/training.json
```

Para ejecutar las pruebas automatizadas del repositorio:

```powershell
python -m unittest discover -s tests -v
```

Las pruebas gráficas requieren Pygame; si no está instalado, se omiten. Las pruebas no son necesarias para iniciar una partida.

## Solución de problemas

- **ModuleNotFoundError: No module named 'pygame'**: ejecutar `python -m pip install -r requirements.txt` con el mismo intérprete utilizado para iniciar el juego.
- **No se encuentra main.py o requirements.txt**: verificar que la terminal esté ubicada en la raíz del proyecto.
- **No se puede abrir el selector de archivos**: comprobar que Tkinter esté instalado. En Linux puede requerir el paquete de Tkinter de la distribución. Como alternativa, copiar el JSON a `scenarios/` y volver al menú principal.

El manual técnico y el manual de usuario desarrollan por separado la arquitectura, las estructuras de datos, los algoritmos, el esquema JSON y las reglas detalladas del sistema.
