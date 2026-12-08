import importlib
import importlib.util
import os
import sys
import unittest
from types import ModuleType, SimpleNamespace
from unittest.mock import Mock, patch

from Modelos.enums.game_state import GameState
from Modelos.enums.soldier_type import SoldierType
from Modelos.enums.ground_medium import GroundMedium


class Phase6UIControlTests(unittest.TestCase):
    """Exercise the actual handlers without requiring a display or a pygame installation."""

    def setUp(self):
        from test_scenario_integration import Phase6Tests
        self.core = Phase6Tests()
        self.core.setUp()
        self.modules = ('Vista.game_window', 'Vista.configuration_view', 'Vista.inspection_view',
                        'Vista.map_view', 'Vista.transport_panel', 'Vista.ui')
        self.previous = {name: sys.modules.get(name) for name in self.modules}
        if importlib.util.find_spec('pygame') is None:
            pygame = ModuleType('pygame')
            pygame.Rect = Mock()
            self.patch = patch.dict(sys.modules, {'pygame': pygame})
            self.patch.start()
            self.addCleanup(self.patch.stop)
        self.window_class = importlib.import_module('Vista.game_window').GameWindow
        self.config_class = importlib.import_module('Vista.configuration_view').ConfigurationView
        self.inspection_class = importlib.import_module('Vista.inspection_view').InspectionView
        self.map_class = importlib.import_module('Vista.map_view').MapView
        self.addCleanup(self.restore_modules)

    def restore_modules(self):
        for name, previous in self.previous.items():
            if previous is None:
                sys.modules.pop(name, None)
            else:
                sys.modules[name] = previous

    def window(self):
        window = self.window_class.__new__(self.window_class)
        window.scenario = self.core.load('training')
        window.engine = self.core.engine
        window.screen_state = 'game'
        window.paused = False
        window.confirm_exit = False
        window.tab = 'Details'
        window.inspection = SimpleNamespace(offset=0)
        window.picker = Mock()
        window.picker.list_files.return_value = []
        window.status_message = ''
        window.engine.start(window.scenario)
        return window

    def test_pause_freezes_all_events_and_resume_does_not_catch_up(self):
        window = self.window()
        scenario = window.scenario
        soldier = window.engine.buy_soldier(scenario, SoldierType.INFANTRY)
        transfer = window.engine.request_ground_transfer(scenario, [soldier.id], 'B', 'P1', GroundMedium.MOTORCYCLE)
        window.advance_frame(2)
        before = transfer.get_position(2)
        window.toggle_pause()
        window.advance_frame(40)
        self.assertEqual(scenario.clock.current_time, 2)
        self.assertEqual(transfer.get_position(2), before)
        self.assertEqual(transfer.state.value, 'in_progress')
        window.toggle_pause()
        window.advance_frame(2)
        self.assertEqual(scenario.clock.current_time, 4)
        self.assertEqual(transfer.state.value, 'finished')

    def test_exit_confirmation_cancels_or_discards_without_fake_result(self):
        window = self.window()
        scenario = window.scenario
        window.open_menu()
        self.assertTrue(window.paused)
        self.assertTrue(window.confirm_exit)
        self.assertIs(window.scenario, scenario)
        window.handle_button('cancel_exit')
        self.assertFalse(window.confirm_exit)
        self.assertTrue(window.paused)
        window.open_menu()
        window.open_menu()
        self.assertIsNone(window.scenario)
        self.assertEqual(window.screen_state, 'menu')
        self.assertIsNone(scenario.result)
        self.assertTrue(scenario.event_agenda.is_empty())
        self.assertFalse(window.paused)

    def test_restore_original_configuration(self):
        raw = self.core.service.load_unplanned(str(self.core.root / 'training.json'))
        view = self.config_class(Mock(), self.core.config.fields(raw))
        original = view.values.copy()
        view.values['convoy', '', 'tank'] = '100'
        view.offset = 2
        view.active = ('convoy', '', 'tank')
        view.reset()
        self.assertEqual(view.values, original)
        self.assertIsNone(view.active)
        self.assertEqual(view.offset, 0)
        self.assertIn('MST', view.help_text(('config', '', 'reference_time')))

    def test_details_reports_selected_tower_and_completed_edges(self):
        window = self.window()
        soldier = window.engine.buy_soldier(window.scenario, SoldierType.INFANTRY)
        transfer = window.engine.request_ground_transfer(window.scenario, [soldier.id], 'B', 'P1', GroundMedium.MOTORCYCLE)
        window.advance_frame(4)
        inspector = self.inspection_class(Mock(), self.core.combat)
        lines = inspector.details(window.scenario, 'P1')
        self.assertIn('  Completed edges: R1', lines)
        self.assertIn('Watched corridors: C1', lines)
        self.assertTrue(any(soldier.id in line and 'range' in line for line in lines))
        self.assertIn('No active tower here. Stationed soldiers cannot attack.', inspector.details(window.scenario, 'X'))
        self.assertEqual(transfer.state.value, 'finished')


@unittest.skipUnless(importlib.util.find_spec('pygame') is not None, 'Pygame not installed; run locally after installing requirements')
class Phase6PygameSmokeTests(unittest.TestCase):
    """Real off-screen Pygame drawing and controls when pygame is installed."""

    def setUp(self):
        os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
        os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')
        import pygame
        from Vista.game_window import GameWindow
        self.pygame = pygame
        self.window = GameWindow()
        self.addCleanup(pygame.quit)

    def test_draw_menu_setup_plan_transport_and_finish(self):
        window = self.window
        window.draw()
        window.selected_path = next(p for p in window.scenario_files if p.name == 'training.json')
        window.load_selected_scenario()
        window.draw()
        window.configuration_view.values['config', '', 'beta'] = '20'
        window.generate_plan()
        window.draw()
        window.start_game()
        window.recruit_soldier(SoldierType.SNIPER)
        window.transport.destination = 'P1'
        window.transport.medium = 'motorcycle'
        window.transport.selected = [next(iter(window.scenario.soldiers))]
        window.transport.submit(window.scenario, window.engine)
        window.advance_frame(4)
        window.draw()
        self.assertTrue(window.map_view.full_ranges)
        for tab in ('Plan', 'Details', 'Dijkstra', 'History'):
            window.tab = tab
            window.draw()
        window.advance_frame(300)
        self.assertIs(window.scenario.state, GameState.FINISHED)
        window.draw()
        window.open_menu()
        window.draw()

    def test_real_clicks_pause_and_abandon(self):
        window = self.window
        window.selected_path = next(p for p in window.scenario_files if p.name == 'strategic.json')
        window.load_selected_scenario()
        window.generate_plan()
        window.start_game()
        window.draw()
        for action in ('pause', 'menu', 'cancel_exit', 'menu', 'menu'):
            rect = window.buttons[action]
            window.handle(self.pygame.event.Event(self.pygame.MOUSEBUTTONDOWN, button=1, pos=rect.center))
            window.draw()
        self.assertEqual(window.screen_state, 'menu')
