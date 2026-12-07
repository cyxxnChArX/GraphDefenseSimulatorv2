import pygame


class ConfigurationView:
    def __init__(self, ui, fields):
        self.ui = ui
        self.fields = fields
        self.values = {field[0]: str(field[2]) for field in fields}
        self.offset = 0
        self.active = None
        self.replace = False
        self.visible_rows = 9
        self.reset_rect = pygame.Rect(410, 714, 200, 42)
        self.apply_rect = pygame.Rect(850, 714, 200, 42)
        self.cancel_rect = pygame.Rect(630, 714, 200, 42)

    def reset(self):
        self.values = {field[0]: str(field[2]) for field in self.fields}
        self.active = None
        self.replace = False
        self.offset = 0

    def help_text(self, key):
        explanations = {
            "max_towers": "K is a limit, not a target. Only reachable candidates with new coverage are selected.",
            "reference_time": "D0: smaller values favor shorter walking times on the initial MST; larger values favor coverage.",
            "alpha": "Alpha: weight = travel time + alpha * potential damage. Zero ignores danger in route selection.",
            "beta": "Beta: effective range = base range * (1 + beta * tower height). Damage is unchanged.",
            "balance": "Starting funds. Soldiers and flights cost money; ground transfers are free.",
            "required_workers": "Available soldiers at the base are occupied until repairs finish.",
            "reconstruction_time": "Logical seconds required for this bridge to recover its full resistance.",
            "max_uses": "Number of flight operations, including all distribution legs in one use.",
            "speed": "Helicopter speed in meters per second along a straight line.",
            "cost": "Fixed price per authorized flight, regardless of passenger count.",
        }
        if key[0] == "convoy":
            return "Initial count of this enemy type. At least one enemy in total is required."
        return explanations.get(key[2], "")

    def field_rect(self, index):
        return pygame.Rect(650, 145 + index * 53, 250, 38)

    def scroll(self, amount):
        self.offset = max(0, min(self.offset + amount, max(0, len(self.fields) - self.visible_rows)))

    def handle(self, event):
        if event.type == pygame.MOUSEWHEEL:
            self.scroll(-event.y)
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.reset_rect.collidepoint(event.pos):
                self.reset()
                return None
            if self.apply_rect.collidepoint(event.pos):
                return 'apply'
            if self.cancel_rect.collidepoint(event.pos):
                return 'cancel'
            for index, field in enumerate(self.fields[self.offset:self.offset + self.visible_rows]):
                if self.field_rect(index).collidepoint(event.pos):
                    self.active = field[0]
                    self.replace = True
                    break
        elif event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                return 'cancel'
            if event.key == pygame.K_RETURN:
                return 'apply'
            if event.key == pygame.K_TAB:
                keys = [field[0] for field in self.fields]
                index = (keys.index(self.active) + 1) % len(keys) if self.active in keys else 0
                self.active = keys[index]
                self.replace = True
                if index < self.offset or index >= self.offset + self.visible_rows:
                    self.offset = min(index, max(0, len(keys) - self.visible_rows))
            elif self.active is not None:
                if event.key == pygame.K_a and event.mod & pygame.KMOD_CTRL:
                    self.replace = True
                elif event.key == pygame.K_BACKSPACE:
                    self.values[self.active] = '' if self.replace else self.values[self.active][:-1]
                    self.replace = False
                elif event.unicode and all(c in '0123456789.eE+-' for c in event.unicode):
                    old = '' if self.replace else self.values[self.active]
                    self.values[self.active] = (old + event.unicode)[:24]
                    self.replace = False
        return None

    def draw(self, screen, name, message):
        self.ui.text(screen, 'Scenario configuration', (40, 28), font=self.ui.heading)
        self.ui.text(screen, name + ' | Edit values before generating the defense plan.', (40, 72))
        self.ui.paragraph(screen, 'K limits towers. D0 balances access and coverage. Alpha controls route danger. Beta increases combat range with height. Bridge workers come from the base. Changes apply to this session only.', pygame.Rect(40, 100, 1180, 42))
        for index, field in enumerate(self.fields[self.offset:self.offset + self.visible_rows]):
            key, label, default, kind, minimum = field
            rect = self.field_rect(index)
            self.ui.text(screen, label, (70, rect.y + 9))
            self.ui.button(screen, rect, self.values[key] or ' ', key == self.active)
            self.ui.text(screen, f'JSON: {default}', (930, rect.y + 9), font=self.ui.small)
        hint_key = self.active
        for index, field in enumerate(self.fields[self.offset:self.offset + self.visible_rows]):
            if self.field_rect(index).collidepoint(pygame.mouse.get_pos()):
                hint_key = field[0]
        if hint_key is not None:
            self.ui.paragraph(screen, self.help_text(hint_key), pygame.Rect(40, 635, 1180, 40), (180, 220, 230))
        suffix = ' | Scroll for more' if len(self.fields) > self.visible_rows else ''
        self.ui.text(screen, f'Fields {self.offset + 1}-{min(len(self.fields), self.offset + self.visible_rows)} of {len(self.fields)}' + suffix, (40, 680))
        self.ui.button(screen, self.reset_rect, 'Restore JSON values')
        self.ui.button(screen, self.cancel_rect, 'Back')
        self.ui.button(screen, self.apply_rect, 'Generate plan')
        self.ui.paragraph(screen, message, pygame.Rect(40, 761, 1190, 37), (255, 205, 145))
