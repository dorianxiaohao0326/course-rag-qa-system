class Problem(Exception):
    def __init__(self, status, code, message, field=None):
        self.status = status
        self.error = dict(code=code, message=message, field=field)
        super().__init__(message)


def invalid(message="请检查请求字段", field=None, code="INVALID_REQUEST"):
    raise Problem(400, code, message, field)
