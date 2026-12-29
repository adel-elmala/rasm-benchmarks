# RASM next to other engines

The same scenes in [RASM](https://github.com/adel-elmala/rasm) and in engines people already use, on one Mac. RASM's author made this to find where RASM is slow, so **the scenes RASM loses are here too**, each with its reason.

- A few commands run everything again: see [Run it yourself](#run-it-yourself).
- No engine is in this repository. A script downloads each one at a pinned version.
- If your engine is set up badly here, please open an issue. A fair number is the goal.

## Results

Apple M4 Pro (12 CPU cores, 24 GB of memory), macOS 26, 1920 x 1080, 2026-12-29. Each number is the median of three runs or more.

<!-- tables -->

**Frame time, ms (less is better, the best in bold)**

| Scene | RASM | Filament | Godot | Bevy | RASM in Chrome | three.js | Babylon.js |
|---|---|---|---|---|---|---|---|
| FlightHelmet | 0.62 | 0.65 | 0.69 | 1.88 | 0.71 | **0.55** | 0.84 |
| Sponza | 1.47 | 1.07 | 2.55 | 2.41 | 2.08 | **1.07** | 1.65 |
| Bistro | 6.18 | 5.87 | **5.59** | 8.49 | 9.60 | 6.44 | 8.67 |
| 64 Sponzas, from inside | **2.12** | 6.96 | 4.59 | 4.31 | 3.02 | 12.76 | 16.27 |
| 1,000 objects | 1.19 | 1.54 | **1.16** | 1.96 | 1.91 | 1.30 | 2.05 |
| 10,000 objects | 2.53 | 9.11 | **2.11** | 5.76 | 4.05 | 10.55 | 13.47 |
| 100,000 objects | **7.21** | 35.33 | 11.54 | 18.57 | 11.77 | 89.35 | 113.08 |
| 10 lights | 0.80 | **0.74** | 2.23 | 1.79 | 1.18 | 0.76 | 0.78 |
| 100 lights | 1.06 | **0.99** | 3.74 | 2.56 | 1.77 | 1.25 | 1.55 |
| 1,000 lights | **3.81** | 3.33* | 19.91 | 16.20 | 7.28 | 5.21 | 8.93 |
| 100 characters | **0.88** | 1.27 | 1.27 | 1.97 | 1.28 | 2.19 | 4.57 |
| 1,000 characters | **2.68** | 11.16 | 13.40 | 7.24 | 4.51 | 36.41 | 51.38 |

\* Filament draws only 256 of the 1,000 lights, its limit.

**CPU time of a frame, ms: all threads, native engines only**

| Scene | RASM | Filament | Godot | Bevy |
|---|---|---|---|---|
| FlightHelmet | **0.24** | 0.65 | 0.36 | 6.84 |
| Sponza | **0.27** | 0.92 | 1.30 | 7.00 |
| Bistro | **2.72** | 5.50 | 2.92 | 11.97 |
| 64 Sponzas, from inside | **0.61** | 3.92 | 2.13 | 8.81 |
| 1,000 objects | **0.70** | 1.95 | 0.73 | 6.84 |
| 10,000 objects | **1.37** | 9.70 | 2.37 | 7.05 |
| 100,000 objects | **0.59** | 37.64 | 15.17 | 13.05 |
| 10 lights | **0.16** | 0.51 | 0.35 | 5.32 |
| 100 lights | **0.17** | 0.78 | 0.38 | 5.07 |
| 1,000 lights | **0.18** | 0.95* | 0.67 | 3.98 |
| 100 characters | **0.22** | 1.38 | 1.07 | 7.84 |
| 1,000 characters | **0.26** | 12.60 | 13.70 | 14.36 |

**CPU time of the program's main thread, ms. An engine may work on other threads too: see the table above**

| Scene | RASM | Filament | Godot | Bevy | RASM in Chrome | three.js | Babylon.js |
|---|---|---|---|---|---|---|---|
| FlightHelmet | 0.08 | **0.04** | – | 0.60 | – | 0.15 | 0.18 |
| Sponza | 0.14 | **0.07** | – | 0.65 | – | 0.29 | 0.72 |
| Bistro | 2.40 | 0.73 | – | 1.06 | – | 1.96 | **0.57** |
| 64 Sponzas, from inside | 0.41 | **0.37** | – | 0.78 | – | 12.65 | 14.45 |
| 1,000 objects | 0.50 | 0.28 | – | 0.57 | – | 0.33 | **0.13** |
| 10,000 objects | 1.06 | 1.70 | – | 0.49 | – | **0.30** | 1.57 |
| 100,000 objects | **0.40** | 9.25 | – | 0.50 | – | 0.44 | 13.13 |
| 10 lights | 0.07 | **0.04** | – | 0.53 | – | 0.08 | 0.25 |
| 100 lights | 0.08 | **0.08** | – | 0.51 | – | 0.09 | 0.36 |
| 1,000 lights | **0.09** | 0.11* | – | 0.45 | – | 0.32 | 1.56 |
| 100 characters | **0.09** | 0.42 | – | 0.51 | – | 2.16 | 4.10 |
| 1,000 characters | **0.10** | 4.50 | – | 0.45 | – | 36.28 | 51.21 |

**Memory, MiB: the most the engine's processes hold**

| Scene | RASM | Filament | Godot | Bevy | RASM in Chrome | three.js | Babylon.js |
|---|---|---|---|---|---|---|---|
| FlightHelmet | 1,801 | 1,288 | 1,101 | 1,289 | 2,397 | 1,816 | 1,679 |
| Sponza | 1,671 | 1,426 | 1,379 | 1,393 | 2,741 | 1,936 | 1,682 |
| Bistro | 4,808 | 3,540 | 3,713 | 3,886 | 7,432 | 5,330 | 5,747 |
| 64 Sponzas, from inside | 1,863 | 2,173 | 1,599 | 1,712 | 2,896 | 2,880 | 2,469 |
| 1,000 objects | 948 | 766 | 769 | 850 | 1,729 | 992 | 1,223 |
| 10,000 objects | 1,169 | 2,076 | 910 | 1,373 | 1,930 | 1,452 | 1,882 |
| 100,000 objects | 1,866 | 7,156 | 1,679 | 2,066 | 2,277 | 1,858 | 2,827 |
| 10 lights | 1,607 | 1,210 | 1,315 | 1,382 | 2,612 | 1,930 | 1,502 |
| 100 lights | 1,604 | 1,317 | 1,313 | 1,375 | 2,611 | 1,944 | 1,568 |
| 1,000 lights | 1,594 | 1,317* | 1,319 | 1,322 | 2,599 | 1,887 | 1,522 |
| 100 characters | 968 | 635 | 803 | 824 | 2,278 | 1,087 | 1,207 |
| 1,000 characters | 1,449 | 1,269 | 1,412 | 1,057 | 3,306 | 1,883 | 2,614 |

**From the start to the first full frame, s. For Godot without the time to prepare its meshes, which its editor does only once**

| Scene | RASM | Filament | Godot | Bevy | RASM in Chrome | three.js | Babylon.js |
|---|---|---|---|---|---|---|---|
| FlightHelmet | 0.2 | 0.6 | 1.1 | 0.3 | 2.2 | 0.4 | 1.7 |
| Sponza | 0.3 | 0.6 | 1.1 | 0.4 | 3.1 | 0.4 | 1.6 |
| Bistro | 1.2 | 2.7 | 3.7 | 0.7 | 11.2 | 1.0 | 3.4 |
| 64 Sponzas, from inside | 0.3 | 0.6 | 1.1 | 0.5 | 3.1 | 0.6 | 1.7 |
| 1,000 objects | 0.1 | 0.3 | 0.5 | 0.3 | 1.3 | 0.3 | 1.5 |
| 10,000 objects | 0.1 | 0.3 | 0.5 | 0.4 | 1.3 | 0.3 | 1.7 |
| 100,000 objects | 0.2 | 0.5 | 0.7 | 1.1 | 1.7 | 1.0 | 4.3 |
| 10 lights | 0.3 | 0.6 | 1.1 | 0.4 | 3.0 | 0.4 | 1.6 |
| 100 lights | 0.3 | 0.6 | 1.1 | 0.4 | 3.0 | 0.4 | 1.6 |
| 1,000 lights | 0.3 | 0.6* | 1.1 | 0.5 | 3.0 | 0.4 | 2.9 |
| 100 characters | 0.1 | 0.3 | 0.5 | 0.3 | 1.2 | 0.3 | 1.6 |
| 1,000 characters | 0.1 | 0.3 | 1.3 | 0.4 | 1.2 | 0.7 | 2.7 |

**Without simpler meshes far away, ms a frame.** RASM and Godot draw a mesh with fewer triangles when it is small on the screen (LODs). The other engines draw every triangle.

| Scene | RASM | RASM without LODs | Godot | Godot without LODs |
|---|---|---|---|---|
| FlightHelmet | 0.62 | 0.69 | 0.69 | 0.70 |
| Sponza | 1.47 | 1.49 | 2.55 | 2.56 |
| Bistro | 6.18 | 6.58 | 5.59 | 6.01 |
| 64 Sponzas, from inside | 2.12 | 2.25 | 4.59 | 6.53 |
| 1,000 objects | 1.19 | 1.24 | 1.16 | 1.52 |
| 10,000 objects | 2.53 | 4.06 | 2.11 | 4.94 |
| 100,000 objects | 7.21 | 23.28 | 11.54 | 25.26 |
| 100 characters | 0.88 | 1.55 | 1.27 | 1.51 |
| 1,000 characters | 2.68 | 7.77 | 13.40 | 13.50 |

**Autzen, 10.65 million points**

| | Frame, ms | Memory, MiB | First full frame, s |
|---|---|---|---|
| RASM, every point | 3.41 | 1,265 | 0.7 |
| RASM, its own level of detail | 1.99 | 1,265 | 0.7 |
| RASM in Chrome, every point | 7.71 | 2,308 | 6.1 |
| Potree 1.8.2 (WebGL, in Chrome) | 4.21 | 2,685 | 6.6 |

**Vulkan, ms a frame.** On a Mac Vulkan runs through a layer on Metal, not the same one for each engine, so this measures the layer too.

| Scene | RASM, Metal | Vulkan (KosmicKrisp) | Filament, Metal | Vulkan (MoltenVK) | Godot, Metal | Vulkan (MoltenVK) |
|---|---|---|---|---|---|---|
| Sponza | 1.47 | 5.03 | 1.07 | 1.13 | 2.55 | 2.50 |
| Bistro | 6.18 | 11.84 | 5.87 | 5.97 | 5.59 | 5.64 |

**First download of a web page, MB, without the scene (brotli)**

| | MB |
|---|---|
| RASM in Chrome | 4.4 |
| three.js | 0.7 |
| Babylon.js | 1.6 |
| Potree | 0.9 |

<!-- end of tables -->

## What the numbers say

**RASM is the fastest in 5 of the 12 scenes** that several engines draw: 64 halls, 100,000 objects, 1,000 lights, and both scenes of characters. In the other seven, one to three engines are faster.

- **Where RASM wins:** very many objects, objects hidden behind others, many lights and animated characters. With 100,000 objects RASM takes 7 ms a frame, Godot 12, Bevy 19 and Filament 35.
- **What wins there:** in three of the five scenes, its simpler meshes far away. Without them Bevy is faster than RASM with 100,000 objects (18.6 ms against 23.3) and with 1,000 characters (7.2 against 7.8), and Filament with 100 characters (1.27 against 1.55). The 64 halls RASM wins without them too.
- **Where it loses:** small scenes, mostly because of its shadow maps, a street with many cut-out leaves, and 1,000 to 10,000 objects, where Godot is faster.
- **The CPU:** RASM's threads together work the least of the native engines in every scene. Its main thread does not: see [the weak spots](#other-weak-spots).
- **In Chrome:** a RASM frame takes 1.2 to 1.9 times as long as on Metal, and 2.3 times for the scan. It is faster than three.js and Babylon.js in the 64 halls, with 10,000 objects or more, and with characters. three.js is faster in the other seven scenes, and Babylon.js in four of those.

### Each scene RASM loses, and why

`why.py` measures these again, with one thing changed at a time. Its numbers are in [results/why.json](results/why.json).

| Scene | Faster | RASM | Why |
|---|---|---|---|
| FlightHelmet | three.js 0.55 | 0.62 | **Shadow maps.** They add 0.34 ms in RASM, 0.15 in three.js and 0.09 in Filament. Without them RASM is the fastest of the three: 0.28, 0.40 and 0.56. Maps of 256 x 256 save a quarter of that, so most of it is not their pixels ([P60](https://github.com/adel-elmala/rasm/blob/main/docs/code_review.md)) |
| Sponza | three.js and Filament 1.07 | 1.47 | **Shadow maps**, for most of it: they add 0.72 ms in RASM and 0.39 in the other two. Without them it is 0.75, 0.67 and 0.68 ([P60](https://github.com/adel-elmala/rasm/blob/main/docs/code_review.md)) |
| Bistro | Godot 5.59, Filament 5.87 | 6.18 | **Cut-out materials**, mostly leaves. With every material opaque RASM takes 4.74 ms, Filament 5.43 and Godot 4.55. Two thirds of what they cost RASM is in the shadow maps. Against Godot the shadow maps matter too: they add 1.3 ms there and 3.8 in RASM, and we can explain only part of that ([P60](https://github.com/adel-elmala/rasm/blob/main/docs/code_review.md)) |
| 1,000 objects | Godot 1.16 | 1.19 | Most likely, **Godot simplifies small objects more**: simpler meshes save it 0.36 ms and RASM 0.04. If RASM may be wrong by 2 pixels in place of 1, it takes 1.04 ms |
| 10,000 objects | Godot 2.11 | 2.53 | The same, and **occlusion culling** that hides almost nothing here. Without it RASM takes 2.30 ms, with 2 pixels 2.18, and with both 1.96 ([P69](https://github.com/adel-elmala/rasm/blob/main/docs/code_review.md)) |
| 10 and 100 lights | Filament 0.74 and 0.99. With 10 also three.js 0.76 and Babylon.js 0.78 | 0.80 and 1.06 | Against Filament and Babylon.js **not the lights**: without any, RASM takes 0.75 ms, they 0.67 and 0.68, and three.js 0.74. The likely cause is the passes of GPU culling, about 0.06 ms by RASM's own GPU timers, though nothing is hidden there ([P67](https://github.com/adel-elmala/rasm/blob/main/docs/code_review.md)) |
| Autzen, in Chrome | Potree 4.21 | 7.71 | WebGPU draws a point as one pixel only, and has no 64-bit atomics. RASM uses two compute passes for what Potree gets from WebGL ([P57](https://github.com/adel-elmala/rasm/blob/main/docs/code_review.md)) |

### Other weak spots

- **Memory:** RASM holds the most of the native engines in 9 of the 12 scenes. Its geometry pools have a fixed size, about 285 MiB by default and 1.3 GiB in Bistro. That is a large part of the gap, but not all of it ([P68](https://github.com/adel-elmala/rasm/blob/main/docs/code_review.md)). With 100,000 objects it holds 1,866 MiB, Godot 1,679 and Filament 7,156.
- **The main thread:** 2.4 ms a frame in Bistro, against 0.7 in Filament, which works on other threads. Metal has no draw call that reads its count from the GPU, so RASM issues every draw that a frame might need ([P66](https://github.com/adel-elmala/rasm/blob/main/docs/code_review.md)). The GPU is the slower side there, so the frame does not get longer.
- **Vulkan on a Mac:** a frame takes 3.4 times as long as on Metal in Sponza, and 1.9 times in Bistro. RASM starts only on the KosmicKrisp driver. In a separate run Filament was slow on that driver too, 4.0 ms in Sponza ([P65](https://github.com/adel-elmala/rasm/blob/main/docs/code_review.md)). On a Mac, use Metal.
- **A web page:** RASM's has the largest download, 4.4 MB against 0.7 for three.js, the slowest start in most scenes, and the most memory in nearly all of them.

### The pictures

One frame of each engine. The rest are in [pictures/](pictures).

![Bistro in RASM, five other engines, and RASM in Chrome](pictures/bistro.jpg)

With 1,000 lights Filament draws only 256 of them, its limit, so its time there is not compared:

![Sponza with 1,000 lights in RASM, five other engines, and RASM in Chrome](pictures/lights-1000.jpg)

## The scenes

| Scene | What it tests |
|---|---|
| FlightHelmet | One small model: what a frame costs at least |
| Sponza | Textures and shadows in a hall |
| Bistro | A whole street: 2,909 objects, 4.2 million triangles, many materials, cut-out leaves |
| 64 Sponzas, from inside | 64 copies of the hall, most of them hidden behind walls |
| 1,000 to 100,000 objects | Separate objects of 8 shapes and 16 materials, seen while flying over them |
| 10 to 1,000 lights | Sponza with small colored lights and no shadows |
| 100 and 1,000 characters | Copies of CesiumMan, each at its own time in its walk |
| Autzen | A laser scan of a stadium, 10.65 million points |

An engine takes only the scenes it is made for, so only RASM and Potree draw the scan.

## The rules of a fair run

**The same work**
- The same model files, camera path, sun, environment light and resolution. No bloom, no ambient occlusion and no anti-aliasing. Not every program reads the copies the same way: see the known differences.
- Four shadow maps (cascades) of 2048 x 2048 pixels, drawn again in every frame.
- AgX tone mapping, except in Babylon.js, which has none and uses ACES.
- Textures are filtered with 8x anisotropy. Filament keeps glTF textures at 1x, so its program forces 8x on every trilinear sampler. Bevy's textures have no mipmaps, see below.
- Every scan point is drawn, as squares of 2 pixels. RASM's own level of detail has a line of its own.

**The same clock**
- The time is the whole run's time divided by its frames. No display slows anything down, and up to two frames are under way at once, so the number is the time of the slower side, the CPU or the GPU. The engines' own GPU timers do not measure the same thing, so they are not compared.
- Every engine warms up first, for 100 to 300 frames.
- The first full frame is counted from the start of the program, or from opening the page, until the GPU has finished a frame with the whole scene. For Godot, the time to prepare its meshes is left out, because its editor does that only once.

**No favours**
- One engine at a time, in turns, and each round starts with another engine. Heat and background work then favour nobody.
- Each engine is a release build with the fast paths its own documentation gives, in each scene where they made it faster. RASM keeps its default settings, except the size of its fixed pools, which Bistro, 100,000 objects and the scan need larger. The table below lists them.
- A run counts only if the program ended well and its pictures show the scene. A script compares the three pictures of every run with RASM's, and does a run again if they do not match. That has happened: Godot stops drawing while another window covers its own, and RASM once seemed very fast because it drew nothing. RASM's log is searched for errors too.

**What each engine uses, and what it could still use**

Where a setting helped only some scenes, the engine has it only there.

| Engine | Used | Not used |
|---|---|---|
| RASM | Its defaults: simpler meshes far away, GPU culling, occlusion culling | |
| Filament | Automatic instancing | Hardware instances that the program sets up itself |
| Godot | What its editor makes when it imports a model: simpler meshes for far away, and welded meshes for the shadow maps (not for animated ones) | `MultiMesh`. Occlusion culling, which needs occluders baked in the editor |
| Bevy | Its defaults: GPU culling and batching. Occlusion culling in the 64 halls: in the other scenes a frame took up to 1.5 times as long with it | Mipmaps, see below |
| three.js | `InstancedMesh` for every mesh, also one used once, and render bundles. Neither in the 64 halls, where it was slower with them, and no bundles with glass or characters. Frozen objects, clustered lights | `BatchedMesh`, which can leave out objects that are out of view: not tried |
| Babylon.js | Instances, which its glTF reader makes. Snapshot rendering in Bistro and with many objects, which draws what is out of view too: it was slower in the 64 halls and gained nothing in the small scenes. Frozen objects and materials, clustered lights | Thin instances |

**Known differences**
- RASM and Godot draw simpler meshes far away, and the other engines draw every triangle. A table above shows both without them.
- **Loading is not the same work for the copies.** RASM and Godot place the 1,000 to 100,000 objects from a list, and RASM the 64 halls too. The others load a glTF file with a node per copy. RASM's own reader stores a mesh again for each node that uses it ([P17](https://github.com/adel-elmala/rasm/blob/main/docs/code_review.md)), and Godot's is slow with many nodes. So the start times and the memory of these scenes say less.
- Bevy's glTF reader makes no mipmaps, and this program does not make them another way. That probably costs Bevy time.
- Filament makes its materials while it loads, which is slower than its ready-made ones but draws faster. Its start time holds that work.
- Equal pictures do not prove equal work. The engines filter shadows in different ways and fit their shadow maps differently.
- A web engine's memory is that of the whole browser, and its main-thread time is the time that the page's own code takes, not CPU time.
- The time to the first frame is a first visit for a web page, and a later start for a native program, whose compiled shaders are kept.
- The CPU times also depend on which of the Mac's cores the system picks, so small differences there mean little.
- "–" means that the engine did not finish the scene in 240 seconds, or that it cannot tell that number.
- Only one machine was measured. Another GPU can give another order.

## The engines

| Engine | Version | Runs on |
|---|---|---|
| RASM | `main` after 0.3.0, at the commit in `build.sh` | Metal 4, and WebGPU in Chrome |
| [Filament](https://github.com/google/filament) | 1.82.0 | Metal |
| [Godot](https://godotengine.org) | 4.8, Forward+ | Metal |
| [Bevy](https://bevy.org) | 0.20.1 | Metal, through wgpu |
| [three.js](https://threejs.org) | r188 | WebGPU in Chrome |
| [Babylon.js](https://www.babylonjs.com) | 9.40.0 | WebGPU in Chrome |
| [Potree](https://github.com/potree/potree) | 1.8.2 | WebGL in Chrome |

Unreal and Unity are left out: their licenses would have to allow publishing the numbers.

## Run it yourself

You need a Mac with Apple silicon and macOS 26, Xcode, CMake, Ninja, vcpkg (with `VCPKG_ROOT` set), rustup, Emscripten 7, Google Chrome and Python 3.10 or later. The Vulkan runs also need the Vulkan SDK, installed for the whole system with its KosmicKrisp driver.

```sh
python3 -m venv engines/venv && engines/venv/bin/pip install pillow numpy brotli
engines/venv/bin/python fetch.py            # the engines and the models, checked against their checksums
engines/venv/bin/python make_scenes.py      # the scenes that are made by code, and Bistro as glTF
./build.sh                                  # RASM from its source, and the programs; set EMSDK first for RASM in Chrome
engines/venv/bin/python run.py --rounds 3   # about an hour; close other programs first
engines/venv/bin/python report.py           # fills the tables above
engines/venv/bin/python pictures.py         # puts the engines' pictures side by side
engines/venv/bin/python why.py              # the scenes RASM loses, with one thing changed at a time
```

`run.py --scenes sponza --engines rasm filament` runs a part. Results go to `results/runs/`, with three pictures of each run.

## How it is built

| File | What |
|---|---|
| `scenes/*.json` | A scene: the model, the sun, the shadows, the camera's path |
| `programs/<engine>/` | One small program per engine, which draws a scene file and saves its times and pictures |
| `run.py`, `web.py` | Run them in turns, and measure memory |
| `why.py` | Runs the scenes RASM loses with one thing changed at a time |
| `report.py`, `pictures.py` | Make the tables and the side-by-side pictures |
| `fetch.py`, `make_scenes.py`, `tools/bistro.py` | Download and make what git does not hold |
| `build.sh` | Builds RASM from its source, and the programs |

## Licenses

The code here is MIT. The models are downloaded, not copied here, and keep their own licenses. The pictures are renders of them:

- **Bistro:** Amazon Lumberyard Bistro, [Open Research Content Archive (ORCA)](https://developer.nvidia.com/orca/amazon-lumberyard-bistro), CC BY 4.0, from [zeux/niagara_bistro](https://github.com/zeux/niagara_bistro), whose own files are MIT. Changed: its materials are turned into metallic-roughness and its textures are at most 1024 pixels wide, the same for every engine.
- **Sponza, FlightHelmet, CesiumMan:** [Khronos glTF Sample Assets](https://github.com/KhronosGroup/glTF-Sample-Assets). Sponza is under the Cryengine Limited License Agreement, FlightHelmet is CC0, and CesiumMan is CC BY 4.0, © 2017 Cesium, with a trademark limit.
- **Autzen:** the public sample scan that Hobu, Inc. hosts. We found no license stated for it.
- **The sky:** Venice Sunset by [Poly Haven](https://polyhaven.com/a/venice_sunset), CC0.
