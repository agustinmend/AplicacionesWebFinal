class AuthError(Exception):
    """Error de autenticación/autorización con descripción y estado HTTP."""

    def __init__(self, error, status_code):
        super().__init__(error.get("description"))
        self.error = error
        self.status_code = status_code
