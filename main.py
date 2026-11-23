import httpx
from fastapi import FastAPI, HTTPException

from v380_client import get_status


app = FastAPI(
    title="HomeCore",
    description="Local smart home management system",
    version="0.1.0",
)


@app.get("/api/status")
async def get_system_status():
    return {
        "system": "HomeCore",
        "status": "online",
        "version": "0.1.0",
    }


@app.get("/api/camera/status")
async def get_camera_status():
    try:
        return await get_status()
    except httpx.HTTPError:
        raise HTTPException(
            status_code=503,
            detail="Camera decoder is unavailable",
        )
