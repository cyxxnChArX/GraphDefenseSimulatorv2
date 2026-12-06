import pygame
from Modelos.enums.ground_medium import GroundMedium
from Modelos.graph.bridge import Bridge


class MapView:
    def __init__(self, area):
        # Reserve part of the window for the map.
        self.area = pygame.Rect(area)
                # Use a small font for map labels.
        self.label_font = pygame.font.Font(None, 22)
        # Show tower coverage when the player enables it.
        self.show_coverage = False

    def fit(self, scenario):
        # Use both graphs to calculate one shared scale.
        vertices = scenario.elevated_graph.get_vertices() + scenario.maze_graph.get_vertices()

        x_values = [vertex.x for vertex in vertices]
        y_values = [vertex.y for vertex in vertices]

        min_x = min(x_values)
        max_x = max(x_values)
        min_y = min(y_values)
        max_y = max(y_values)

        self.center_x = (min_x + max_x) / 2
        self.center_y = (min_y + max_y) / 2

        # Keep a margin and avoid division by zero if vertices share an axis.
        scale_x = (self.area.width - 40) / max(max_x - min_x, 1)
        scale_y = (self.area.height - 40) / max(max_y - min_y, 1)
        self.scale = min(scale_x, scale_y)

    def point_to_screen(self, x, y):
        # Convert world coordinates to screen pixels.
        screen_x = self.area.centerx + (x - self.center_x) * self.scale
        screen_y = self.area.centery - (y - self.center_y) * self.scale
        return round(screen_x), round(screen_y)

    def to_screen(self, vertex):
        # Use the same conversion for graph vertices.
        return self.point_to_screen(vertex.x, vertex.y)
    
    def draw_edges(self, screen, edges, color, width=2):
        # Draw each edge using the coordinates of its two endpoints.
        for edge in edges:
            vertex_a, vertex_b = edge.get_endpoints()
            start = self.to_screen(vertex_a)
            end = self.to_screen(vertex_b)

            pygame.draw.line(screen, color, start, end, width)

    def draw(self, screen, scenario):
        pygame.draw.rect(screen, (23, 40, 49), self.area)
        # Draw connections first so the vertices remain visible on top.
                # Draw all connections in both graphs.
        self.draw_edges(screen, scenario.maze_graph.get_edges(), (55, 120, 145))
                # Highlight the corridors watched by the selected towers.
        if self.show_coverage:
            covered_ids = scenario.defense_plan.get_covered_corridors()

            for corridor_id in covered_ids:
                corridor = scenario.maze_graph.get_edge(corridor_id)
                start = self.to_screen(corridor.vertex_a)
                end = self.to_screen(corridor.vertex_b)
                pygame.draw.line(screen, (95, 175, 195), start, end, 8)

        # Draw the active convoy route over the coverage.
        convoy = scenario.convoy
        if convoy.route is not None and not convoy.is_eliminated():
            self.draw_edges(screen, convoy.route.edges, (255, 165, 90), width=4)

        self.draw_edges(screen, scenario.elevated_graph.get_edges(), (155, 125, 65))
        

        # Highlight the minimum spanning tree from the existing defense plan.
        mst_edges = scenario.defense_plan.mst_edges
        self.draw_edges(screen, mst_edges, (95, 225, 145), width=4)

        # Draw maze vertices as blue circles.
        # Draw maze vertices and identify the convoy's entry and exit.
        for vertex in scenario.maze_graph.get_vertices():
            x, y = self.to_screen(vertex)

            if vertex.is_entry():
                label = f"Entry {vertex.id}"
                color = (120, 205, 255)
            elif vertex.is_exit():
                label = f"Exit {vertex.id}"
                color = (255, 145, 145)
            else:
                label = vertex.id
                color = (100, 190, 220)

            pygame.draw.circle(screen, color, (x, y), 7)
            text = self.label_font.render(label, True, (230, 240, 245))
            screen.blit(text, (x + 10, y - 22))
        # Draw elevated positions after the edges so their symbols stay visible.
        for vertex in scenario.elevated_graph.get_vertices():
            x, y = self.to_screen(vertex)
            label = vertex.id

            if vertex.is_base():
                # Mark the base with a white triangle.
                points = [(x, y - 8), (x - 8, y + 6), (x + 8, y + 6)]
                pygame.draw.polygon(screen, (235, 240, 245), points)
                 # Count the soldiers currently at the base.
                soldiers_at_base = scenario.get_soldiers_at(vertex.id)
                label = f"Base {vertex.id} | Soldiers: {len(soldiers_at_base)}"

            elif scenario.get_tower(vertex.id) is not None:
                # Mark a selected tower with a larger orange square.
                pygame.draw.rect(screen, (245, 155, 65), (x - 7, y - 7, 14, 14))
                tower = scenario.get_tower(vertex.id)
                label = f"Tower {tower.id} | {tower.occupant_count()} in, {tower.reservation_count()} reserved"

            else:
                # Keep the small yellow square for other elevated positions.
                pygame.draw.rect(screen, (235, 195, 100), (x - 4, y - 4, 9, 9))

            text = self.label_font.render(label, True, (230, 240, 245))
            screen.blit(text, (x + 10, y - 22))
        self.draw_bridges(screen, scenario)
        self.draw_transfers(screen, scenario)
        self.draw_convoy(screen, scenario)

    def draw_convoy(self, screen, scenario):
        convoy = scenario.convoy
        alive = convoy.alive_count()

        if alive == 0:
            return

        # Ask the model where the convoy is at the current simulation time.
        world_x, world_y = convoy.get_position(scenario.clock.current_time)
        x, y = self.point_to_screen(world_x, world_y)

        # Draw a ring so the maze vertex remains visible inside it.
        pygame.draw.circle(screen, (255, 115, 90), (x, y), 11, width=3)

        label = self.label_font.render(f"Enemies: {alive}", True, (255, 190, 175))
        screen.blit(label, (x + 14, y + 6))

    def draw_transfers(self, screen, scenario):
        current_time = scenario.clock.current_time
        mouse_position = pygame.mouse.get_pos()
        hovered_labels = []

        for transfer in scenario.get_active_transfers():
            world_x, world_y = transfer.get_position(current_time)
            x, y = self.point_to_screen(world_x, world_y)

            # Draw each marker at its actual position on the route.
            if transfer.medium is GroundMedium.MOTORCYCLE:
                pygame.draw.rect(screen, (255, 195, 90), (x - 8, y - 4, 16, 8))
            else:
                pygame.draw.circle(screen, (180, 145, 255), (x, y), 6)

            # Collect every transfer under the pointer, including overlapping ones.
            hit_area = pygame.Rect(x - 12, y - 12, 24, 24)
            if hit_area.collidepoint(mouse_position):
                count = transfer.get_soldier_count()
                hovered_labels.append(f"{transfer.id} | {transfer.medium.value} x{count}")

        # Display one row per transfer in the corner of the map.
        for index, label in enumerate(hovered_labels):
            text = self.label_font.render(label, True, (240, 240, 245), (23, 40, 49))
            screen.blit(text, (self.area.left + 10, self.area.top + 10 + index * 22))
    
    
    def get_tower_at(self, scenario, mouse_position):
        # Find the tower whose map marker contains the click.
        for tower in scenario.towers.values():
            x, y = self.to_screen(tower.position)
            click_area = pygame.Rect(x - 10, y - 10, 20, 20)

            if click_area.collidepoint(mouse_position):
                return tower

        return None
    def draw_bridges(self, screen, scenario):
        for edge in scenario.elevated_graph.get_edges():
            # Only bridges have resistance and can collapse.
            if not isinstance(edge, Bridge):
                continue

            world_x, world_y = edge.get_midpoint()
            x, y = self.point_to_screen(world_x, world_y)

            label = f"{edge.id}: {edge.current_resistance}/{edge.max_resistance}"
            color = (235, 205, 120)

            if edge.is_destroyed():
                color = (240, 105, 105)
                label += " - closed"

            # Place the bridge label below the edge and the tower labels above it.
            pygame.draw.circle(screen, color, (x, y), 5)
            text = self.label_font.render(label, True, color)
            screen.blit(text, (x + 8, y + 8))