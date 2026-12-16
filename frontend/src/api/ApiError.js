export class ApiError extends Error {
  constructor(message, status = 0, code = 'HTTP_ERROR', fields = {}) {
    super(message)
    this.name = 'ApiError'
    this.status = status
    this.code = code
    this.fields = fields
  }
}
