import pygame


class UI:
    def __init__(self):
        self.font = pygame.font.Font(None, 23)
        self.small = pygame.font.Font(None, 19)
        self.heading = pygame.font.Font(None, 31)

    def text(self, screen, value, pos, color=(230, 240, 245), font=None):
        screen.blit((font or self.font).render(str(value), True, color), pos)

    def button(self, screen, rect, label, selected=False, enabled=True):
        color = (38, 105, 113) if selected else (44, 65, 79)
        if not enabled:
            color = (35, 44, 52)
        pygame.draw.rect(screen, color, rect, border_radius=5)
        font = self.small
        text = font.render(str(label), True, (240, 245, 248) if enabled else (135, 145, 150))
        previous = screen.get_clip()
        screen.set_clip(rect.clip(previous))
        screen.blit(text, text.get_rect(center=rect.center))
        screen.set_clip(previous)

    def wrap(self, value, width):
        # Wrap long messages, including identifiers with no spaces.
        lines = []
        for paragraph in str(value).split('\n'):
            line = ''
            for word in paragraph.split():
                while self.small.size(word)[0] > width:
                    if line:
                        lines.append(line)
                        line = ''
                    end = 1
                    while end < len(word) and self.small.size(word[:end + 1])[0] <= width:
                        end += 1
                    lines.append(word[:end])
                    word = word[end:]
                candidate = (line + ' ' + word).strip()
                if line and self.small.size(candidate)[0] > width:
                    lines.append(line)
                    line = word
                else:
                    line = candidate
            lines.append(line)
        return lines

    def paragraph(self, screen, value, rect, color=(230, 240, 245)):
        previous = screen.get_clip()
        screen.set_clip(rect.clip(previous))
        for index, line in enumerate(self.wrap(value, rect.width)):
            self.text(screen, line, (rect.x, rect.y + index * 19), color, self.small)
        screen.set_clip(previous)
