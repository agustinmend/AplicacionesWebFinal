class BusinessRuleError(Exception):
    pass


class ValidationError(BusinessRuleError):
    def __init__(self, message, fields=None):
        super().__init__(message)
        self.fields = fields or {}


class NotFoundError(BusinessRuleError):
    pass
