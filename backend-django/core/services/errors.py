class BusinessRuleError(Exception):
    def __init__(self, message, fields=None):
        super().__init__(message)
        self.fields = fields or {}


class ValidationError(BusinessRuleError):
    pass


class NotFoundError(BusinessRuleError):
    pass


class ConflictError(BusinessRuleError):
    pass
