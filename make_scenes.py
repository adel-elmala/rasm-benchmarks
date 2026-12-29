"""Makes the scenes that are made by code: python3 make_scenes.py. The same files go to every engine.

objects-N: N separate objects on a grid, of 8 shapes and 16 materials, seen while flying over them.
lights-N: Sponza with N small colored lights and no sun shadow.
characters-N: N copies of CesiumMan, each at its own time in its walk.
Bistro and the 64 Sponzas: the models only. Their scene files, with those of Sponza and Autzen, are written by hand.
"""
import json, math, pathlib, random, struct, subprocess, sys
ROOT = pathlib.Path(__file__).resolve().parent
MODELS, SCENES = ROOT / "models", ROOT / "scenes"


def surface(point, u, v):
    """A grid of u x v quads over a closed shape: positions, normals from the triangles around each vertex, indices."""
    positions = [point(i / u, j / v) for j in range(v + 1) for i in range(u + 1)]
    indices = [k for j in range(v) for i in range(u) for a in [j * (u + 1) + i] for k in (a, a + 1, a + u + 1, a + 1, a + u + 2, a + u + 1)]
    normals = [[0.0, 0.0, 0.0] for _ in positions]
    keys = [tuple(round(c, 5) for c in p) for p in positions]
    shared = {}
    for i in range(0, len(indices), 3):
        a, b, c = (positions[k] for k in indices[i:i + 3])
        e, f = [y - x for x, y in zip(a, b)], [y - x for x, y in zip(a, c)]
        n = (e[1] * f[2] - e[2] * f[1], e[2] * f[0] - e[0] * f[2], e[0] * f[1] - e[1] * f[0])
        for k in indices[i:i + 3]:
            shared.setdefault(keys[k], [0.0, 0.0, 0.0])
            shared[keys[k]] = [x + y for x, y in zip(shared[keys[k]], n)]
    for i, key in enumerate(keys):
        length = math.sqrt(sum(x * x for x in shared[key])) or 1.0
        normals[i] = [x / length for x in shared[key]]
    return positions, normals, indices


def shapes():
    def ball(power, u=32, v=16):  # 2: a sphere; more: a rounder box
        def at(s, t):
            a, b = 2 * math.pi * s, math.pi * t
            d = (math.sin(b) * math.sin(a), math.cos(b), math.sin(b) * math.cos(a))
            r = sum(abs(x) ** power for x in d) ** (-1 / power)
            return [0.5 * r * x for x in d]
        return surface(at, u, v)

    def ring(radius, lobes):
        def at(s, t):
            a, b = 2 * math.pi * s, -2 * math.pi * t
            r = radius * (1 + 0.25 * math.cos(lobes * a) * (lobes > 0))
            c = 0.5 - radius + r * math.cos(b) - 0.25 * radius * (lobes > 0)
            return [c * math.sin(a), r * math.sin(b), c * math.cos(a)]
        return surface(at, 32, 16)
    return [ball(2), ball(4), ball(8), ball(1.3), ring(0.12, 0), ring(0.2, 0), ring(0.15, 5), ring(0.15, 9)]


def write_gltf(path, meshes, materials, nodes):
    """meshes: (positions, normals, indices, material)."""
    data, views, accessors, out = bytearray(), [], [], []
    cache = {}

    def add(values, kind, target, component):
        flat = [x for v in values for x in v] if kind == "VEC3" else values
        views.append({"buffer": 0, "byteOffset": len(data), "byteLength": 4 * len(flat), "target": target})
        data.extend(struct.pack(f"<{len(flat)}{'f' if component == 5126 else 'I'}", *flat))
        accessor = {"bufferView": len(views) - 1, "componentType": component, "count": len(values), "type": kind}
        if kind == "VEC3":
            accessor |= {"min": [min(v[i] for v in values) for i in range(3)], "max": [max(v[i] for v in values) for i in range(3)]}
        accessors.append(accessor)
        return len(accessors) - 1
    for shape, (positions, normals, indices), material in meshes:
        if shape not in cache:
            cache[shape] = (add([[struct.unpack("<f", struct.pack("<f", x))[0] for x in p] for p in positions], "VEC3", 34962, 5126), add(normals, "VEC3", 34962, 5126), add(indices, "SCALAR", 34963, 5125))
        a, b, c = cache[shape]
        out.append({"primitives": [{"attributes": {"POSITION": a, "NORMAL": b}, "indices": c, "material": material}]})
    path.with_suffix(".bin").write_bytes(data)
    path.write_text(json.dumps({"asset": {"version": "2.0", "generator": "make_scenes.py"}, "scene": 0, "scenes": [{"nodes": list(range(len(nodes)))}], "nodes": nodes, "meshes": out, "materials": materials,
                                "buffers": [{"uri": path.with_suffix(".bin").name, "byteLength": len(data)}], "bufferViews": views, "accessors": accessors}))


def scene(name, model, camera, **more):
    s = {"name": name, "model": model, "environment": "models/venice_sunset_2k.hdr", "environmentIntensity": 1.0, "width": 1920, "height": 1080, "fovY": 60, "near": 0.1, "far": 1000,
         "sun": {"direction": [0.25, -1.0, 0.3], "color": [1.0, 0.85, 0.7], "intensity": 6.0}, "shadow": {"cascades": 4, "size": 2048, "distance": 100},
         "camera": [{"eye": e, "target": t} for e, t in camera], "warmupFrames": 200, "frames": 600, "pictures": [0.0, 0.4, 1.0]} | more
    (SCENES / f"{name}.json").write_text(json.dumps(s, indent=1) + "\n")


def objects(count):
    rng = random.Random(1)
    folder = MODELS / f"objects-{count}"
    folder.mkdir(parents=True, exist_ok=True)
    made = shapes()
    materials = []
    for i in range(16):
        color = [0.15 + 0.8 * abs(math.sin(i * 1.7 + k * 2.1)) for k in range(3)]
        materials.append({"pbrMetallicRoughness": {"baseColorFactor": color + [1.0], "metallicFactor": float(i % 4 == 3), "roughnessFactor": 0.2 + 0.05 * i}})
    meshes = [(shape, made[shape], material) for shape in range(8) for material in range(16)]
    side = math.ceil(math.sqrt(count))
    half = side * 0.75
    nodes, places = [], []
    for i in range(count):
        at = [(i % side) * 1.5 - half, rng.uniform(-0.4, 0.4), (i // side) * 1.5 - half]
        a, mesh = rng.uniform(0, 2 * math.pi), rng.randrange(len(meshes))
        turn = [0.0, math.sin(a / 2), 0.0, math.cos(a / 2)]
        nodes.append({"mesh": mesh, "translation": at, "rotation": turn})
        places.append([mesh, *at, *turn])
    write_gltf(folder / "objects.gltf", meshes, materials, nodes)
    # RASM takes an entity per object: one file per mesh and material, and the places.
    for k, mesh in enumerate(meshes):
        write_gltf(folder / f"mesh{k}.gltf", [(mesh[0], mesh[1], 0)], [materials[mesh[2]]], [{"mesh": 0}])
    (folder / "places.json").write_text(json.dumps(places))
    camera = [([-half * 0.9, 4, -half * 0.9], [0, 0, 0]), ([0, 8, -half * 0.5], [half * 0.4, 0, half]), ([half * 0.6, 14, 0], [-half * 0.2, 0, half * 0.3]), ([half * 0.9, 30, half * 0.9], [0, 0, 0])]
    scene(f"objects-{count}", f"models/objects-{count}/objects.gltf", camera, places=f"models/objects-{count}", **({"rasmInstances": 1 << 17} if count > 65536 else {}))


def lights(count):
    rng = random.Random(2)
    s = json.loads((SCENES / "sponza.json").read_text())
    out = []
    for _ in range(count):
        color = [rng.uniform(0.1, 1.0) for _ in range(3)]
        out.append({"position": [rng.uniform(-13, 12), rng.uniform(0.3, 9), rng.uniform(-6, 5.5)], "color": [round(c / max(color), 3) for c in color], "intensity": 2.0, "range": 2.5})
    s |= {"name": f"lights-{count}", "lights": out, "shadow": s["shadow"] | {"cascades": 0}, "environmentIntensity": 0.2, "frames": 600, "warmupFrames": 200}
    s["sun"] = s["sun"] | {"intensity": 0.5}
    (SCENES / f"lights-{count}.json").write_text(json.dumps(s, indent=1) + "\n")


def characters(count):
    side = math.ceil(math.sqrt(count))
    places = [[(i % side - side / 2) * 1.2, 0, (i // side - side / 2) * 1.2] for i in range(count)]
    half = side * 0.6
    camera = [([-half, 2, half + 3], [0, 0.8, 0]), ([0, 3, half + 2], [0, 0.8, -half]), ([half, 5, half + 2], [0, 0.8, 0])]
    scene(f"characters-{count}", "models/CesiumMan/CesiumMan.glb", camera, characters=places, shadow={"cascades": 4, "size": 2048, "distance": 60})


def sponzas():
    """Sponza.gltf with a node per copy, at the places in the scene file."""
    folder = MODELS / "Sponza/glTF"
    gltf = json.loads((folder / "Sponza.gltf").read_text())
    copies = json.loads((SCENES / "sponza64_inside.json").read_text())["copies"]
    gltf["nodes"] = [gltf["nodes"][0] | {"translation": place} for place in copies]
    gltf["scenes"] = [{"nodes": list(range(len(copies)))}]
    (folder / "Sponza64.gltf").write_text(json.dumps(gltf))


if __name__ == "__main__":
    sponzas()
    if not (MODELS / "Bistro/Bistro.gltf").exists():
        subprocess.run([sys.executable, "-I", ROOT / "tools/bistro.py", MODELS / "bistro-src/repo", MODELS / "Bistro"], check=True)
    helmet = next((MODELS / "FlightHelmet").rglob("*.gltf")).relative_to(ROOT)
    scene("helmet", str(helmet), [([0.9, 0.5, 0.9], [0, 0.32, 0]), ([-0.2, 0.55, 1.1], [0, 0.32, 0]), ([-0.9, 0.4, 0.6], [0, 0.32, 0])], shadow={"cascades": 4, "size": 2048, "distance": 10}, near=0.05, far=100, frames=1200)
    for n in (1000, 10000, 100000):
        objects(n)
    for n in (10, 100, 1000):
        lights(n)
    for n in (100, 1000):
        characters(n)
