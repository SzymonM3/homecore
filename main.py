import httpx
from fastapi import FastAPI, HTTPException, Response
from fastapi.responses import StreamingResponse
from starlette.background import BackgroundTask

from v380_client import get_status, get_snapshot, send_command
from camera_stream import generate_camera_frames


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


@app.post("/api/camera/command/{command:path}")
async def camera_command(command: str):
    try:
        await send_command(f"/api/{command}")
        return {"status": "ok", "command": command}
    except ValueError:
        raise HTTPException(
            status_code=400,
            detail="Unsupported camera command",
        )
    except httpx.HTTPError:
        raise HTTPException(
            status_code=503,
            detail="Camera decoder is unavailable",
        )


@app.get("/api/camera/stream")
def get_camera_stream():
    frames = generate_camera_frames()

    async def close_stream():
        await frames.aclose()

    return StreamingResponse(
        frames,
        media_type="multipart/x-mixed-replace; boundary=frame",
        background=BackgroundTask(close_stream),
    )
