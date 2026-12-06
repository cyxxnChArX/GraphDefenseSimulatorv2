import pygame


class GameWindow:
    def __init__(self):
        # Start the display system before creating the window.
        pygame.display.init()

        # Store the drawing surface so other methods can use it.
        self.screen = pygame.display.set_mode((1120, 680))

        # Set the title shown at the top of the window.
        pygame.display.set_caption("Graph Defense Simulator")

    def run(self):
        # Limit how often the window is redrawn.
        frame_clock = pygame.time.Clock()
        running = True

        while running:
            # Check whether the user clicked the close button.
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False

            if running:
                # Draw the background and show it on the screen.
                self.screen.fill((16, 29, 36))
                pygame.display.flip()
                frame_clock.tick(60)

        # Release the window after the loop ends.
        pygame.quit()