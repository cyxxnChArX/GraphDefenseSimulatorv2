from pathlib import Path

import pygame

from Business.algorithms.depth_first_search import DepthFirstSearch
from Business.algorithms.dijkstra import Dijkstra
from Business.algorithms.prim import Prim
from Business.services.air_transport_service import AirTransportService
from Business.services.bridge_service import BridgeService
from Business.services.combat_service import CombatService
from Business.services.convoy_service import ConvoyService
from Business.services.ground_transport_service import GroundTransportService
from Business.services.scenario_configuration_service import ScenarioConfigurationService
from Business.services.scenario_service import ScenarioService
from Business.services.soldier_service import SoldierService
from Business.services.tower_planning_service import TowerPlanningService
from Business.simulation.simulation_engine import SimulationEngine
from Modelos.enums.game_state import GameState
from Modelos.enums.soldier_type import SoldierType
from Modelos.units.soldier import SOLDIER_STATS
from Persistencia.json_scenario_repository import JsonScenarioRepository
from Vista.configuration_view import ConfigurationView
from Vista.inspection_view import InspectionView
from Vista.map_view import MapView
from Vista.scenario_picker import ScenarioPicker
from Vista.transport_panel import TransportPanel
from Vista.ui import UI


class GameWindow:
    def __init__(self):
        pygame.display.init()
        pygame.font.init()
        try:
            self.screen = pygame.display.set_mode((1280, 800), pygame.SCALED)
        except pygame.error:
            self.screen = pygame.display.set_mode((1280, 800))
        pygame.display.set_caption('Graph Defense Simulator')
        self.ui = UI()
        project_root = Path(__file__).resolve().parents[1]
        self.picker = ScenarioPicker(project_root / 'scenarios')
        self.scenario_files = self.picker.list_files()
        self.selected_path = None
        self.menu_offset = 0
        dijkstra = Dijkstra()
        planner = TowerPlanningService(Prim(), DepthFirstSearch())
        self.scenario_service = ScenarioService(JsonScenarioRepository(), dijkstra, planner)
        self.configuration_service = ScenarioConfigurationService()
        self.combat = CombatService()
        bridges = BridgeService()
        convoy = ConvoyService(dijkstra, self.combat)
        ground = GroundTransportService(dijkstra, self.combat, bridges)
        air = AirTransportService(self.combat)
        self.engine = SimulationEngine(SoldierService(), self.combat, convoy, ground, bridges, air)
        self.scenario = None
        self.raw_name = ''
        self.configuration_view = None
        self.transport = None
        self.inspection = InspectionView(self.ui, self.combat)
        self.map_view = MapView((20, 143, 802, 568))
        self.panel = pygame.Rect(834, 143, 426, 608)
        self.screen_state = 'menu'
        self.paused = False
        self.confirm_exit = False
        self.tab = 'Plan'
        self.selected_position = None
        self.status_message = 'Select a JSON scenario.'
        self.buttons = {}
        self.menu_rows = {}

    def button(self, key, label, rect, selected=False, enabled=True):
        area = pygame.Rect(rect)
        self.ui.button(self.screen, area, label, selected, enabled)
        if enabled:
            self.buttons[key] = area

    def run(self):
        clock = pygame.time.Clock()
        running = True
        try:
            while running:
                delta = clock.tick(60) / 1000
                self.advance_frame(delta)
                for event in pygame.event.get():
                    if event.type == pygame.QUIT:
                        running = False
                        break
                    try:
                        self.handle(event)
                    except (ValueError, OSError) as error:
                        self.status_message = str(error)
                if running:
                    self.draw()
                    pygame.display.flip()
        finally:
            pygame.quit()

    def advance_frame(self, delta):
        if self.screen_state != 'game' or self.scenario.state is not GameState.RUNNING or self.paused:
            return
        self.engine.advance(self.scenario, delta)
        if self.scenario.state is GameState.FINISHED:
            self.status_message = 'Result: ' + self.scenario.result.value
            if self.tab == 'Transport':
                self.tab = 'Details'
                self.inspection.offset = 0

    def handle(self, event):
        if self.screen_state == 'config':
            action = self.configuration_view.handle(event)
            if action == 'apply':
                self.generate_plan()
            elif action == 'cancel':
                self.screen_state = 'game' if self.scenario is not None else 'menu'
                self.status_message = 'Configuration cancelled.'
            return
        if self.confirm_exit and self.screen_state == 'game':
            if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                self.handle_button('cancel_exit')
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                for action in ('menu', 'cancel_exit'):
                    rect = self.buttons.get(action)
                    if rect is not None and rect.collidepoint(event.pos):
                        self.handle_button(action)
                        break
            return
        if event.type == pygame.MOUSEWHEEL:
            if self.screen_state == 'menu':
                self.menu_offset = max(0, min(self.menu_offset - event.y, max(0, len(self.scenario_files) - 10)))
            elif self.tab == 'Transport':
                self.transport.handle(event, self.scenario, self.engine)
            else:
                self.inspection.scroll(-event.y * 3)
            return
        if event.type == pygame.KEYDOWN:
            if self.screen_state == 'menu' and event.key == pygame.K_RETURN:
                self.load_selected_scenario()
            elif self.screen_state == 'game':
                if event.key == pygame.K_SPACE and self.scenario.state is GameState.PLANNED:
                    self.start_game()
                elif event.key in (pygame.K_p, pygame.K_SPACE) and self.scenario.state is GameState.RUNNING:
                    self.toggle_pause()
                elif event.key == pygame.K_i:
                    self.recruit_soldier(SoldierType.INFANTRY)
                elif event.key == pygame.K_c:
                    self.map_view.show_coverage = not self.map_view.show_coverage
                elif event.key == pygame.K_r:
                    self.map_view.show_ranges = not self.map_view.show_ranges
                elif event.key == pygame.K_ESCAPE:
                    self.open_menu()
            return
        if event.type != pygame.MOUSEBUTTONDOWN or event.button != 1:
            return
        for action, rect in self.buttons.items():
            if rect.collidepoint(event.pos):
                self.handle_button(action)
                return
        if self.screen_state == 'menu':
            for path, rect in self.menu_rows.items():
                if rect.collidepoint(event.pos):
                    self.selected_path = path
                    self.status_message = 'Selected: ' + path.name
                    return
        elif self.screen_state == 'game':
            position = self.map_view.get_position_at(self.scenario, event.pos)
            if position is not None:
                self.selected_position = position.id
                if self.tab == 'Transport' and self.scenario.state is GameState.RUNNING:
                    self.transport.choose_position(position.id)
                else:
                    self.tab = 'Details'
                    self.inspection.offset = 0
            elif self.tab == 'Transport' and self.scenario.state is GameState.RUNNING:
                message = self.transport.handle(event, self.scenario, self.engine)
                if message:
                    self.status_message = message

    def handle_button(self, action):
        if action == 'browse':
            path = self.picker.browse()
            if path is not None:
                self.selected_path = path
                self.load_selected_scenario()
        elif action == 'load':
            self.load_selected_scenario()
        elif action == 'menu':
            self.open_menu()
        elif action == 'pause':
            self.toggle_pause()
        elif action == 'cancel_exit':
            self.confirm_exit = False
            self.status_message = 'Exit cancelled. Resume when ready.'
        elif action == 'labels':
            self.map_view.show_labels = not self.map_view.show_labels
        elif action == 'edit':
            self.screen_state = 'config'
            self.status_message = 'Edit settings and generate a new plan.'
        elif action == 'start':
            self.start_game()
        elif action.startswith('tab:'):
            self.tab = action[4:]
            self.inspection.offset = 0
        elif action.startswith('buy:'):
            self.recruit_soldier(SoldierType(action[4:]))
        elif action == 'coverage':
            self.map_view.show_coverage = not self.map_view.show_coverage
        elif action == 'ranges':
            self.map_view.show_ranges = not self.map_view.show_ranges
        elif action == 'mst':
            self.map_view.show_mst = not self.map_view.show_mst
        elif action == 'routes':
            self.map_view.show_routes = not self.map_view.show_routes

    def open_menu(self):
        if self.scenario is not None and self.scenario.state is GameState.RUNNING and not self.confirm_exit:
            self.confirm_exit = True
            self.paused = True
            self.status_message = 'Abandon this simulation? No victory or defeat will be recorded.'
            return
        if self.scenario is not None and self.scenario.state is GameState.RUNNING:
            self.scenario.event_agenda.clear()
        self.paused = False
        self.confirm_exit = False
        self.scenario = None
        self.screen_state = 'menu'
        self.scenario_files = self.picker.list_files()
        self.status_message = 'Select a JSON scenario.'

    def toggle_pause(self):
        if self.scenario.state is GameState.RUNNING and not self.confirm_exit:
            self.paused = not self.paused
            self.status_message = 'Paused: inspect or order transports. Resume to advance time.' if self.paused else 'Simulation resumed.'

    def load_selected_scenario(self):
        if self.selected_path is None:
            raise ValueError('Select a scenario first.')
        raw = self.scenario_service.load_unplanned(str(self.selected_path))
        self.raw_name = raw.name
        self.configuration_view = ConfigurationView(self.ui, self.configuration_service.fields(raw))
        self.screen_state = 'config'
        self.status_message = 'Scenario validated. Review settings before planning.'

    def generate_plan(self):
        # Start from the source each time, so a rejected edit cannot damage a plan.
        raw = self.scenario_service.load_unplanned(str(self.selected_path))
        self.configuration_service.apply(raw, self.configuration_view.values)
        self.scenario_service.prepare(raw)
        self.scenario = raw
        self.paused = False
        self.confirm_exit = False
        self.map_view.fit(raw)
        self.transport = TransportPanel(self.ui, raw)
        self.selected_position = raw.base.id
        self.tab = 'Plan'
        self.inspection.offset = 0
        self.screen_state = 'game'
        self.status_message = 'Plan ready. Inspect results, edit setup, or press Space to start.'

    def start_game(self):
        self.paused = False
        self.confirm_exit = False
        self.engine.start(self.scenario)
        self.tab = 'Transport'
        self.status_message = 'Game started. Buy soldiers, select origin and destination, then authorize transport.'

    def recruit_soldier(self, soldier_type):
        if self.scenario is None or self.scenario.state is not GameState.RUNNING:
            return
        soldier = self.engine.buy_soldier(self.scenario, soldier_type)
        self.status_message = f'{soldier.id} recruited ({soldier_type.value})'

    def draw(self):
        self.buttons = {}
        self.screen.fill((16, 29, 36))
        if self.screen_state == 'config':
            self.configuration_view.draw(self.screen, self.raw_name, self.status_message)
        elif self.screen_state == 'menu':
            self.draw_menu()
        else:
            self.draw_game()

    def draw_menu(self):
        self.menu_rows = {}
        self.ui.text(self.screen, 'Graph Defense Simulator', (40, 30), font=self.ui.heading)
        self.ui.text(self.screen, 'Choose a scenario from the list or browse for any JSON file.', (40, 78))
        for index, path in enumerate(self.scenario_files[self.menu_offset:self.menu_offset + 10]):
            rect = pygame.Rect(40, 120 + index * 48, 660, 40)
            self.menu_rows[path] = rect
            self.ui.button(self.screen, rect, path.name, path == self.selected_path)
        self.button('load', 'Configure selected (Enter)', (740, 120, 260, 42))
        self.button('browse', 'Browse JSON file', (740, 174, 260, 42))
        self.ui.paragraph(self.screen, self.status_message, pygame.Rect(40, 660, 1190, 80), (255, 205, 145))

    def draw_game(self):
        scenario = self.scenario
        running = scenario.state is GameState.RUNNING
        planned = scenario.state is GameState.PLANNED
        available = scenario.budget.get_available_balance()
        reserved = scenario.budget.get_reserved_balance()
        self.ui.text(self.screen, scenario.name, (20, 12), font=self.ui.heading)
        self.ui.text(self.screen, f'Time {scenario.clock.current_time:.1f}/300 s | Budget {available} | Reserved {reserved} | Enemies {scenario.convoy.alive_count()}/{len(scenario.convoy.units)} | {"PAUSED" if self.paused and running else scenario.state.value}', (20, 47))
        self.ui.text(self.screen, f'Available soldiers: {len(scenario.get_available_soldiers())}/{len(scenario.soldiers)} | Tower reservations: {sum(t.reservation_count() for t in scenario.towers.values())}', (20, 71), font=self.ui.small)
        if planned:
            self.button('start', 'Start (Space)', (20, 99, 140, 32))
            self.button('edit', 'Edit setup', (168, 99, 140, 32))
            self.button('menu', 'Other scenario', (316, 99, 140, 32))
        elif running:
            for i, soldier_type in enumerate(SoldierType):
                self.button('buy:' + soldier_type.value, f'Buy {soldier_type.value} ({SOLDIER_STATS[soldier_type][0]})', (20 + i * 177, 99, 170, 32))
            if self.confirm_exit:
                self.button('cancel_exit', 'Keep playing', (552, 99, 126, 32))
                self.button('menu', 'Confirm exit', (686, 99, 132, 32))
            else:
                self.button('pause', 'Resume (P)' if self.paused else 'Pause (P)', (552, 99, 126, 32), self.paused)
                self.button('menu', 'Exit to menu', (686, 99, 132, 32))
        else:
            self.button('menu', 'New scenario', (20, 99, 140, 32))
            self.ui.text(self.screen, 'Result: ' + scenario.result.value, (180, 105), (255, 205, 145))
        for index, tab in enumerate(('Plan', 'Transport', 'Details', 'Dijkstra', 'History')):
            self.button('tab:' + tab, tab, (834 + index * 86, 99, 82, 32), self.tab == tab, tab != 'Transport' or running)
        origin = self.transport.origin if self.tab == 'Transport' and running else None
        destination = self.transport.destination if self.tab == 'Transport' and running else None
        self.map_view.draw(self.screen, scenario, self.combat, self.selected_position if self.tab == 'Details' else None, origin, destination)
        self.button('coverage', 'Coverage / RV (C)', (20, 718, 178, 31), self.map_view.show_coverage)
        self.button('ranges', 'Combat ranges (R)', (205, 718, 178, 31), self.map_view.show_ranges)
        self.button('mst', 'Initial MST', (390, 718, 150, 31), self.map_view.show_mst)
        self.button('routes', 'Active routes', (547, 718, 150, 31), self.map_view.show_routes)
        self.button('labels', 'Edge IDs / weights', (704, 718, 118, 31), self.map_view.show_labels)
        pygame.draw.rect(self.screen, (23, 40, 49), self.panel)
        if self.tab == 'Transport' and running:
            self.transport.draw(self.screen, scenario, self.panel)
        else:
            if self.tab == 'Plan':
                lines = self.inspection.planning(scenario)
            elif self.tab == 'Dijkstra':
                lines = self.inspection.navigation(scenario, self.engine.convoy)
            elif self.tab == 'History':
                lines = self.inspection.history(scenario)
            else:
                lines = self.inspection.details(scenario, self.selected_position)
            self.inspection.draw(self.screen, self.panel, lines)
        self.ui.paragraph(self.screen, self.status_message, pygame.Rect(20, 760, 1238, 38), (255, 205, 145))
