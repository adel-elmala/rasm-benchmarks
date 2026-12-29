"""Makes pictures/<scene>.jpg from the last runs: one frame of every engine, side by side."""
import json, math, pathlib
from PIL import Image, ImageDraw, ImageFont

root = pathlib.Path(__file__).parent
names = {"rasm": "RASM", "filament": "Filament", "godot": "Godot", "bevy": "Bevy", "rasm-web": "RASM in Chrome",
         "three": "three.js", "babylon": "Babylon.js", "potree": "Potree"}
size, columns, label = (480, 270), 4, 24
font = ImageFont.load_default(16)
(root / "pictures").mkdir(exist_ok=True)
for scene in sorted((root / "results/runs").iterdir()):
    if not scene.is_dir(): continue
    found = [(names[e], scene / f"{e}-0" / "picture1.png") for e in names if (scene / f"{e}-0" / "picture1.png").exists()]
    if not found: continue
    rows = math.ceil(len(found) / columns)
    sheet = Image.new("RGB", (size[0] * min(columns, len(found)), (size[1] + label) * rows), "white")
    draw = ImageDraw.Draw(sheet)
    for i, (name, path) in enumerate(found):
        x, y = i % columns * size[0], i // columns * (size[1] + label)
        sheet.paste(Image.open(path).convert("RGB").resize(size, Image.LANCZOS), (x, y + label))
        draw.text((x + 6, y + 2), name, fill="black", font=font)
    sheet.save(root / "pictures" / f"{scene.name}.jpg", quality=85)
    print(scene.name, len(found))
