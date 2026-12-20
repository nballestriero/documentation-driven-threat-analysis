"""Common graphical rule errors, independent of RDF acquisition."""


class RuleError(ValueError):
    """Invalid or ambiguous graphical declaration."""


class UnsupportedShapeError(RuleError):
    """The model declares a shape outside its supported primitive vocabulary."""

    def __init__(self, shape: object) -> None:
        """Retain the rejected primitive for a backend-specific diagnostic."""
        self.shape = shape
        super().__init__(f"Unsupported graphical shape: {shape}")
