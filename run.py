"""Runs the benchmark: python3 run.py [--rounds 3] [--scenes sponza ...] [--engines rasm ...]

Every engine draws every scene it is made for, one at a time, and each round starts with another engine, so heat and
background work favour none of them. Results go to results/runs/<scene>/<engine>-<round>/, and report.py makes the tables.

wall    the time of the whole run over its frames, with no display to wait for and the GPU always busy: the number to compare
cpu     the CPU time of all threads (native engines) or of the page's own code (web engines) over the frames
memory  the largest footprint (as macOS counts it, GPU memory included) of the engine's processes while it draws
"""
import argparse, ctypes, json, os, pathlib, statistics, subprocess, sys, threading, time
import numpy
from PIL import Image, ImageFilter
import web
ROOT = pathlib.Path(__file__).resolve().parent
NATIVE = {
    "rasm": lambda s, o: ["build/rasm_bench", ROOT, s, o, "--no-timers"],
    "rasm-nolods": lambda s, o: ["build/rasm_bench", ROOT, s, o, "--no-timers", "--no-lods"],
    "rasm-density": lambda s, o: ["build/rasm_bench", ROOT, s, o, "--no-timers", "--density", "2"],
    "rasm-vulkan": lambda s, o: ["build/rasm_bench", ROOT, s, o, "--no-timers", "--vulkan"],
    "filament": lambda s, o: ["build/filament_bench", ROOT, s, o, "--anisotropy", "8"],
    "filament-vulkan": lambda s, o: ["build/filament_bench", ROOT, s, o, "--anisotropy", "8", "--vulkan"],
    "godot-vulkan": lambda s, o: ["engines/godot/Godot.app/Contents/MacOS/Godot", "--rendering-driver", "vulkan", "--disable-vsync", "--path", "programs/godot", "--", ROOT, s, o],
    "godot": lambda s, o: ["engines/godot/Godot.app/Contents/MacOS/Godot", "--disable-vsync", "--path", "programs/godot", "--", ROOT, s, o],
    "godot-nolods": lambda s, o: ["engines/godot/Godot.app/Contents/MacOS/Godot", "--disable-vsync", "--path", "programs/godot", "--", ROOT, s, o, "--no-lods"],
    # Its occlusion culling is worth its cost only where most of the scene is hidden: 5.3 to 4.3 ms there, and 0 to 50 % more in the others.
    "bevy": lambda s, o: ["programs/bevy/target/release/bevy_bench", ROOT, s, o] + ["--occlusion"] * (s.stem == "sponza64_inside"),
}
# On a Mac Vulkan is a layer on Metal. RASM needs KosmicKrisp, Godot brings MoltenVK, and Filament is much faster on MoltenVK.
DRIVERS = "/usr/local/share/vulkan/icd.d"
ENVIRONMENT = {"rasm-vulkan": {"VK_DRIVER_FILES": f"{DRIVERS}/libkosmickrisp_icd.json"},
               "filament-vulkan": {"VK_DRIVER_FILES": f"{DRIVERS}/MoltenVK_icd.json", "DYLD_LIBRARY_PATH": "/usr/local/lib"}}
WEB = ["three", "babylon", "potree", "rasm-web"]
MESHES = ["rasm", "filament", "godot", "bevy", "three", "babylon", "rasm-web"]
SIMPLIFIED = ["helmet", "sponza", "bistro", "sponza64_inside", "objects-1000", "objects-10000", "objects-100000", "characters-100", "characters-1000"]   # where RASM and Godot draw simpler meshes far away
SCENES = {name: MESHES for name in ["helmet", "sponza", "bistro", "sponza64_inside", "objects-1000", "objects-10000", "objects-100000",
                                    "lights-10", "lights-100", "lights-1000", "characters-100", "characters-1000"]} | {"autzen": ["rasm", "rasm-density", "potree", "rasm-web"]}
for scene in SIMPLIFIED:
    SCENES[scene] = SCENES[scene] + ["rasm-nolods", "godot-nolods"]
for scene in ("sponza", "bistro"):
    SCENES[scene] = SCENES[scene] + ["rasm-vulkan", "filament-vulkan", "godot-vulkan"]
ALIKE = 0.85  # a run whose pictures are less like RASM's drew something else, and is done again
DARKER = {("lights-1000", "filament")}  # it draws at most 256 of the lights, so its picture is known to differ
LIMIT = 240  # seconds: an engine that needs more for a scene has no number for it


class Usage(ctypes.Structure):  # rusage_info_v4 up to its peak footprint
    _fields_ = [("uuid", ctypes.c_uint8 * 16), ("values", ctypes.c_uint64 * 64)]


LIBPROC = ctypes.CDLL("/usr/lib/libproc.dylib")


def footprint(pid):
    usage = Usage()
    return usage.values[7] if LIBPROC.proc_pid_rusage(pid, 4, ctypes.byref(usage)) == 0 else 0  # ri_phys_footprint


class Memory(threading.Thread):
    """The largest sum of the footprints of a process and its children, looked at 4 times a second."""

    def __init__(self, pid):
        super().__init__(daemon=True)
        self.pid, self.peak, self.over = pid, 0, threading.Event()
        self.start()

    def run(self):
        while not self.over.wait(0.25):
            children = {}
            for line in subprocess.run(["ps", "-axo", "pid=,ppid="], capture_output=True, text=True).stdout.splitlines():
                pid, parent = map(int, line.split())
                children.setdefault(parent, []).append(pid)
            wanted, total = [self.pid], 0
            while wanted:
                pid = wanted.pop()
                total += footprint(pid)
                wanted += children.get(pid, [])
            self.peak = max(self.peak, total)

    def stop(self):
        self.over.set()
        self.join()
        return self.peak / 2**20


def run_one(engine, scene, out):
    """One run. Returns its numbers, or why there are none."""
    out.mkdir(parents=True, exist_ok=True)
    (out / "result.json").unlink(missing_ok=True)
    path = f"scenes/{scene}.json"
    memory = []
    try:
        with open(out / "log.txt", "w") as log:
            if engine in WEB:
                memory = web.run(engine, path, out, timeout=LIMIT, extra="&anisotropy=8", watch=Memory)
            else:
                process = subprocess.Popen([str(a) for a in NATIVE[engine](ROOT / path, out)], cwd=ROOT, stdout=log, stderr=log, env=os.environ | ENVIRONMENT.get(engine, {}) | {"BENCH_START": str(time.time() * 1000)})
                watch = Memory(process.pid)
                try:
                    code = process.wait(LIMIT)
                except subprocess.TimeoutExpired:
                    process.kill(); process.wait()
                    return {"failed": f"not done in {LIMIT} s"}
                finally:
                    memory = watch.stop()
                if code != 0:
                    return {"failed": f"exit code {code}"}
    except web.Failed as error:
        return {"failed": str(error)[:200]}
    if engine.startswith("rasm"):
        errors = [l for l in (out / "log.txt").read_text().splitlines() if "[error]" in l]
        if errors:
            return {"failed": errors[0][:200]}
    result = json.loads((out / "result.json").read_text()) | {"memoryMiB": memory}
    (out / "result.json").write_text(json.dumps(result))
    return result


def shapes(path):
    """A picture without its engine's brightness and contrast: gray, small, each pixel its rank among all of them."""
    gray = numpy.asarray(Image.open(path).convert("L").filter(ImageFilter.GaussianBlur(3)).resize((240, 135), Image.BOX)).astype(float)
    rank = gray.ravel().argsort(kind="stable").argsort().astype(float)
    return (rank - rank.mean()) / rank.std()


def compare(base, folder):
    """How alike the pictures of two runs are, 1 the same: the lowest correlation over the three pictures."""
    return round(min(float((shapes(base / f"picture{p}.png") * shapes(folder / f"picture{p}.png")).mean()) for p in range(3)), 3)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--rounds", type=int, default=3)
    parser.add_argument("--scenes", nargs="*", default=list(SCENES))
    parser.add_argument("--engines", nargs="*")
    args = parser.parse_args()
    for scene in args.scenes:
        engines = [e for e in (args.engines or SCENES[scene])]
        runs = {e: [] for e in engines}
        for i in range(args.rounds):
            turn = i % len(engines)
            for engine in engines[turn:] + engines[:turn]:
                if any("failed" in r for r in runs[engine]):
                    continue
                out = ROOT / "results/runs" / scene / f"{engine}-{i}"
                for again in range(3):
                    result = run_one(engine, scene, out)
                    if "failed" in result:
                        break
                    result["alike"], result["again"] = compare(ROOT / "results/runs" / scene / "rasm-0", out), again
                    if result["alike"] >= ALIKE or (scene, engine) in DARKER:
                        break
                    print(f"{scene:16} {engine:12} round {i + 1}: its pictures are not the scene's ({result['alike']}), {result['wallMsPerFrame']:.3f} ms", flush=True)
                else:
                    result = {"failed": "its pictures are not the scene's"}
                runs[engine].append(result)
                print(f"{scene:16} {engine:12} round {i + 1}: " + (result.get("failed") or f"{result['wallMsPerFrame']:.3f} ms, {result['memoryMiB']:.0f} MiB, first frame {result['loadMs']:.0f} ms"), flush=True)
        alike = {e: min(r["alike"] for r in runs[e]) for e in engines if all("failed" not in r for r in runs[e])}
        print(f"{scene:16} pictures, against RASM's: {alike}", flush=True)
        out = ROOT / "results/runs" / scene / "summary.json"
        old = json.loads(out.read_text()) if out.exists() and args.engines else {}
        keep = lambda r: {k: v for k, v in r.items() if k != "gpuMs"} | ({"gpuMs": statistics.median(r["gpuMs"])} if r.get("gpuMs") else {})
        out.write_text(json.dumps(old | {e: {"runs": [keep(r) for r in runs[e]], "alike": alike.get(e)} for e in engines}, indent=1) + "\n")


if __name__ == "__main__":
    main()
