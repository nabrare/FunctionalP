"""Lab 4: represent missing values and validation errors explicitly."""

from dataclasses import dataclass
from typing import Generic, TypeVar

from .domain import freeze_payload

T = TypeVar("T")
E = TypeVar("E")


@dataclass(frozen=True)
class Maybe(Generic[T]):
    value: T | None = None

    def map(self, function):
        """Transform a present value; leave an absent value absent."""
        if self.value is None:
            return self
        return Maybe(function(self.value))

    def bind(self, function):
        """The next function already returns a Maybe."""
        if self.value is None:
            return self
        return function(self.value)

    def get_or_else(self, default):
        return default if self.value is None else self.value


@dataclass(frozen=True)
class Either(Generic[E, T]):
    value: T | None = None
    error: E | None = None

    @staticmethod
    def right(value):
        return Either(value=value)

    @staticmethod
    def left(error):
        return Either(error=freeze_payload(error))

    @property
    def is_right(self):
        return self.error is None

    def map(self, function):
        if not self.is_right:
            return self
        return Either.right(function(self.value))

    def bind(self, function):
        """Continue a successful computation with another Either."""
        if not self.is_right:
            return self
        return function(self.value)

    def get_or_else(self, default):
        return self.value if self.is_right else default
