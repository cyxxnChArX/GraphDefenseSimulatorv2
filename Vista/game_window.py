import pygame
from pathlib import Path
from Vista.scenario_picker import ScenarioPicker
from Business.algorithms.depth_first_search import DepthFirstSearch
from Business.algorithms.dijkstra import Dijkstra
from Business.algorithms.prim import Prim
from Business.services.scenario_service import ScenarioService
from Business.services.tower_planning_service import TowerPlanningService
from Persistencia.json_scenario_repository import JsonScenarioRepository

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

    def run(self):
        # Limit how often the window is redrawn.
        frame_clock = pygame.time.Clock()
        running = True

        while running:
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
                pygame.display.flip()
                frame_clock.tick(60)
    def get_row_rect(self, index):
        # Use the same rectangle for drawing and detecting clicks.
        x = 30
        y = 32 + index * 45
        return pygame.Rect(x, y, 360, 40)

        # Release the window after the loop ends.
        pygame.quit()