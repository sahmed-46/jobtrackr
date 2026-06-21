import os
import uvicorn

if __name__ == "__main__":
    port = int(os.getenv("PORT", 8000))
    # reload=True is useful locally but wastes resources (and breaks thread pools) in Docker
    reload = os.getenv("RELOAD", "false").lower() == "true"
    uvicorn.run("app.main:app", host="0.0.0.0", port=port, reload=reload)
