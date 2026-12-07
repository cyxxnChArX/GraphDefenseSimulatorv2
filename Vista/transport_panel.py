import pygame

from Modelos.enums.ground_medium import GroundMedium


class TransportPanel:
    def __init__(self, ui, scenario):
        self.ui = ui
        self.origin = scenario.base.id
        self.destination = next(iter(scenario.towers), self.origin)
        self.medium = 'walk'
        self.helicopter_id = next(iter(scenario.helicopters), None)
        self.selected = []
        self.pick_origin = False
        self.offset = 0
        self.buttons = {}
        self.soldier_rows = {}

    def choose_position(self, vertex_id):
        if self.pick_origin:
            self.origin = vertex_id
            self.selected.clear()
            self.offset = 0
            self.pick_origin = False
        else:
            self.destination = vertex_id

    def available(self, scenario):
        soldiers = [s for s in scenario.get_soldiers_at(self.origin) if s.is_available()]
        ids = {s.id for s in soldiers}
        self.selected = [id for id in self.selected if id in ids]
        self.offset = max(0, min(self.offset, len(soldiers) - 7))
        return soldiers

    def limit(self):
        return {'walk': 1, 'motorcycle': 2, 'air': 4}[self.medium]

    def cycle(self, options, current):
        if not options:
            return None
        return options[(options.index(current) + 1) % len(options)] if current in options else options[0]

    def submit(self, scenario, engine):
        selected = self.selected.copy()
        self.available(scenario)
        if selected != self.selected:
            raise ValueError('Selected soldiers changed availability; select again')
        if self.medium == 'air':
            operation = engine.request_air_transfer(scenario, self.helicopter_id,
                                                    self.selected, self.origin, self.destination)
        else:
            operation = engine.request_ground_transfer(scenario, self.selected, self.origin,
                                                       self.destination, GroundMedium(self.medium))
        self.selected.clear()
        return f'{operation.id} authorized: {self.origin} -> {self.destination}'

    def handle(self, event, scenario, engine):
        if event.type == pygame.MOUSEWHEEL:
            self.offset -= event.y
            self.available(scenario)
            return None
        if event.type != pygame.MOUSEBUTTONDOWN or event.button != 1:
            return None
        for action, rect in self.buttons.items():
            if not rect.collidepoint(event.pos):
                continue
            if action == 'pick_origin':
                self.pick_origin = True
            elif action == 'pick_destination':
                self.pick_origin = False
            elif action == 'next_origin':
                self.pick_origin = True
                self.choose_position(self.cycle(list(scenario.elevated_graph.vertices), self.origin))
            elif action == 'next_destination':
                self.pick_origin = False
                self.choose_position(self.cycle(list(scenario.elevated_graph.vertices), self.destination))
            elif action in ('walk', 'motorcycle', 'air'):
                self.medium = action
                self.selected = self.selected[:self.limit()]
            elif action == 'helicopter':
                self.helicopter_id = self.cycle(list(scenario.helicopters), self.helicopter_id)
            elif action == 'send':
                return self.submit(scenario, engine)
            return None
        for soldier_id, rect in self.soldier_rows.items():
            if rect.collidepoint(event.pos):
                if soldier_id in self.selected:
                    self.selected.remove(soldier_id)
                elif len(self.selected) < self.limit():
                    self.selected.append(soldier_id)
                else:
                    return f'Maximum {self.limit()} passengers for this medium.'
        return None

    def draw(self, screen, scenario, rect):
        self.buttons = {}
        self.soldier_rows = {}
        x, y, w = rect.x + 10, rect.y + 8, rect.width - 20
        def button(action, label, bx, by, bw, active=False):
            area = pygame.Rect(bx, by, bw, 30)
            self.buttons[action] = area
            self.ui.button(screen, area, label, active)

        self.ui.text(screen, 'Order transport', (x, y), font=self.ui.heading)
        y += 34
        button('pick_origin', 'Pick origin: ' + self.origin, x, y, w - 78, self.pick_origin)
        button('next_origin', 'Next', x + w - 72, y, 72)
        y += 36
        button('pick_destination', 'Pick destination: ' + self.destination, x, y, w - 78, not self.pick_origin)
        button('next_destination', 'Next', x + w - 72, y, 72)
        y += 36
        self.ui.text(screen, 'Click an elevated vertex on the map or use Next.', (x, y), font=self.ui.small)
        y += 24
        for index, medium in enumerate(('walk', 'motorcycle', 'air')):
            bw = (w - 10) // 3
            button(medium, medium.title(), x + index * (bw + 5), y, bw, self.medium == medium)
        y += 36
        if self.medium == 'air':
            helicopter = scenario.get_helicopter(self.helicopter_id)
            label = 'No helicopters' if helicopter is None else f'{helicopter.id}: {helicopter.get_remaining_uses()} uses | cost {helicopter.cost}'
            button('helicopter', label + ' (cycle)', x, y, w)
            y += 34
            if helicopter is not None:
                location = helicopter.position.id if helicopter.position else 'in flight'
                self.ui.text(screen, f'{location} | {"available" if helicopter.is_available() else "unavailable"}', (x, y), font=self.ui.small)
                y += 19
        else:
            self.ui.text(screen, 'Ground transport: no economic cost.', (x, y), font=self.ui.small)
            y += 22
        tower = scenario.get_tower(self.destination)
        if tower is not None:
            self.ui.text(screen, f'Destination free spaces: {tower.get_available_capacity()}/3', (x, y), font=self.ui.small)
            y += 20
            if self.medium == 'air':
                self.ui.text(screen, 'Surplus goes to nearest available towers or base.', (x, y), font=self.ui.small)
                y += 19
        soldiers = self.available(scenario)
        self.ui.text(screen, f'Available at origin: {len(soldiers)} | Selected: {len(self.selected)}/{self.limit()}', (x, y), font=self.ui.small)
        y += 24
        for soldier in soldiers[self.offset:self.offset + 7]:
            area = pygame.Rect(x, y, w, 27)
            self.soldier_rows[soldier.id] = area
            mark = '[x]' if soldier.id in self.selected else '[ ]'
            self.ui.button(screen, area, f'{mark} {soldier.id} - {soldier.soldier_type.value}', soldier.id in self.selected)
            y += 30
        self.ui.text(screen, 'Scroll to see more soldiers.', (x, y), font=self.ui.small)
        self.ui.paragraph(screen, 'Selected: ' + (', '.join(self.selected) or 'none'), pygame.Rect(x, y + 20, w, 38))
        button('send', 'Authorize transport', x, rect.bottom - 40, w)
