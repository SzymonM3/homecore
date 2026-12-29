import asyncio
import anyio
import os


RTSP_URL = os.getenv(
    "V380_RTSP_URL",
    "rtsp://127.0.0.1:8554/live",
)


async def generate_camera_frames():
    process = await asyncio.create_subprocess_exec(
        "ffmpeg",
        "-hide_banner",
        "-loglevel", "error",
        "-rtsp_transport", "tcp",
        "-i", RTSP_URL,
        "-map", "0:v:0",
        "-vf", "fps=10,setpts=N/(10*TB)",
        "-c:v", "mjpeg",
        "-q:v", "5",
        "-f", "image2pipe",
        "pipe:1",
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.DEVNULL,
    )

    buffer = bytearray()

    try:
        while True:
            chunk = await process.stdout.read(4096)

            if not chunk:
                break

            buffer.extend(chunk)

            while True:
                start = buffer.find(b"\xff\xd8")

                if start == -1:
                    if buffer[-1:] == b"\xff":
                        buffer[:] = b"\xff"
                    else:
                        buffer.clear()
                    break

                if start > 0:
                    del buffer[:start]

                end = buffer.find(b"\xff\xd9", 2)

                if end == -1:
                    break

                frame = bytes(buffer[:end + 2])
                del buffer[:end + 2]

                yield (
                    b"--frame\r\n"
                    b"Content-Type: image/jpeg\r\n"
                    b"Content-Length: "
                    + str(len(frame)).encode()
                    + b"\r\n\r\n"
                    + frame
                    + b"\r\n"
                )

    finally:
        with anyio.CancelScope(shield=True):
            if process.returncode is None:
                process.terminate()

                try:
                    await asyncio.wait_for(process.wait(), timeout=3)
                except asyncio.TimeoutError:
                    process.kill()
                    await process.wait()
