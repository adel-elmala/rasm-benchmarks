"""Downloads the engines at their pinned versions into engines/ and the models into models/, which git ignores: python3 fetch.py [name ...]

Each file is checked against the checksum below before it is opened. Bevy is a crate, so cargo fetches it (programs/bevy).
"""
import base64, hashlib, pathlib, shutil, subprocess, sys, tarfile, tempfile, urllib.request
ROOT = pathlib.Path(__file__).resolve().parent
ENGINES, MODELS = ROOT / "engines", ROOT / "models"
NPM = "https://registry.npmjs.org/"
# name: (address, "sha256:hex" or npm's "sha512-base64", folder)
FILES = {
    "filament": ("https://github.com/google/filament/releases/download/v1.82.0/filament-v1.82.0-mac.tgz", "sha256:7e2b8e2994321b5d3b0bccdda72aec64851de95566cdb64409fc6288d79eaf61", "filament"),
    "godot": ("https://github.com/godotengine/godot/releases/download/4.8-stable/Godot_v4.8-stable_macos.arm64.zip", "sha512-PfHbTzs+z6+ddZFm4xKYgaPPiOPCrZGQy9bXgxxCgmqhOqRo5x2DwnNoxvq9D1aJtpAs4841DmCgSsCBromRtQ==", "godot"),
    "three": (NPM + "three/-/three-0.188.0.tgz", "sha512-GaivmqgAanchd5Jcw3qV2BY6HwWjkJsYDIuG7MHFNAiVFqrJJjgUtZR+wfCNNIfoWb7pFGcI5nywzfeyvCamYg==", "three"),
    "babylon": (NPM + "babylonjs/-/babylonjs-9.40.0.tgz", "sha512-36yAKDF6YDdawH3mUYb9y+MGwWSR2/xnA2rAcpxm5F0vXQUpKjZoGDZkBJepp8ABqUR88UL6MyAKUZjI1i0h8w==", "babylon"),
    "babylon-loaders": (NPM + "babylonjs-loaders/-/babylonjs-loaders-9.40.0.tgz", "sha512-hfzd78WETKK0PDnvqTL0OJxCsWwPATDdQpq5WYIe4GfLLF2MjggJflXGLTtJrtu2bfBDJr2xXzNJlXfBCzB90g==", "babylon-loaders"),
    "potree": ("https://github.com/potree/potree/releases/download/1.8.2/Potree_1.8.2.zip", "sha256:c140a8bce0ce129de762fbc0fd3ba7c21120ffd36d423dd2755abb39f32aebe5", "potree"),
}
# Folders of a git repository at a commit: name: (repository, commit, {folder there: folder in models/})
SAMPLES = ("https://github.com/KhronosGroup/glTF-Sample-Assets.git", "6927e3f720516e33929f0361d564a2c075f4b3d2")
REPOSITORIES = {
    "samples": (*SAMPLES, {"Models/Sponza/glTF": "Sponza/glTF", "Models/FlightHelmet/glTF": "FlightHelmet", "Models/CesiumMan/glTF-Binary": "CesiumMan"}),
    "bistro": ("https://github.com/zeux/niagara_bistro.git", "2bdb6a410f8ebd475d3737e7c8e038ed2b00b02e", {".": "bistro-src/repo"}),
}
# Single files: name: (address, "sha256:hex", file in models/)
SINGLE = {
    "environment": ("https://raw.githubusercontent.com/adel-elmala/rasm/v0.3.0/assets/environments/venice_sunset_2k.hdr", "sha256:cbfac020ee17ab36016ccc7fbe9020b828587b9864af6ecda0a93089914889a6", "venice_sunset_2k.hdr"),
    "autzen": ("https://s3.amazonaws.com/hobu-lidar/autzen-classified.copc.laz", "sha256:db2d56cdfa058bffccdc5d6019dae2fc9c6a551df10a5523c06c76a3e25a27fa", "Autzen/autzen-classified.copc.laz"),
}


def checksum(path, kind):
    digest = hashlib.new("sha512" if kind.startswith("sha512") else "sha256", path.read_bytes())
    return "sha512-" + base64.b64encode(digest.digest()).decode() if kind.startswith("sha512") else "sha256:" + digest.hexdigest()


def fetch_repository(name):
    address, commit, folders = REPOSITORIES[name]
    if all((MODELS / target).exists() for target in folders.values()):
        return
    with tempfile.TemporaryDirectory(dir=MODELS) as temporary:
        git = lambda *arguments: subprocess.run(["git", "-C", temporary, *arguments], check=True)
        git("init", "--quiet"); git("remote", "add", "origin", address)
        if "." not in folders:
            git("sparse-checkout", "set", *folders)
        git("fetch", "--quiet", "--depth", "1", "--filter=blob:none", "origin", commit); git("checkout", "--quiet", commit)
        for source, target in folders.items():
            (MODELS / target).parent.mkdir(parents=True, exist_ok=True)
            shutil.copytree(pathlib.Path(temporary) / source, MODELS / target, dirs_exist_ok=True, ignore=shutil.ignore_patterns(".git"))
            print(name, "is in", MODELS / target)


def fetch_single(name):
    address, expected, target = SINGLE[name]
    file = MODELS / target
    if not file.exists():
        file.parent.mkdir(parents=True, exist_ok=True)
        print("downloading", address, flush=True)
        urllib.request.urlretrieve(address, file)
    found = checksum(file, expected)
    if found != expected:
        sys.exit(f"{name}: the checksum is {found}, not {expected}")


def main():
    ENGINES.mkdir(exist_ok=True); MODELS.mkdir(exist_ok=True)
    for name in sys.argv[1:] or [*FILES, *REPOSITORIES, *SINGLE]:
        if name in REPOSITORIES:
            fetch_repository(name)
            continue
        if name in SINGLE:
            fetch_single(name)
            continue
        address, expected, folder = FILES[name]
        file, target = ENGINES / address.rsplit("/", 1)[1], ENGINES / folder
        if not file.exists():
            print("downloading", address, flush=True)
            urllib.request.urlretrieve(address, file)
        found = checksum(file, expected)
        if found != expected:
            sys.exit(f"{name}: the checksum is {found}, not {expected}")
        if target.exists():
            continue
        target.mkdir()
        if file.suffix == ".zip":
            subprocess.run(["ditto", "-xk", file, target], check=True)  # keeps a Mac app's permissions
        else:
            with tarfile.open(file) as archive:
                archive.extractall(target, filter="data")
        print(name, "is in", target)


if __name__ == "__main__":
    main()
