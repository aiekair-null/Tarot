# Veyra VR Stage & Updated Sprites

Drop the contents of this archive directly into your `Tarot-main/` folder.
None of your existing Python scripts (`tarot.py`, `veyra_art.py`, `video.py`, `hq.py`) are overwritten.

## Included Files
- `assets/veyra/`: Transparent RGBA 800px pixel-art sprites (`neutral.png`, `present.png`, `point.png`, `chest.png`, `wink.png`, `thoughtful.png`, plus keyed `expressions_sheet.png`).
- `assets/environments/`: 5 panoramic 21:9 pixel-art VR backdrops (`reading_room.jpg`, `cemetery.jpg`, `forest_clearing.jpg`, `stone_cavern.jpg`, `gothic_ruins.jpg`).
- `vr/index.html`: Standalone WebXR 2.5D curved sprite stage + mood-reactive particles + live SSE listener.
- `vr/vr_bridge.py`: Zero-dependency HTTP + SSE server (run from `Tarot-main/`).
- `vr/vr_hook.py`: Fail-safe `vr_emit(pose=..., env=..., mood=...)` helper for `tarot.py`.

## Quick Start
```bash
cd Tarot-main
python3 vr/vr_bridge.py
```
Open `http://<YOUR_LOCAL_IP>:8080/vr/` in Meta Quest Browser (or `adb reverse tcp:8080 tcp:8080` and open `http://localhost:8080/vr/` for full WebXR VR mode).
