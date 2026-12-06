"""Custom exceptions so every failure mode is explicit and can be handled cleanly."""


class TaskFlowError(Exception):
    """Base class for all application errors."""


class ValidationError(TaskFlowError, ValueError):
    """User input or a record failed validation."""


class TaskNotFoundError(TaskFlowError, KeyError):
    """No task exists with the requested id."""

    def __str__(self):
        return self.args[0] if self.args else "Task not found"


class StorageError(TaskFlowError):
    """The data file is missing columns, unreadable, corrupt or cannot be written."""
