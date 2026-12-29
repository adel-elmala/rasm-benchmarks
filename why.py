"""Why RASM loses a scene: the same scenes with one thing changed, in turns: python3 why.py [--rounds 3] [case ...]

Each case changes the scene file or RASM's settings, and nothing else. The medians go to results/why.json. Run it after run.py.
"""
import argparse, json, shutil, statistics
import run
OUT = run.ROOT / "results/raw/why"
RASM = run.NATIVE["rasm"]


def without_shadows(scene): scene["shadow"]["cascades"] = 0
def without_lights(scene): scene["lights"] = []
def shadow_size(size): return lambda scene: scene["shadow"].update(size=size)
def as_it_is(scene): pass


def all_opaque(scene):
    """Bistro whose cut-out leaves and glass are drawn as solid surfaces."""
    model = run.ROOT / scene["model"]
    gltf = json.loads(model.read_text())
    for material in gltf["materials"]:
        material.pop("alphaMode", None), material.pop("alphaCutoff", None)
    changed = model.with_name("BistroOpaque.gltf")
    changed.write_text(json.dumps(gltf))
    scene["model"] = str(changed.relative_to(run.ROOT))


# RASM with one setting changed
run.NATIVE["rasm-no-occlusion"] = lambda s, o: RASM(s, o) + ["--no-occlusion"]
run.NATIVE["rasm-lod-error-2"] = lambda s, o: RASM(s, o) + ["--lod-error", "2"]
run.NATIVE["rasm-both"] = lambda s, o: RASM(s, o) + ["--no-occlusion", "--lod-error", "2"]
CASES = {  # name: (scene, change, engines)
    "helmet, no shadows": ("helmet", without_shadows, ["rasm", "filament", "three"]),
    "helmet, shadow maps of 256": ("helmet", shadow_size(256), ["rasm", "filament"]),
    "sponza, no shadows": ("sponza", without_shadows, ["rasm", "filament", "three"]),
    "bistro, no shadows": ("bistro", without_shadows, ["rasm", "filament", "godot"]),
    "bistro, all opaque": ("bistro", all_opaque, ["rasm", "filament", "godot"]),
    "bistro, all opaque, no shadows": ("bistro", lambda scene: (all_opaque(scene), without_shadows(scene)), ["rasm", "filament", "godot"]),
    "lights-10, no lights": ("lights-10", without_lights, ["rasm", "filament", "three", "babylon"]),
    "objects-1000, settings": ("objects-1000", as_it_is, ["rasm", "rasm-no-occlusion", "rasm-lod-error-2", "rasm-both"]),
    "objects-10000, settings": ("objects-10000", as_it_is, ["rasm", "rasm-no-occlusion", "rasm-lod-error-2", "rasm-both"]),
}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("cases", nargs="*", default=list(CASES))
    parser.add_argument("--rounds", type=int, default=3)
    args = parser.parse_args()
    path = run.ROOT / "results/why.json"
    found = json.loads(path.read_text()) if path.exists() else {}
    for case in args.cases:
        base, change, engines = CASES[case]
        scene = json.loads((run.ROOT / f"scenes/{base}.json").read_text())
        change(scene)
        changed = run.ROOT / "scenes/why.json"
        changed.write_text(json.dumps(scene))
        times, first = {e: [] for e in engines}, None
        for i in range(args.rounds):
            turn = i % len(engines)
            for engine in engines[turn:] + engines[:turn]:
                out = OUT / case.replace(", ", "-").replace(" ", "-") / engine
                result = run.run_one(engine, "why", out)
                if "failed" in result:
                    raise SystemExit(f"{case}, {engine}: {result['failed']}")
                if first is None:   # RASM's first run, which the others are compared with
                    first = OUT / "first"
                    shutil.rmtree(first, ignore_errors=True)
                    shutil.copytree(out, first)
                if run.compare(first, out) < run.ALIKE:
                    raise SystemExit(f"{case}, {engine}: its pictures are not the scene's")
                times[engine].append(result["wallMsPerFrame"])
        changed.unlink()
        found[case] = {e: round(statistics.median(t), 3) for e, t in times.items()}
        print(case, found[case], flush=True)
        path.write_text(json.dumps(found, indent=1) + "\n")


if __name__ == "__main__":
    main()
