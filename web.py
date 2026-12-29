"""Runs a web engine's page in headless Chrome: python3 web.py three scenes/sponza.json results/raw/three [&option=value]"""
import http.server, os, pathlib, subprocess, sys, tempfile, threading
ROOT = pathlib.Path(__file__).resolve().parent
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"


class Failed(Exception):
    pass


def run(engine, scene, out, timeout=120, extra="", watch=None):
    """Returns the largest memory that watch saw, in MiB."""
    out = pathlib.Path(out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    done = threading.Event()
    errors, asked = [], set()

    class Handler(http.server.SimpleHTTPRequestHandler):
        def __init__(self, *args): super().__init__(*args, directory=str(ROOT))
        def log_message(self, *args): pass
        def do_GET(self):
            wanted = self.headers.get("Range", "")
            path = pathlib.Path(self.translate_path(self.path))
            if path.is_file(): asked.add(str(path.relative_to(ROOT)))
            if not wanted.startswith("bytes=") or not path.is_file(): return super().do_GET()
            # A scan is read in parts, which http.server does not do.
            first, last = wanted[6:].split("-")
            size = path.stat().st_size
            first, last = int(first), min(int(last or size - 1), size - 1)
            with open(path, "rb") as file: file.seek(first); body = file.read(last - first + 1)
            self.send_response(206)
            self.send_header("Content-Range", f"bytes {first}-{last}/{size}"); self.send_header("Content-Length", str(len(body)))
            self.end_headers(); self.wfile.write(body)
        def do_POST(self):
            name = os.path.basename(self.path)
            body = self.rfile.read(int(self.headers["Content-Length"] or 0))
            self.send_response(204); self.end_headers()
            if name == "error": errors.append(body.decode()); done.set()
            elif name == "done": done.set()
            else: (out / name).write_bytes(body)

    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as profile:
        # --enable-webgpu-developer-features: GPU timestamps to the nanosecond, not rounded to 0.1 ms.
        chrome = subprocess.Popen([CHROME, f"--user-data-dir={profile}", "--headless=new", "--no-first-run", "--no-default-browser-check",
                                   "--enable-webgpu-developer-features", "--disable-background-timer-throttling", "--window-size=1920,1200",
                                   f"http://127.0.0.1:{server.server_address[1]}/programs/{engine}/index.html?scene={scene}{extra}"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        memory = watch(chrome.pid) if watch else None
        finished = done.wait(timeout)
        peak = memory.stop() if memory else None
        chrome.terminate(); chrome.wait()
    server.shutdown()
    (out / "files.txt").write_text("\n".join(sorted(asked)) + "\n")
    if errors or not finished:
        raise Failed(errors[0] if errors else f"not done in {timeout} s")
    return peak


if __name__ == "__main__":
    run(*sys.argv[1:4], extra="".join(sys.argv[4:]))
