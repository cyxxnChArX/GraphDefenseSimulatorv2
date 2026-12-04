from typing import Protocol

from Modelos.scenario.scenario import Scenario


class ScenarioRepository(Protocol):
    """Load a scenario without exposing its storage format to application services."""

    def load(self, source: str) -> Scenario:
        """Return a structurally valid scenario or raise an appropriate error."""
        ...
