# Graph Defense Simulator

**The Defeat of Dictator General P. Tardo** — Data Structures, Second Project.

A two-dimensional defense simulator developed in Python and Pygame. The player manages soldiers, towers and transportation to prevent an enemy convoy from reaching the maze exit. The elevated network and the enemy maze are independent graphs that share a coordinate system. Defense planning and navigation use custom graph algorithms, without external graph-algorithm libraries.

## Requirements

- Python 3.10 or newer. Python 3.13 is recommended for this project.
- Pygame 2.6.1 (specified in `requirements.txt`).
- Git, if cloning the repository.
- A desktop environment with a display, keyboard and mouse.
- Tkinter (optional), for browsing external JSON scenario files. It is normally included with Python on Windows.

## Installation and execution (Windows)

1. Download and install Python from [python.org](https://www.python.org/downloads/). Enable **Add Python to PATH** during installation.
2. Clone the repository using Git:

   ```powershell
   git clone https://github.com/cyxxnChArX/GraphDefenseSimulatorv2.git
   cd GraphDefenseSimulatorv2
   ```

   Alternatively, download the repository as a ZIP file from GitHub, extract it and open the folder containing `main.py` and `requirements.txt` in Visual Studio Code or a terminal. If the repository is private, an authorized GitHub account is required to access it.
3. Open a terminal in the project root, verify Python and install the dependencies:

   ```powershell
   python --version
   python -m pip install -r requirements.txt
   ```
4. Start the graphical application:

   ```powershell
   python main.py
   ```

If the `python` command is not recognized on Windows, try `py` instead or check that Python is installed and available in PATH.

### Optional virtual environment

To isolate project dependencies, run the following commands from the project root in PowerShell. Activation is not required when using the virtual environment's Python executable directly.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

On macOS or Linux, use:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python main.py
```

## Quick start

1. Select a scenario from the main menu and click **Configure selected (Enter)**. Use **Browse JSON file** to load an external scenario.
2. Review or edit the scenario settings. **Restore JSON values** restores the original values. Changes apply only to the current session.
3. Click **Generate plan** and inspect the initial defense plan under **Plan**.
4. Press **Start (Space)** to begin the simulation. Purchase soldiers using the buttons at the top of the screen.
5. Open **Transport**, select an origin, destination, transportation method and passengers. For air transportation, also select a helicopter. Click **Authorize transport**.
6. Use **Details**, **Dijkstra** and **History** to inspect entities, route decisions and simulation events.

### Main controls

| Control | Action |
| --- | --- |
| Space / Start | Start the game; then pause or resume it. |
| P / Pause / Resume | Pause or resume the logical clock. |
| I | Purchase an infantry soldier. |
| C / Coverage / RV | Toggle tower surveillance coverage. |
| R / Combat ranges | Toggle effective combat ranges. |
| Initial MST | Toggle the initial minimum spanning tree. |
| Active routes | Toggle active route overlays. |
| Edge IDs / weights | Toggle edge identifiers and travel times. |
| Mouse wheel | Scroll through panels containing additional information. |
| Exit to menu / Escape | Request to leave the game and return to the menu after confirmation. |

Destroy all enemy machines to win by elimination, or survive 300 logical seconds without an enemy reaching the exit to win by endurance. The player loses if a living enemy reaches the exit. Leaving a game early does not count as a win or loss.

## Included scenarios

Scenario files are located in `scenarios/`.

| File | Description |
| --- | --- |
| `training.json` | Introductory scenario for learning the mechanics. |
| `extended.json` | Larger network with additional routes and resources. |
| `strategic.json` | More complex map with diverse defensive positions and enemy units. |
| `bridge_test.json` | Bridge destruction, loss of connectivity and reconstruction. |
| `endurance.json` | Convoy diversion and victory by endurance. |
| `backtrack.json` | Reactive navigation and immediate backtracking prevention. |

## Optional verification

Inspect the initial defense plan and graph algorithm results without opening the graphical interface:

```powershell
python main.py scenarios/training.json
```

Run the automated tests from the project root:

```powershell
python -m unittest discover -s tests -v
```

Graphical smoke tests require Pygame and are skipped when it is unavailable. Running the tests is not required to start the game.

## Troubleshooting

- **ModuleNotFoundError: No module named 'pygame'**: run `python -m pip install -r requirements.txt` using the same Python interpreter that launches the game.
- **main.py or requirements.txt not found**: make sure the terminal is located in the project root.
- **The external file dialog is unavailable**: check whether Tkinter is installed. Linux users may need to install their distribution's Tkinter package. Alternatively, copy the JSON file into `scenarios/` and return to the main menu.

The separate technical manual and user manual provide detailed information about the system architecture, data structures, algorithms, JSON schema and gameplay.
