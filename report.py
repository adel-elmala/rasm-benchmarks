"""Writes the tables of results/runs into README.md, between its "tables" marks: python3 report.py"""
import json, pathlib, statistics
import brotli
import run
ROOT = pathlib.Path(__file__).resolve().parent
RUNS = ROOT / "results/runs"
NAMES = {"rasm": "RASM", "filament": "Filament", "godot": "Godot", "bevy": "Bevy", "three": "three.js", "babylon": "Babylon.js", "rasm-web": "RASM in Chrome", "potree": "Potree"}
LESS = {("lights-1000", "filament")}   # Filament draws at most 256 of the lights, so its time is not for the same work
LAYERS = {"rasm": "KosmicKrisp", "filament": "MoltenVK", "godot": "MoltenVK"}
SCENES = {"helmet": "FlightHelmet", "sponza": "Sponza", "bistro": "Bistro", "sponza64_inside": "64 Sponzas, from inside", "objects-1000": "1,000 objects", "objects-10000": "10,000 objects",
          "objects-100000": "100,000 objects", "lights-10": "10 lights", "lights-100": "100 lights", "lights-1000": "1,000 lights", "characters-100": "100 characters", "characters-1000": "1,000 characters"}


def load(scene):
    path = RUNS / scene / "summary.json"
    return json.loads(path.read_text()) if path.exists() else {}


def number(entry, key):
    """The median over the rounds, or None: the engine did not draw the scene, or cannot tell."""
    runs = entry.get("runs", [])
    values = [r.get(key) for r in runs if "failed" not in r]
    return statistics.median(values) if values and len(values) == len(runs) and None not in values else None


def table(title, key, form, engines, scenes, best=False):
    lines = [f"**{title}**", "", "| Scene | " + " | ".join(NAMES[e] for e in engines) + " |", "|---" * (len(engines) + 1) + "|"]
    for scene, name in scenes.items():
        values = {e: number(load(scene).get(e, {}), key) for e in engines}
        least = min((v for e, v in values.items() if v is not None and (scene, e) not in LESS), default=None)
        lines.append(f"| {name} | " + " | ".join("–" if v is None else f"**{form(v)}**" if best and v == least else form(v) + "*" * ((scene, e) in LESS) for e, v in values.items()) + " |")
    return "\n".join(lines) + "\n"


def spread():
    """How far apart a scene's rounds are, at most: (highest - lowest) / median."""
    worst = {}
    for scene in SCENES | {"autzen": ""}:
        for engine, entry in load(scene).items():
            values = [r["wallMsPerFrame"] for r in entry["runs"] if "failed" not in r]
            if engine in NAMES and len(values) > 1:
                worst[(max(values) - min(values)) / statistics.median(values)] = (scene, engine)
    return sorted(worst.items(), reverse=True)


def download(engine, scene):
    """What a page sends before its scene: the engine's and the program's files, compressed as a web server would."""
    files = [ROOT / f for f in (RUNS / scene / f"{engine}-0/files.txt").read_text().split() if not f.startswith(("models/", "scenes/"))]
    return sum(len(brotli.compress(f.read_bytes(), quality=11)) for f in files) / 1e6


def main():
    meshes = ["rasm", "filament", "godot", "bevy", "rasm-web", "three", "babylon"]
    tables = [table("Frame time, ms (less is better, the best in bold)", "wallMsPerFrame", lambda v: f"{v:.2f}", meshes, SCENES, True) + "\n\\* Filament draws only 256 of the 1,000 lights, its limit.\n",
              table("CPU time of a frame, ms: all threads, native engines only", "processCpuMsPerFrame", lambda v: f"{v:.2f}", meshes[:4], SCENES, True),
              table("CPU time of the program's main thread, ms. An engine may work on other threads too: see the table above", "threadCpuMsPerFrame", lambda v: f"{v:.2f}", meshes, SCENES, True),
              table("Memory, MiB: the most the engine's processes hold", "memoryMiB", lambda v: f"{v:,.0f}", meshes, SCENES),
              table("From the start to the first full frame, s. For Godot without the time to prepare its meshes, which its editor does only once", "loadMs", lambda v: f"{v / 1000:.1f}", meshes, SCENES)]
    lines = ["**Without simpler meshes far away, ms a frame.** RASM and Godot draw a mesh with fewer triangles when it is small on the screen (LODs). The other engines draw every triangle.", "",
             "| Scene | RASM | RASM without LODs | Godot | Godot without LODs |", "|---|---|---|---|---|"]
    for s in run.SIMPLIFIED:
        values = [number(load(s).get(e, {}), "wallMsPerFrame") for e in ("rasm", "rasm-nolods", "godot", "godot-nolods")]
        lines.append(f"| {SCENES[s]} | " + " | ".join("–" if v is None else f"{v:.2f}" for v in values) + " |")
    tables.append("\n".join(lines) + "\n")
    points = [("RASM, every point", "rasm"), ("RASM, its own level of detail", "rasm-density"), ("RASM in Chrome, every point", "rasm-web"), ("Potree 1.8.2 (WebGL, in Chrome)", "potree")]
    scan = load("autzen")
    lines = ["**Autzen, 10.65 million points**", "", "| | Frame, ms | Memory, MiB | First full frame, s |", "|---|---|---|---|"]
    lines += [f"| {name} | {number(scan[e], 'wallMsPerFrame'):.2f} | {number(scan[e], 'memoryMiB'):,.0f} | {number(scan[e], 'loadMs') / 1000:.1f} |" for name, e in points if e in scan]
    tables.append("\n".join(lines) + "\n")
    lines = ["**Vulkan, ms a frame.** On a Mac Vulkan runs through a layer on Metal, not the same one for each engine, so this measures the layer too.", "",
             "| Scene | " + " | ".join(f"{NAMES[e]}, Metal | Vulkan ({layer})" for e, layer in LAYERS.items()) + " |", "|---" * (2 * len(LAYERS) + 1) + "|"]
    for s in ("sponza", "bistro"):
        values = [number(load(s).get(name, {}), "wallMsPerFrame") for e in LAYERS for name in (e, e + "-vulkan")]
        lines.append(f"| {SCENES[s]} | " + " | ".join("–" if v is None else f"{v:.2f}" for v in values) + " |")
    tables.append("\n".join(lines) + "\n")
    sizes = [f"| {NAMES[e]} | {download(e, s):.1f} |" for e, s in (("rasm-web", "sponza"), ("three", "sponza"), ("babylon", "sponza"), ("potree", "autzen")) if (RUNS / s / f"{e}-0/files.txt").exists()]
    if sizes:
        tables.append("\n".join(["**First download of a web page, MB, without the scene (brotli)**", "", "| | MB |", "|---|---|"] + sizes) + "\n")
    alike = {s: {e: v["alike"] for e, v in load(s).items() if e in NAMES and v.get("alike") is not None} for s in SCENES | {"autzen": ""}}
    print("rounds furthest apart:", [(f"{v:.1%}", k) for v, k in spread()[:8]])
    print("pictures least alike:", sorted((v, s, e) for s, of in alike.items() for e, v in of.items())[:10])
    print("no number:", [(s, e, r["failed"]) for s in SCENES for e, v in load(s).items() for r in v["runs"] if "failed" in r])
    path = ROOT / "README.md"
    text = path.read_text()
    first, last = "<!-- tables -->\n", "<!-- end of tables -->"
    path.write_text(text[:text.index(first) + len(first)] + "\n" + "\n".join(tables) + "\n" + text[text.index(last):])


if __name__ == "__main__":
    main()
