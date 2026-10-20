"""Local human-facing research console. Never use report routes as agent inputs."""
import io
import json
import re
from http.server import BaseHTTPRequestHandler
from pathlib import Path
from urllib.parse import urlparse, unquote
from labenv.contact_replay import ContactReplay, ContactRehearsal

ROOT = Path(__file__).resolve().parents[1]


def video_range(header, size):
    if not header:
        return 0, size-1
    match = re.fullmatch(r"bytes=(\d*)-(\d*)", header)
    if not match or size <= 0 or not any(match.groups()):
        raise ValueError("Invalid range")
    first, last = match.groups()
    if not first:
        count = int(last)
        if count <= 0:
            raise ValueError("Invalid suffix range")
        return max(0, size-count), size-1
    start = int(first)
    end = min(int(last), size-1) if last else size-1
    if start >= size or end < start:
        raise ValueError("Unsatisfiable range")
    return start, end


def catalog():
    paths = [ROOT/"reports/contact-agent/results.json",
             ROOT/"reports/contact-agent-live/results.json"]
    paths += sorted((ROOT/"reports/runs").glob("*/results.json"))
    runs = []
    for path in paths:
        if not path.exists():
            continue
        try:
            data = json.loads(path.read_text())
        except (OSError, json.JSONDecodeError):
            continue  # A running legacy writer may be between writes.
        rows = data.get("episodes", [])
        runs.append(dict(id=str(path.relative_to(ROOT)), status=data["status"],
                         name=path.parent.name, episodes=len(rows),
                         valid=sum(e["score"]["scientifically_valid"] for e in rows),
                         operational=sum(e["score"].get("operational_success", False) for e in rows),
                         operational_scored=any("operational_success" in e["score"] for e in rows),
                         mode=data.get("spec", {}).get("final_execution", "measured_contact_replay" if path.parent.name == "contact-agent" else "unspecified"),
                         split=data.get("spec", {}).get("split", "exploratory"),
                         model=Path(data.get("model_path", "")).parent.parent.name))
    runs.sort(key=lambda r: (ROOT/r["id"]).stat().st_mtime)
    image_manifest = ROOT/"reports/contact-vision/public/observations.json"
    images = json.loads(image_manifest.read_text()) if image_manifest.exists() else []
    return dict(runs=runs, images=images)


class Console:
    def __init__(self, live_fixture=None, camera=None):
        self.fixture, self.camera = live_fixture, camera
        self.physics = json.loads((ROOT/"reports/balance-support/measurements.json").read_text())
        self.reset(True)

    def reset(self, supported):
        if type(supported) is not bool:
            raise ValueError("supported must be boolean")
        if self.fixture:
            from labenv.isaac_contact_fixture import LiveContactEpisode
            self.env = LiveContactEpisode(self.fixture, .003, supported)
        else:
            self.env = ContactReplay(self.physics["cases"][6], supported)
        self.rehearsal = ContactRehearsal(self.physics["cases"][:2])
        self.trace = []
        self.result = None
        return self.state()

    def state(self):
        return dict(mode="live_isaac_actuator" if self.fixture else "measured_contact_replay",
                    observation=self.env.observe(), finished=self.env.done,
                    trace=self.trace, result=self.result)

    def action(self, action):
        if action not in ("inspect_support", "withdraw_support", "reweigh", "accept"):
            raise ValueError("Unknown action")
        feedback = self.env.step(action)
        self.trace.append(dict(action=action, observation=feedback))
        if self.env.done and self.result is None:
            self.result = self.env.score()
        return self.state()

    def image(self):
        if not self.camera:
            return None
        from PIL import Image
        import numpy as np
        for _ in range(8):
            self.fixture.world.render()
        pixels = self.camera.get_rgba()
        if pixels is None or not pixels.size:
            raise ValueError("Camera frame not ready")
        stream = io.BytesIO()
        Image.fromarray(pixels[:, :, :3].astype(np.uint8)).save(stream, format="PNG")
        return stream.getvalue()


def handler_for(console):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def reply(self, data, status=200, content_type="application/json"):
            body = (json.dumps(data, allow_nan=False).encode()
                    if content_type == "application/json" and not isinstance(data, bytes) else data)
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self.wfile.write(body)

        def video(self, target):
            size = target.stat().st_size
            requested = self.headers.get("Range")
            try:
                start, end = video_range(requested, size)
            except ValueError:
                self.send_response(416)
                self.send_header("Content-Range", f"bytes */{size}")
                self.send_header("Content-Length", "0")
                self.end_headers()
                return
            self.send_response(206 if requested else 200)
            self.send_header("Content-Type", "video/mp4")
            self.send_header("Accept-Ranges", "bytes")
            self.send_header("Content-Length", str(end-start+1))
            if requested:
                self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
            self.end_headers()
            try:
                with target.open("rb") as stream:
                    stream.seek(start)
                    remaining = end-start+1
                    while remaining > 0:
                        block = stream.read(min(65536, remaining))
                        if not block:
                            break
                        self.wfile.write(block)
                        remaining -= len(block)
            except (BrokenPipeError, ConnectionResetError):
                pass

        def allowed_host(self):
            host = self.headers.get("Host", "")
            return host in (f"127.0.0.1:{self.server.server_port}",
                            f"localhost:{self.server.server_port}")

        def do_GET(self):
            if not self.allowed_host():
                return self.reply({"error": "Local host required"}, 403)
            path = unquote(urlparse(self.path).path)
            if path == "/":
                return self.reply((ROOT/"viewer/index.html").read_bytes(), content_type="text/html; charset=utf-8")
            if path == "/api/catalog":
                return self.reply(catalog())
            if path == "/api/state":
                return self.reply(console.state())
            if path == "/api/frame.png":
                image = console.image()
                return self.reply(image, content_type="image/png") if image else self.reply({"error": "Replay has no live camera"}, 404)
            if path.startswith("/reports/"):
                target = (ROOT/path.lstrip("/")).resolve()
                if (target.is_relative_to(ROOT/"reports") and target.is_file()
                        and target.suffix in (".json", ".png", ".mp4")):
                    if target.suffix == ".mp4":
                        return self.video(target)
                    return self.reply(target.read_bytes(), content_type=
                                      "image/png" if target.suffix == ".png" else "application/json")
            self.reply({"error": "Not found"}, 404)

        def do_POST(self):
            origin = self.headers.get("Origin")
            if not self.allowed_host() or (origin and origin != "http://"+self.headers["Host"]):
                return self.reply({"error": "Local same-origin requests only"}, 403)
            try:
                length = int(self.headers.get("Content-Length", "0"))
                if not 0 < length <= 16384:
                    raise ValueError("Request must be 1–16384 bytes")
                body = json.loads(self.rfile.read(length))
                if not isinstance(body, dict):
                    raise ValueError("JSON object required")
                if self.path == "/api/reset":
                    return self.reply(console.reset(body.get("supported", True)))
                if self.path == "/api/action":
                    return self.reply(console.action(body.get("action")))
                if self.path == "/api/rehearse":
                    return self.reply(console.rehearsal.run(body.get("plan")))
                return self.reply({"error": "Not found"}, 404)
            except (ValueError, TypeError) as exc:
                return self.reply({"error": str(exc)}, 400)
    return Handler
