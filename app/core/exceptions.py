"""Application-specific exceptions.

Every exception here is meant to be caught at the route layer and turned
into a friendly, user-facing error message (never a stack trace).
"""


class TabulaFlowError(Exception):
    """Base class for all expected, user-facing errors."""


class ValidationError(TabulaFlowError):
    """Raised when user input (a file or a form field) fails validation."""


class ToolProcessingError(TabulaFlowError):
    """Raised by a tool when it cannot complete its transformation."""


class DatasetNotFoundError(TabulaFlowError):
    """Raised when a dataset token is missing, expired, or invalid."""


class RateLimitExceededError(TabulaFlowError):
    """Raised when a client exceeds an action's rate limit."""
