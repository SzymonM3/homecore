import os

import httpx


V380_API_URL = os.getenv("V380_API_URL", "http://127.0.0.1:8080")


async def get_status():
    async with httpx.AsyncClient(timeout=5.0) as client:
        response = await client.get(f"{V380_API_URL}/api/status")
        response.raise_for_status()
        return response.json()


async def get_snapshot():
    async with httpx.AsyncClient(timeout=10.0) as client:
        response = await client.get(f"{V380_API_URL}/snapshot")
        response.raise_for_status()
        return response.content


V380_COMMANDS = {
    "/api/ptz/up",
    "/api/ptz/down",
    "/api/ptz/left",
    "/api/ptz/right",
    "/api/ptz/stop",
    "/api/light/on",
    "/api/light/off",
    "/api/light/auto",
    "/api/image/color",
    "/api/image/bw",
    "/api/image/auto",
    "/api/image/flip",
}


async def send_command(command: str):
    if command not in V380_COMMANDS:
        raise ValueError("Unsupported camera command")

    async with httpx.AsyncClient(timeout=5.0) as client:
        response = await client.post(f"{V380_API_URL}{command}")
        response.raise_for_status()
