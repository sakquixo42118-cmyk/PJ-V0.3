"""Explicit error vocabulary for application and adapter boundaries."""


class PureJadeError(Exception):
    """Base class for expected PURE-JADE failures."""


class ContractViolation(PureJadeError):
    """A domain schema or cross-stage invariant failed."""


class ProviderFailure(PureJadeError):
    """An LLM provider request or response failed."""


class ParseFailure(ProviderFailure):
    """A provider response could not be parsed into the requested contract."""


class SafetyViolation(ContractViolation):
    """A safety route or safety response violated a hard policy."""


class PersistenceFailure(PureJadeError):
    """Conversation or artifact persistence failed."""


class PersistenceConflict(PersistenceFailure):
    """The persisted revision no longer matches the caller's expectation."""


class ProfileNotFound(PureJadeError):
    """The requested experiment profile does not exist."""


class PromptRenderFailure(PureJadeError):
    """A versioned prompt could not be rendered safely."""
