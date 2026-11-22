from fastapi import FastAPI

app = FastAPI(
    title="HomeCore",
    description="Local smart home management system",
    version="0.1.0",
)


@app.get("/api/status")
async def get_status():
    return {
        "system": "HomeCore",
        "status": "online",
        "version": "0.1.0",
    }
