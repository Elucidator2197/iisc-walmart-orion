"""Orion Early Warning - predict device incidents from SNOW history + Orion telemetry.

Layers (docs/ARCHITECTURE.md): common, data, labels, features, models, selection, evaluation, explain, ticketside,
serving, monitoring. Research code that is not part of the product lives in research/ at the project root.
"""

from . import _legacy

_legacy.install()
