class ValidationError(Exception):
    def __init__(self, fields):
        super().__init__("Revisa los datos enviados.")
        self.fields = fields


class CustomerNotFoundError(Exception):
    pass
