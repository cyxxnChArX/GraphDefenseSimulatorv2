# Graph Defense Simulator

A two-dimensional graph-based defense simulator for the Data Structures course. The elevated network and the enemy maze are independent graphs with shared spatial coordinates. Prim, DFS and Dijkstra are implemented in Python without graph-algorithm libraries.

## Installation and execution

Use Python 3.10 or newer (Python 3.13 and Pygame 2.6.1 are supported by the project). From the repository root:

```powershell
python -m pip install -r requirements.txt
python main.py
```

The optional external JSON file dialog uses Tkinter (normally included with Python on Windows). Scenarios in `scenarios/` can also be selected directly from the menu. On Linux, install the distribution's Tkinter package if the file dialog is unavailable.

Run the algorithms and tests without opening the game:

```powershell
python main.py scenarios/training.json
python -m unittest discover -s tests -v
```

## Play

1. Select a JSON file and press **Configure selected**, or use **Browse JSON file**.
2. Edit the configuration if needed. K limits towers, D0 balances coverage and access, alpha penalizes dangerous corridors, beta increases range with height. Set the number of each enemy type (at least one in total). Restore JSON values returns to the file defaults. Edits apply only to this session.
3. Select **Generate plan**. Inspect Prim, tower scores, coverage and initial Dijkstra under **Plan**. Edit setup is available before the simulation starts.
4. Press **Start** or Space. Buy soldiers, open **Transport**, select an origin, destination, medium and passengers. For air, select the helicopter. Authorize the operation.
5. Use **Details** for individual positions, tower capacity, reserves, bridges, helicopters, transfers and enemy HP. **Dijkstra** shows the latest actual route decision; **History** records events and traversed edge IDs.
6. Use **Pause (P)** or Space to freeze logical time; inspection, purchases and transport orders remain available. Resume to advance time. **Exit to menu** asks for confirmation and abandons the session without assigning a game result. Escape requests exit; Escape again cancels confirmation.
7. Toggle **Coverage/RV (C)**, **Combat ranges (R)**, **Initial MST**, **Active routes** and **Edge IDs / weights**. Road labels show walking/motorcycle seconds; maze labels show physical travel seconds. Overlapping elevated roads are visually curved, and ground markers follow the displayed curves; geometry used by the algorithms does not change. A border and full-map range notice indicate a range whose circle boundary is outside the map. Select a tower in Details to inspect its own coverage and attack ranges.

Win by destroying every machine or surviving 300 logical seconds; lose if a living machine reaches the exit. An abandoned game is not a win or loss.

## Included scenarios

| JSON | Purpose |
| --- | --- |
| `training.json` | Original small tutorial (4 machines). |
| `extended.json` | Original larger network (12 machines). |
| `strategic.json` | Larger mixed-defense map, close infantry positions, multiple routes, two bridges, two helicopters and 38 enemies. |
| `bridge_test.json` | No detour around B1. Two motorcycle crossings destroy the bridge; a previously authorized walking transfer can wait at P1 until two workers repair it. |
| `endurance.json` | With defaults, deploy an infantry soldier to P1 by motorcycle before 40s to force a long detour and survive 300s; without defense, the convoy reaches the exit at 100s. |
| `backtrack.json` | With defaults, deploy infantry to P1 by motorcycle after 30s and before 46s. At 50s, inspect Dijkstra: the convoy avoids immediately returning to A and chooses B2-F-S. |

Bridge test recipe: start with default settings, pause immediately, buy six infantry soldiers. Authorize two separate single-passenger motorcycle transfers B -> P2 and one walking transfer B -> P2. Leave at least two available soldiers in the base. Resume. Both motorcycles complete B1 around 9s; the walking transfer stops at P1 around 10s, then resumes when reconstruction ends around 39s. Use Details and History to inspect the edge IDs. For rejection, try a new transfer from the base to P3 during the closure.

## Architecture

- `Modelos/`: graph structures, domain entities, states and event agenda.
- `Business/`: graph algorithms, planning, combat, transport, resources and logical simulation.
- `Persistencia/`: scenario JSON loading and validation.
- `Vista/`: Pygame views, controls and visual-only map geometry.
- `tests/`: automated regression tests. Pygame-specific smoke tests are skipped when Pygame is not installed.

The scenario JSON files describe both networks and initial resources. The `configuration` object defines K, D0, alpha and beta; `convoy` defines quantities of tanks, trucks and robots. The full schema and design decisions are described in the separate technical manual.
