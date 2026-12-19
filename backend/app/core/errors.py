from fastapi import Request
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException


ERROR_STATUS = {
    "unauthorized": 401,
    "forbidden": 403,
    "not_found": 404,
    "conflict": 409,
    "rate_limited": 429,
    "validation": 422,
    "internal": 500,
}


def error_body(code: str, message: str, details=None) -> dict:
    return {"error": {"code": code, "message": message, "details": details}}


async def http_exception_handler(_: Request, exc: StarletteHTTPException):
    code = {401: "unauthorized", 403: "forbidden", 404: "not_found",
            409: "conflict", 422: "validation", 429: "rate_limited"}.get(
        exc.status_code, "internal")
    return JSONResponse(status_code=exc.status_code,
                        content=error_body(code, str(exc.detail)))


async def validation_exception_handler(_: Request, exc: RequestValidationError):
    return JSONResponse(status_code=422, content=error_body(
        "validation", "Request validation failed",
        exc.errors()))


async def unhandled_exception_handler(request: Request, exc: Exception):
    import logging
    logging.getLogger("app").exception("unhandled error", extra={"route": request.url.path})
    return JSONResponse(status_code=500, content=error_body(
        "internal", "Internal server error"))
