import pygame
from pathlib import Path
from Vista.scenario_picker import ScenarioPicker
from Business.algorithms.depth_first_search import DepthFirstSearch
from Business.algorithms.dijkstra import Dijkstra
from Business.algorithms.prim import Prim
from Business.services.scenario_service import ScenarioService
from Business.services.tower_planning_service import TowerPlanningService
from Persistencia.json_scenario_repository import JsonScenarioRepository
from Vista.map_view import MapView
from Business.services.bridge_service import BridgeService
from Business.services.combat_service import CombatService
from Business.services.convoy_service import ConvoyService
from Business.services.ground_transport_service import GroundTransportService
from Business.services.soldier_service import SoldierService
from Business.simulation.simulation_engine import SimulationEngine
from Modelos.enums.game_state import GameState
from Modelos.enums.soldier_type import SoldierType
from Modelos.enums.ground_medium import GroundMedium
class GameWindow:
    def __init__(self):
        # Start the display system before creating the window.
        pygame.display.init()

        # Store the drawing surface so other methods can use it.
        self.screen = pygame.display.set_mode((1120, 680))

        # Set the title shown at the top of the window.
        pygame.display.set_caption("Graph Defense Simulator")
                # Prepare the font used to display file names.
        pygame.font.init()
        self.font = pygame.font.Font(None, 32)

        # Locate the scenarios folder relative to this project.
        project_root = Path(__file__).resolve().parents[1]
        picker = ScenarioPicker(project_root / "scenarios")
        self.scenario_files = picker.list_files()
                # No scenario is selected when the window opens.
        self.selected_path = None
          # Share Dijkstra between planning and movement services.
        dijkstra = Dijkstra()
        planner = TowerPlanningService(Prim(), DepthFirstSearch())
        self.scenario_service = ScenarioService(JsonScenarioRepository(), dijkstra, planner)

        # Connect the simulation engine to the existing game services.
        combat = CombatService()
        bridges = BridgeService()
        convoy = ConvoyService(dijkstra, combat)
        ground = GroundTransportService(dijkstra, combat, bridges)

        self.engine = SimulationEngine(SoldierService(), combat, convoy, ground, bridges)

        # Keep the loaded scenario so the map can draw it later.
        self.scenario = None
        self.map_view = MapView((40, 220, 1040, 420))
        self.status_message = "Select a scenario and press Enter."

    def run(self):
        # Limit how often the window is redrawn.
        frame_clock = pygame.time.Clock()
        running = True

        while running:
            # Convert the elapsed time from milliseconds to seconds.
            delta_seconds = frame_clock.tick(60) / 1000

            if self.scenario is not None and self.scenario.state is GameState.RUNNING:
                self.engine.advance(self.scenario, delta_seconds)

                if self.scenario.state is GameState.FINISHED:
                    self.status_message = f"Result: {self.scenario.result.value}"
            # Check whether the user clicked the close button.
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                 
                elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    # Find the row under the left mouse click.
                    for index, path in enumerate(self.scenario_files):
                        row = self.get_row_rect(index)

                        if row.collidepoint(event.pos):
                            self.selected_path = path
                            break
                    # A map click during the game can order a transfer.
                    if self.scenario is not None and self.scenario.state is GameState.RUNNING:
                        tower = self.map_view.get_tower_at(self.scenario, event.pos)
                        if tower is not None:
                            self.send_soldier_to_tower(tower)

                            
                elif event.type == pygame.KEYDOWN and event.key == pygame.K_RETURN:
                    self.load_selected_scenario()
                elif event.type == pygame.KEYDOWN and event.key == pygame.K_SPACE:
                    if self.scenario is not None and self.scenario.state is GameState.PLANNED:
                        self.engine.start(self.scenario)
                        self.status_message = "Simulation running."
                elif event.type == pygame.KEYDOWN and event.key == pygame.K_i:
                    if self.scenario is not None and self.scenario.state is GameState.RUNNING:
                        try:
                            # Ask the engine to buy an infantry soldier at the base.
                            soldier = self.engine.buy_soldier(self.scenario, SoldierType.INFANTRY)
                            balance = self.scenario.budget.get_available_balance()
                            self.status_message = f"Recruited {soldier.id} | Budget: {balance}"
                        except ValueError as error:
                            self.status_message = str(error)

            if running:
                # Draw the background and show it on the screen.
                self.screen.fill((16, 29, 36))
                                # Draw each file name on a separate row.
                for index, path in enumerate(self.scenario_files):
                    row = self.get_row_rect(index)

                    # Highlight the selected scenario before drawing its name.
                    if path == self.selected_path:
                        pygame.draw.rect(self.screen, (38, 86, 96), row, border_radius=6)

                    text = self.font.render(path.name, True, (230, 240, 245))
                    self.screen.blit(text, (row.x + 10, row.y + 8))
                # Display instructions or the result of the last load.
                message = self.font.render(self.status_message, True, (230, 240, 245))
                self.screen.blit(message, (40, 170))
                 # Draw the map only after a scenario has been loaded.
                if self.scenario is not None:
                    self.map_view.draw(self.screen, self.scenario)
                pygame.display.flip()
                frame_clock.tick(60)
        pygame.quit()
    def get_row_rect(self, index):
        # Use the same rectangle for drawing and detecting clicks.
        x = 30
        y = 32 + index * 45
        return pygame.Rect(x, y, 360, 40)

    def load_selected_scenario(self):
        if self.selected_path is None:
            self.status_message = "Select a scenario first."
            return

        try:
            # Load the JSON and build its defense plan.
            self.scenario = self.scenario_service.load(str(self.selected_path))
            self.map_view.fit(self.scenario)
            tower_count = len(self.scenario.towers)
            self.status_message = f"Loaded: {self.scenario.name} | Towers: {tower_count}"
        except (OSError, ValueError) as error:
            # Keep the window open and show why loading failed.
            self.status_message = f"Could not load the scenario: {error}"


    def send_soldier_to_tower(self, tower):
        base = self.scenario.base

        # Choose the first available soldier at the base.
        for soldier in self.scenario.get_soldiers_at(base.id):
            if soldier.is_available():
                try:
                    self.engine.request_ground_transfer(
                        self.scenario, [soldier.id], base.id, tower.id, GroundMedium.WALK
                    )
                    self.status_message = f"{soldier.id} is walking to {tower.id}."
                except ValueError as error:
                    self.status_message = str(error)
                return

        self.status_message = "No available soldiers at the base."

        