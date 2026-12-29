"""Makes models/Bistro/Bistro.gltf from github.com/zeux/niagara_bistro (Amazon Lumberyard Bistro, CC BY 4.0), so that every engine loads
the same file: python3 -I bistro.py <repo folder> <out folder>
- DDS textures become PNG, at most 1024 wide. Two-channel normal maps get their z.
- The specular-glossiness materials, which three.js no longer reads, become metallic-roughness: the diffuse color as it is, roughness = 1 - gloss,
  no metal. That is not the artists' look, but it is the same work for each engine.
- Lights, animations and transmission are left out."""
import concurrent.futures, json, pathlib, shutil, sys
import numpy as np
from PIL import Image
SIZE = 1024


def convert(job):
    source, target, kind, factor = job
    image = Image.open(source); image = image.convert("RGB" if kind == "normal" and image.mode in ("L", "LA", "RGB") else "RGBA")
    if max(image.size) > SIZE:
        k = SIZE / max(image.size); image = image.resize((max(1, round(image.width * k)), max(1, round(image.height * k))), Image.BOX)
    a = np.asarray(image).astype(np.float32) / 255
    if kind == "normal":
        x, y = a[..., 0] * 2 - 1, a[..., 1] * 2 - 1; z = np.sqrt(np.clip(1 - x * x - y * y, 0, 1)); a = np.stack([x, y, z], -1) * 0.5 + 0.5
    elif kind == "gloss":
        a = np.stack([np.zeros_like(a[..., 3]), 1 - a[..., 3] * factor, np.zeros_like(a[..., 3])], -1)
    elif a[..., 3].min() > 0.99 or kind == "emissive": a = a[..., :3]
    target.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray((a * 255 + 0.5).astype(np.uint8)).save(target, compress_level=1)
    return target.stat().st_size


def main():
    repo, out = pathlib.Path(sys.argv[1]).resolve(), pathlib.Path(sys.argv[2]).resolve(); out.mkdir(parents=True, exist_ok=True)
    g = json.load(open(repo / "bistro.gltf")); jobs, images = {}, []

    def texture(ref, kind, factor=1.0):
        if ref is None: return None
        t = g["textures"][ref["index"]]; uri = g["images"][t.get("extensions", {}).get("MSFT_texture_dds", {}).get("source", t.get("source"))]["uri"]
        source = (repo / uri).resolve(); assert source.is_relative_to(repo), uri
        if not source.exists(): print("missing", uri); return None
        key = (uri, kind, factor if kind == "gloss" else 1.0)
        if key not in jobs:
            name = f"textures/{len(jobs):03}_{source.stem}_{kind}.png"; jobs[key] = (source, out / name, kind, factor); images.append({"uri": name})
        return {"index": list(jobs).index(key)}

    for m in g["materials"]:
        e = m.pop("extensions", {}).get("KHR_materials_pbrSpecularGlossiness", {})
        pbr = {"baseColorFactor": e.get("diffuseFactor", [1, 1, 1, 1]), "metallicFactor": 0.0, "roughnessFactor": 1 - e.get("glossinessFactor", 1.0)}
        base, gloss = texture(e.get("diffuseTexture"), "color"), texture(e.get("specularGlossinessTexture"), "gloss", e.get("glossinessFactor", 1.0))
        if base: pbr["baseColorTexture"] = base
        if gloss: pbr["metallicRoughnessTexture"] = gloss; pbr["roughnessFactor"] = 1.0
        m["pbrMetallicRoughness"] = pbr
        for name, kind in (("normalTexture", "normal"), ("emissiveTexture", "emissive")):
            t = texture(m.pop(name, None), kind)
            if t: m[name] = t
        if "emissiveTexture" in m: m.setdefault("emissiveFactor", [1, 1, 1])
        m.pop("occlusionTexture", None)
    g["images"], g["samplers"] = images, [{"magFilter": 9729, "minFilter": 9987, "wrapS": 10497, "wrapT": 10497}]
    g["textures"] = [{"source": i, "sampler": 0} for i in range(len(images))]
    for key in ("animations", "extensions", "extensionsUsed", "extensionsRequired", "cameras"): g.pop(key, None)
    for n in g["nodes"]: n.pop("extensions", None); n.pop("camera", None)
    for b in g["buffers"]:
        source = (repo / b["uri"]).resolve(); assert source.is_relative_to(repo); shutil.copyfile(source, out / source.name); b["uri"] = source.name
    with concurrent.futures.ProcessPoolExecutor(8) as pool: size = sum(pool.map(convert, jobs.values()))
    json.dump(g, open(out / "Bistro.gltf", "w")); print(len(jobs), "textures,", size >> 20, "MB")


if __name__ == "__main__":
    main()
