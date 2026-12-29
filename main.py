
import httpx
from pathlib import Path

from fastapi import FastAPI, HTTPException, Response
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from starlette.background import BackgroundTask

from camera_stream import generate_camera_frames
from camera_state import get_camera_settings, save_camera_setting
from v380_client import get_status, get_snapshot, send_command


app = FastAPI(
    title="HomeCore",
    description="Local smart home management system",
    version="0.1.0",
)


BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"


app.mount(
    "/static",
    StaticFiles(directory=STATIC_DIR),
    name="static",
)


@app.get("/", include_in_schema=False)
async def get_home():
    return FileResponse(STATIC_DIR / "index.html")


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


@app.get("/api/camera/settings")
async def get_saved_camera_settings():
    return get_camera_settings()


@app.get("/api/camera/snapshot")
async def get_camera_snapshot():
    try:
        image = await get_snapshot()
        return Response(
            content=image,
            media_type="image/jpeg",
        )
    except httpx.HTTPError:
        raise HTTPException(
            status_code=503,
            detail="Camera decoder is unavailable",
        )


@app.post("/api/camera/command/{command:path}")
async def camera_command(command: str):
    try:
        await send_command(f"/api/{command}")

        if command.startswith("light/"):
            save_camera_setting(
                "light",
                command.removeprefix("light/"),
            )

        elif command in {
            "image/color",
            "image/bw",
            "image/auto",
        }:
            save_camera_setting(
                "image",
                command.removeprefix("image/"),
            )

        return {
            "status": "ok",
            "command": command,
        }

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
