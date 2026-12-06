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
from Modelos.units.soldier import SOLDIER_STATS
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
        # Place the recruitment buttons to the right of the scenario list.
        self.recruit_buttons = {
            SoldierType.INFANTRY: pygame.Rect(440, 40, 180, 42),
            SoldierType.SNIPER: pygame.Rect(630, 40, 180, 42),
            SoldierType.ARTILLERY: pygame.Rect(820, 40, 200, 42),
        }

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
                        # Check whether the player clicked a recruitment button.
                        for soldier_type, rect in self.recruit_buttons.items():
                            if rect.collidepoint(event.pos):
                                self.recruit_soldier(soldier_type)
                                break

                        # Keep the existing tower control.
                        tower = self.map_view.get_tower_at(self.scenario, event.pos)
                        if tower is not None:
                            medium = GroundMedium.WALK
                            if pygame.key.get_mods() & pygame.KMOD_SHIFT:
                                medium = GroundMedium.MOTORCYCLE

                            self.send_soldier_to_tower(tower, medium)
                        

                            
                elif event.type == pygame.KEYDOWN and event.key == pygame.K_RETURN:
                    self.load_selected_scenario()
                
                elif event.type == pygame.KEYDOWN and event.key == pygame.K_SPACE:
                    if self.scenario is not None and self.scenario.state is GameState.PLANNED:
                        self.engine.start(self.scenario)
                        self.status_message = "Simulation running."
                
                elif event.type == pygame.KEYDOWN and event.key == pygame.K_i:
                    self.recruit_soldier(SoldierType.INFANTRY)
                
                elif event.type == pygame.KEYDOWN and event.key == pygame.K_c:
                    if self.scenario is not None:
                        # Toggle coverage each time the player presses C.
                        self.map_view.show_coverage = not self.map_view.show_coverage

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
                self.draw_recruit_buttons()
                self.draw_indicators()
                pygame.display.flip()
                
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


    def send_soldier_to_tower(self, tower, medium=GroundMedium.WALK):
        base = self.scenario.base
        free_spaces = tower.get_available_capacity()

        if free_spaces == 0:
            self.status_message = "Destination tower has no free spaces."
            return

        # A motorcycle can carry two soldiers if the tower has room.
        passenger_limit = 1
        if medium is GroundMedium.MOTORCYCLE and free_spaces >= 2:
            passenger_limit = 2

        passenger_ids = []
        for soldier in self.scenario.get_soldiers_at(base.id):
            if soldier.is_available():
                passenger_ids.append(soldier.id)

            if len(passenger_ids) == passenger_limit:
                break

        if not passenger_ids:
            self.status_message = "No available soldiers at the base."
            return

        try:
            # Send all passengers in one transfer so they share the same vehicle.
            transfer = self.engine.request_ground_transfer(
                self.scenario, passenger_ids, base.id, tower.id, medium
            )
            self.status_message = f"{transfer.id}: {medium.value} to {tower.id}"
        except ValueError as error:
            self.status_message = str(error)
    def recruit_soldier(self, soldier_type):
        if self.scenario is None or self.scenario.state is not GameState.RUNNING:
            return

        try:
            # The engine checks the budget and places the soldier at the base.
            soldier = self.engine.buy_soldier(self.scenario, soldier_type)
            balance = self.scenario.budget.get_available_balance()
            self.status_message = f"Recruited {soldier.id} | Budget: {balance}"
        except ValueError as error:
            self.status_message = str(error)
    def draw_recruit_buttons(self):
        if self.scenario is None or self.scenario.state is not GameState.RUNNING:
            return

        for soldier_type, rect in self.recruit_buttons.items():
            # The first value in the soldier stats is its purchase cost.
            cost = SOLDIER_STATS[soldier_type][0]
            label = f"{soldier_type.value.title()} {cost}"

            pygame.draw.rect(self.screen, (38, 86, 96), rect, border_radius=6)
            text = self.font.render(label, True, (230, 240, 245))
            self.screen.blit(text, text.get_rect(center=rect.center))

    def draw_indicators(self):
        if self.scenario is None:
            return

        # Read the current values directly from the scenario.
        seconds = self.scenario.clock.current_time
        balance = self.scenario.budget.get_available_balance()

        label = f"Time: {seconds:.1f} s   |   Available budget: {balance}"
        text = self.font.render(label, True, (230, 240, 245))
        self.screen.blit(text, (440, 105))

        