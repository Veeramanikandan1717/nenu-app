"""FastAPI app: API routes, file load at startup, and (in Docker) the built frontend."""

import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse

from . import db
from .api import dashboard, imports, meta, summary, transactions
from .config import settings
from .importers.pipeline import run_import

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
log = logging.getLogger("money")


@asynccontextmanager
async def lifespan(app: FastAPI):
    with db.connection() as conn:
        db.init_db(conn)
        try:
            run = run_import(conn)
            log.info("Loaded files: %s", run["stats"])
        except Exception:
            # Keep serving: the failed run is recorded and visible in /api/meta.
            log.exception("Loading the data files failed at startup")
    yield


app = FastAPI(title="Money Dashboard API", version="0.1.0", lifespan=lifespan)
app.include_router(meta.router)
app.include_router(imports.router)
app.include_router(summary.router)
app.include_router(dashboard.router)
app.include_router(transactions.router)


# Serve the built frontend when it exists (Docker). With `npm start`, Vite serves it instead.
STATIC_DIR: Path = settings.static_dir.resolve()
if (STATIC_DIR / "index.html").is_file():

    @app.get("/{path:path}", include_in_schema=False)
    def frontend(path: str):
        if path.startswith("api/"):
            raise HTTPException(status_code=404, detail="Not found")
        file = (STATIC_DIR / path).resolve()
        if path and file.is_file() and STATIC_DIR in file.parents:
            return FileResponse(file)
        return FileResponse(STATIC_DIR / "index.html")  # client-side routes
