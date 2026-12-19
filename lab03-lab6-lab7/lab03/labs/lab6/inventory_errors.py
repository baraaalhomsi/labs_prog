"""Domain error type reserved for inventory-related validation.

The current safe API subset deliberately does not expose purchase, sale,
loadout, or item-use operations.
"""


class InventoryError(ValueError):
    """Raised when an inventory operation is invalid in the domain layer."""
