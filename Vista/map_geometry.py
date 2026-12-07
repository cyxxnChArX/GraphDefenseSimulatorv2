from math import hypot


class MapGeometry:
    """Visual offsets only. They never change the coordinates or graph costs."""

    @staticmethod
    def overlaps(a, b, c, d):
        dx, dy = b[0] - a[0], b[1] - a[1]
        length = hypot(dx, dy)
        if length == 0:
            return False
        # Both ends must lie on the same line (allow one pixel for rounding).
        for point in (c, d):
            if abs(dx * (point[1] - a[1]) - dy * (point[0] - a[0])) / length > 1:
                return False
        first = ((c[0] - a[0]) * dx + (c[1] - a[1]) * dy) / length
        second = ((d[0] - a[0]) * dx + (d[1] - a[1]) * dy) / length
        return min(length, max(first, second)) - max(0, min(first, second)) > 1

    def offsets(self, edges, to_screen):
        offsets = {}
        # Keep shorter edges straight; bend the longer overlapping connections.
        ordered = sorted(edges, key=lambda edge: (
            hypot(edge.vertex_a.x - edge.vertex_b.x, edge.vertex_a.y - edge.vertex_b.y), edge.id))
        previous = []
        for edge in ordered:
            a, b = to_screen(edge.vertex_a), to_screen(edge.vertex_b)
            collisions = 0
            for other in previous:
                if self.overlaps(a, b, to_screen(other.vertex_a), to_screen(other.vertex_b)):
                    collisions += 1
            if collisions:
                # The midpoint bows by this many screen pixels.
                offsets[edge] = min(68, 24 + 12 * collisions)
            previous.append(edge)
        return offsets

    @staticmethod
    def point(a, b, progress, offset=0):
        dx, dy = b[0] - a[0], b[1] - a[1]
        length = hypot(dx, dy)
        bend = 4 * progress * (1 - progress) * offset
        if length == 0:
            return a
        return (round(a[0] + dx * progress - dy / length * bend),
                round(a[1] + dy * progress + dx / length * bend))
