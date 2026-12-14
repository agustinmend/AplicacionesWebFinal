class BusinessRuleError(Exception):
    def __init__(self, message, fields=None):
        super().__init__(message)
        self.fields = fields or {}


class ValidationError(BusinessRuleError):
    pass


class NotFoundError(BusinessRuleError):
    def __init__(self, message, code="NOT_FOUND"):
        super().__init__(message)
        self.code = code


class PermissionDeniedError(BusinessRuleError):
    pass
