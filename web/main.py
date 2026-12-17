"""ReachWise FastAPI application."""
import os
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from web.routes import router

load_dotenv()

app = FastAPI(title="ReachWise", version="1.0.0")

SECRET = os.getenv("REACHWISE_SECRET", "")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def auth_middleware(request: Request, call_next):
    if not SECRET:
        return await call_next(request)
    if request.url.path.startswith("/api"):
        auth = request.headers.get("Authorization", "")
        if auth == f"Bearer {SECRET}":
            return await call_next(request)
        if request.cookies.get("reachwise_token") == SECRET:
            return await call_next(request)
        return JSONResponse(status_code=401, content={"detail": "Unauthorized"})
    return await call_next(request)


app.include_router(router)

STATIC_DIR = Path(__file__).resolve().parent / "static"


@app.get("/api/health")
def health():
    return {"ok": True}


if STATIC_DIR.exists():
    app.mount("/assets", StaticFiles(directory=STATIC_DIR / "assets"), name="assets")

    @app.get("/{full_path:path}")
    async def spa_fallback(full_path: str):
        if full_path.startswith("api"):
            return JSONResponse(status_code=404, content={"detail": "Not found"})
        index = STATIC_DIR / "index.html"
        if index.exists():
            return FileResponse(index)
        return JSONResponse(status_code=404, content={"detail": "Frontend not built"})


def main():
    import uvicorn

    uvicorn.run(
        "web.main:app",
        host=os.getenv("REACHWISE_HOST", "127.0.0.1"),
        port=int(os.getenv("REACHWISE_PORT", "8000")),
        reload=os.getenv("REACHWISE_RELOAD", "true").lower() == "true",
    )


if __name__ == "__main__":
    main()
