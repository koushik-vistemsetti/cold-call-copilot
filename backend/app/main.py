from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api import analytics, auth, calls, health, playbooks, prospects
from app.core.config import settings
from app.core.errors import (http_exception_handler, unhandled_exception_handler,
                             validation_exception_handler)
from app.core.logging import configure_logging
from app.core.middleware import RequestContextMiddleware
from app.db.models import Base
from app.db.session import engine
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException

configure_logging()


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield


app = FastAPI(title="Cold Call Copilot API", version="1.0.0",
              lifespan=lifespan)

app.add_middleware(RequestContextMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.add_exception_handler(StarletteHTTPException, http_exception_handler)
app.add_exception_handler(RequestValidationError, validation_exception_handler)
app.add_exception_handler(Exception, unhandled_exception_handler)

prefix = settings.api_prefix
for r in (health.router, auth.router, prospects.router, playbooks.router,
          calls.router, analytics.router):
    app.include_router(r, prefix=prefix)


@app.get("/")
async def root():
    return {"name": "Cold Call Copilot API", "docs": "/docs"}
