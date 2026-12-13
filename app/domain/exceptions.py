class DispatchError(Exception):
    """Base exception for expected application failures."""


class DomainValidationError(DispatchError):
    pass


class ResourceNotFoundError(DispatchError):
    pass


class PermissionDeniedError(DispatchError):
    pass


class ProviderError(DispatchError):
    pass


class ProviderTimeoutError(ProviderError):
    pass


class ProviderRateLimitError(ProviderError):
    pass


class DocumentParsingError(DispatchError):
    pass
