"""Entry point developers use to start the Harambee backend."""
import os
from pathlib import Path

BASE = Path(__file__).resolve().parent
os.chdir(BASE)

if __name__ == "__main__":
    import uvicorn

    from config import settings

    uvicorn.run(
        "main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG,  # auto-restart on code changes when DEBUG=True
    )
