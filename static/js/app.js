const views = document.querySelectorAll(".view");
const cameraStream = document.getElementById("camera-stream");
const cameraPlaceholder = document.getElementById("camera-placeholder");
const cameraStatus = document.getElementById("camera-status");

let statusInterval = null;

// Ostatnie ustawienia potwierdzone i zapisane przez HomeCore.
const cameraState = {
    light: null,
    image: null,
    flip: false
};

function showView(viewId) {
    views.forEach(view => {
        view.classList.toggle("active", view.id === viewId);
    });

    if (viewId === "monitoring-view") {
        startCamera();
        loadCameraSettings();
        updateCameraStatus();

        if (!statusInterval) {
            statusInterval = setInterval(updateCameraStatus, 10000);
        }
    } else {
        stopCamera();
    }
}

document.querySelectorAll("[data-view]").forEach(button => {
    button.addEventListener("click", () => {
        showView(button.dataset.view);
    });
});

function startCamera() {
    cameraPlaceholder.textContent = "Łączenie ze strumieniem kamery...";
    cameraPlaceholder.style.display = "block";

    cameraStream.style.display = "block";
    cameraStream.src = `/api/camera/stream?t=${Date.now()}`;
}

function stopCamera() {
    cameraStream.removeAttribute("src");
    cameraStream.style.display = "none";

    cameraPlaceholder.style.display = "block";
    cameraPlaceholder.textContent = "Podgląd zatrzymany";

    if (statusInterval) {
        clearInterval(statusInterval);
        statusInterval = null;
    }
}

cameraStream.addEventListener("load", () => {
    cameraPlaceholder.style.display = "none";
});

cameraStream.addEventListener("error", () => {
    cameraPlaceholder.style.display = "block";
    cameraPlaceholder.textContent = "Nie można odebrać strumienia kamery";
});

async function updateCameraStatus() {
    try {
        const response = await fetch("/api/camera/status");

        if (!response.ok) {
            throw new Error("Camera unavailable");
        }

        await response.json();

        cameraStatus.textContent = "Połączono";
        cameraStatus.style.color = "#22c55e";
    } catch (error) {
        cameraStatus.textContent = "Brak połączenia";
        cameraStatus.style.color = "#ef4444";
    }
}

async function loadCameraSettings() {
    try {
        const response = await fetch("/api/camera/settings");

        if (!response.ok) {
            throw new Error(`HTTP ${response.status}`);
        }

        const settings = await response.json();

        cameraState.light = settings.light;
        cameraState.image = settings.image;

        updateActiveButtons();
    } catch (error) {
        console.error("Could not load saved camera settings:", error);
    }
}

function updateActiveButtons() {
    document.querySelectorAll(".button-group [data-command]").forEach(button => {
        const command = button.dataset.command;

        const isActive =
            (command === `light/${cameraState.light}` && cameraState.light !== null) ||
            (command === `image/${cameraState.image}` && cameraState.image !== null) ||
            (command === "image/flip" && cameraState.flip);

        button.classList.toggle("active", isActive);
        button.setAttribute("aria-pressed", String(isActive));
    });
}

async function sendCameraCommand(command) {
    try {
        const response = await fetch(
            `/api/camera/command/${command}`,
            { method: "POST" }
        );

        if (!response.ok) {
            throw new Error(`HTTP ${response.status}`);
        }

        if (command.startsWith("light/")) {
            cameraState.light = command.substring("light/".length);
        }

        if (["image/color", "image/bw", "image/auto"].includes(command)) {
            cameraState.image = command.substring("image/".length);
        }

        if (command === "image/flip") {
            cameraState.flip = !cameraState.flip;
        }

        updateActiveButtons();

        return true;
    } catch (error) {
        console.error("Camera command failed:", error);
        cameraStatus.textContent = "Błąd sterowania";
        cameraStatus.style.color = "#ef4444";

        return false;
    }
}

// Sterowanie PTZ: ruch trwa podczas przytrzymywania przycisku.

document.querySelectorAll(".ptz-controls [data-command]").forEach(button => {
    const command = button.dataset.command;

    if (command === "ptz/stop") {
        button.addEventListener("click", () => {
            sendCameraCommand(command);
        });

        return;
    }

    let active = false;

    async function startMovement(event) {
        if (active) return;

        active = true;
        button.setPointerCapture(event.pointerId);

        await sendCameraCommand(command);
    }

    function stopMovement() {
        if (!active) return;

        active = false;
        sendCameraCommand("ptz/stop");
    }

    button.addEventListener("pointerdown", startMovement);
    button.addEventListener("pointerup", stopMovement);
    button.addEventListener("pointercancel", stopMovement);
    button.addEventListener("lostpointercapture", stopMovement);
});

// Oświetlenie i ustawienia obrazu.

document.querySelectorAll(".button-group [data-command]").forEach(button => {
    button.addEventListener("click", () => {
        sendCameraCommand(button.dataset.command);
    });
});

// Pobieranie zrzutu ekranu z kamery.

const snapshotButton = document.getElementById("camera-snapshot-button");

snapshotButton.addEventListener("click", async () => {
    const originalText = snapshotButton.textContent;

    snapshotButton.disabled = true;
    snapshotButton.textContent = "Pobieranie...";

    try {
        const response = await fetch("/api/camera/snapshot");

        if (!response.ok) {
            throw new Error(`HTTP ${response.status}`);
        }

        const blob = await response.blob();

        if (blob.size === 0) {
            throw new Error("Empty snapshot");
        }

        const url = URL.createObjectURL(blob);
        const link = document.createElement("a");

        const timestamp = new Date()
            .toISOString()
            .replace(/[:.]/g, "-");

        link.href = url;
        link.download = `homecore-snapshot-${timestamp}.jpg`;

        document.body.appendChild(link);
        link.click();
        link.remove();

        // Zwolnienie zasobu po rozpoczęciu pobierania.
        setTimeout(() => {
            URL.revokeObjectURL(url);
        }, 1000);

    } catch (error) {
        console.error("Snapshot download failed:", error);
        alert("Nie udało się pobrać zrzutu ekranu z kamery.");
    } finally {
        snapshotButton.disabled = false;
        snapshotButton.textContent = originalText;
    }
});


// Zoom cyfrowy obrazu kamery.

const zoomInButton = document.getElementById("camera-zoom-in");
const zoomOutButton = document.getElementById("camera-zoom-out");
const zoomResetButton = document.getElementById("camera-zoom-reset");
const zoomLevel = document.getElementById("camera-zoom-level");
const cameraScreen = document.querySelector(".camera-screen");

let cameraZoom = 1;
let cameraPanX = 0;
let cameraPanY = 0;

const ZOOM_MIN = 1;
const ZOOM_MAX = 4;
const ZOOM_STEP = 0.25;

function updateCameraZoom() {
    cameraStream.style.transformOrigin = "center center";
    cameraStream.style.transform =
        `translate(${cameraPanX}px, ${cameraPanY}px) scale(${cameraZoom})`;

    zoomLevel.textContent =
        `${cameraZoom.toFixed(2).replace(/0+$/, "").replace(/\.$/, "")}×`;

    zoomOutButton.disabled = cameraZoom <= ZOOM_MIN;
    zoomInButton.disabled = cameraZoom >= ZOOM_MAX;

    cameraStream.style.cursor = cameraZoom > 1 ? "grab" : "default";
}

function setCameraZoom(value) {
    cameraZoom = Math.min(ZOOM_MAX, Math.max(ZOOM_MIN, value));

    if (cameraZoom === ZOOM_MIN) {
        cameraPanX = 0;
        cameraPanY = 0;
    }

    updateCameraZoom();
}

zoomInButton.addEventListener("click", () => {
    setCameraZoom(cameraZoom + ZOOM_STEP);
});

zoomOutButton.addEventListener("click", () => {
    setCameraZoom(cameraZoom - ZOOM_STEP);
});

zoomResetButton.addEventListener("click", () => {
    setCameraZoom(1);
});


let cameraDragging = false;
let dragStartX = 0;
let dragStartY = 0;
let dragInitialPanX = 0;
let dragInitialPanY = 0;

function clampCameraPan() {
    const imageWidth = cameraStream.naturalWidth;
    const imageHeight = cameraStream.naturalHeight;

    if (!imageWidth || !imageHeight) {
        cameraPanX = 0;
        cameraPanY = 0;
        return;
    }

    const containerWidth = cameraScreen.clientWidth;
    const containerHeight = cameraScreen.clientHeight;

    const fitScale = Math.min(
        containerWidth / imageWidth,
        containerHeight / imageHeight
    );

    const displayedWidth = imageWidth * fitScale * cameraZoom;
    const displayedHeight = imageHeight * fitScale * cameraZoom;

    const maxPanX = Math.max(0, (displayedWidth - containerWidth) / 2);
    const maxPanY = Math.max(0, (displayedHeight - containerHeight) / 2);

    cameraPanX = Math.max(-maxPanX, Math.min(maxPanX, cameraPanX));
    cameraPanY = Math.max(-maxPanY, Math.min(maxPanY, cameraPanY));
}

cameraScreen.addEventListener("pointerdown", event => {
    if (cameraZoom <= 1 || !cameraStream.naturalWidth) {
        return;
    }

    cameraDragging = true;
    dragStartX = event.clientX;
    dragStartY = event.clientY;
    dragInitialPanX = cameraPanX;
    dragInitialPanY = cameraPanY;

    cameraScreen.setPointerCapture(event.pointerId);
    cameraScreen.style.cursor = "grabbing";
    event.preventDefault();
});

cameraScreen.addEventListener("pointermove", event => {
    if (!cameraDragging) {
        return;
    }

    cameraPanX = dragInitialPanX + event.clientX - dragStartX;
    cameraPanY = dragInitialPanY + event.clientY - dragStartY;

    clampCameraPan();
    updateCameraZoom();
});

function stopCameraDragging(event) {
    if (!cameraDragging) {
        return;
    }

    cameraDragging = false;
    cameraScreen.style.cursor = cameraZoom > 1 ? "grab" : "default";

    if (cameraScreen.hasPointerCapture(event.pointerId)) {
        cameraScreen.releasePointerCapture(event.pointerId);
    }
}

cameraScreen.addEventListener("pointerup", stopCameraDragging);
cameraScreen.addEventListener("pointercancel", stopCameraDragging);
cameraScreen.addEventListener("lostpointercapture", () => {
    cameraDragging = false;
    cameraScreen.style.cursor = cameraZoom > 1 ? "grab" : "default";
});
