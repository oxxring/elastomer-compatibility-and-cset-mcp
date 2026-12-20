"""OXXRING Elastomer Chemical Compatibility, Compression-Set & MCP Server."""
__version__ = "1.1.2"
from .seal_screen import (
    check_thermal_groove_lock,
    get_compression_set_benchmark,
    list_polarity_inversions,
    screen_elastomer_fluid,
)
__all__ = ["__version__", "screen_elastomer_fluid", "get_compression_set_benchmark", "check_thermal_groove_lock", "list_polarity_inversions"]
