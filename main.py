import httpx
from fastapi import FastAPI, HTTPException, Response

from v380_client import get_status, get_snapshot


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


@app.get("/api/camera/snapshot")
async def get_camera_snapshot():
    try:
        image = await get_snapshot()
        return Response(content=image, media_type="image/jpeg")
    except httpx.HTTPError:
        raise HTTPException(
            status_code=503,
            detail="Camera decoder is unavailable",
        )
