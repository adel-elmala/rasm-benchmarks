# RASM next to other engines

The same scenes in [RASM](https://github.com/adel-elmala/rasm) and in engines people already use, on one Mac. RASM's author made this to find where RASM is slow, so **the scenes RASM loses are here too**, each with its reason.

- A few commands run everything again: see [Run it yourself](#run-it-yourself).
- No engine is in this repository. A script downloads each one at a pinned version.
- If your engine is set up badly here, please open an issue. A fair number is the goal.

## Results

Apple M4 Pro (12 CPU cores, 24 GB of memory), macOS 26, 1920 x 1080, 2026-12-30. Each number is the median of three runs or more.

<!-- tables -->

**Frame time, ms (less is better, the best in bold)**

| Scene | RASM | Filament | Godot | Bevy | RASM in Chrome | three.js | Babylon.js |
|---|---|---|---|---|---|---|---|
| FlightHelmet | **0.53** | 0.66 | 0.69 | 1.94 | 0.72 | 0.55 | 0.84 |
| Sponza | 1.36 | 1.07 | 2.58 | 2.37 | 2.06 | **1.06** | 1.64 |
| Bistro | 5.65 | 5.88 | **5.63** | 8.62 | 9.14 | 6.46 | 8.68 |
| 64 Sponzas, from inside | **2.01** | 6.97 | 4.62 | 4.38 | 3.02 | 13.00 | 16.26 |
| 1,000 objects | **1.12** | 1.55 | 1.16 | 1.96 | 1.96 | 1.32 | 2.06 |
| 10,000 objects | 2.27 | 9.17 | **2.12** | 5.78 | 3.91 | 10.47 | 13.51 |
| 100,000 objects | **6.89** | 35.60 | 11.62 | 18.72 | 11.66 | 90.11 | 113.99 |
| 10 lights | 0.78 | **0.74** | 2.26 | 1.79 | 1.19 | 0.77 | 0.78 |
| 100 lights | 1.04 | **1.00** | 3.76 | 2.58 | 1.83 | 1.26 | 1.57 |
| 1,000 lights | **3.82** | 3.35* | 20.98 | 16.44 | 7.62 | 5.25 | 9.03 |
| 100 characters | **0.80** | 1.28 | 1.28 | 1.92 | 1.31 | 2.17 | 4.54 |
| 1,000 characters | **2.62** | 11.26 | 13.71 | 7.25 | 4.59 | 36.54 | 50.98 |

\* Filament draws only 256 of the 1,000 lights, its limit.

**CPU time of a frame, ms: all threads, native engines only**

| Scene | RASM | Filament | Godot | Bevy |
|---|---|---|---|---|
| FlightHelmet | **0.16** | 0.65 | 0.37 | 7.01 |
| Sponza | **0.25** | 0.90 | 1.25 | 6.94 |
| Bistro | **2.63** | 5.44 | 2.95 | 12.03 |
| 64 Sponzas, from inside | **0.58** | 3.87 | 1.98 | 8.70 |
| 1,000 objects | **0.63** | 1.93 | 0.75 | 6.85 |
| 10,000 objects | **0.90** | 9.57 | 2.43 | 7.08 |
| 100,000 objects | **0.52** | 38.07 | 15.10 | 13.09 |
| 10 lights | **0.14** | 0.51 | 0.40 | 5.36 |
| 100 lights | **0.15** | 0.83 | 0.38 | 5.07 |
| 1,000 lights | **0.16** | 0.93* | 0.73 | 4.00 |
| 100 characters | **0.20** | 1.37 | 1.10 | 7.44 |
| 1,000 characters | **0.23** | 12.61 | 13.98 | 14.12 |

**CPU time of the program's main thread, ms. An engine may work on other threads too: see the table above**

| Scene | RASM | Filament | Godot | Bevy | RASM in Chrome | three.js | Babylon.js |
|---|---|---|---|---|---|---|---|
| FlightHelmet | 0.05 | **0.04** | – | 0.63 | – | 0.16 | 0.17 |
| Sponza | 0.13 | **0.07** | – | 0.66 | – | 0.29 | 0.71 |
| Bistro | 2.34 | 0.72 | – | 1.09 | – | 2.11 | **0.57** |
| 64 Sponzas, from inside | 0.39 | **0.37** | – | 0.77 | – | 12.89 | 14.41 |
| 1,000 objects | 0.47 | 0.28 | – | 0.58 | – | 0.33 | **0.15** |
| 10,000 objects | 0.69 | 1.68 | – | 0.50 | – | **0.31** | 1.55 |
| 100,000 objects | **0.36** | 9.27 | – | 0.50 | – | 0.47 | 13.20 |
| 10 lights | 0.06 | **0.04** | – | 0.53 | – | 0.08 | 0.25 |
| 100 lights | **0.07** | 0.09 | – | 0.52 | – | 0.09 | 0.34 |
| 1,000 lights | **0.08** | 0.11* | – | 0.45 | – | 0.33 | 1.41 |
| 100 characters | **0.08** | 0.42 | – | 0.48 | – | 2.13 | 4.15 |
| 1,000 characters | **0.09** | 4.56 | – | 0.44 | – | 36.35 | 50.81 |

**Memory, MiB: the most the engine's processes hold**

| Scene | RASM | Filament | Godot | Bevy | RASM in Chrome | three.js | Babylon.js |
|---|---|---|---|---|---|---|---|
| FlightHelmet | 1,799 | 1,287 | 1,099 | 1,288 | 2,389 | 1,821 | 1,734 |
| Sponza | 1,650 | 1,428 | 1,378 | 1,455 | 2,715 | 1,922 | 1,666 |
| Bistro | 4,677 | 3,521 | 3,714 | 3,840 | 7,446 | 5,300 | 5,761 |
| 64 Sponzas, from inside | 1,841 | 2,165 | 1,595 | 1,712 | 2,946 | 2,565 | 2,463 |
| 1,000 objects | 925 | 772 | 770 | 854 | 1,733 | 995 | 1,225 |
| 10,000 objects | 1,147 | 2,095 | 911 | 1,347 | 1,932 | 1,455 | 1,882 |
| 100,000 objects | 1,851 | 7,085 | 1,676 | 2,063 | 2,275 | 1,857 | 2,823 |
| 10 lights | 1,583 | 1,219 | 1,341 | 1,331 | 2,609 | 1,932 | 1,508 |
| 100 lights | 1,586 | 1,321 | 1,313 | 1,296 | 2,639 | 1,890 | 1,536 |
| 1,000 lights | 1,560 | 1,327* | 1,319 | 1,387 | 2,622 | 1,898 | 1,500 |
| 100 characters | 960 | 640 | 801 | 824 | 2,259 | 1,082 | 1,207 |
| 1,000 characters | 1,444 | 1,297 | 1,413 | 1,062 | 3,307 | 1,886 | 2,609 |

**From the start to the first full frame, s. For Godot without the time to prepare its meshes, which its editor does only once**

| Scene | RASM | Filament | Godot | Bevy | RASM in Chrome | three.js | Babylon.js |
|---|---|---|---|---|---|---|---|
| FlightHelmet | 0.2 | 0.6 | 1.0 | 0.3 | 2.2 | 0.4 | 1.7 |
| Sponza | 0.3 | 0.6 | 1.1 | 0.4 | 3.2 | 0.4 | 1.6 |
| Bistro | 1.1 | 2.6 | 3.7 | 0.8 | 11.3 | 1.0 | 3.4 |
| 64 Sponzas, from inside | 0.3 | 0.6 | 1.1 | 0.5 | 3.2 | 0.6 | 1.7 |
| 1,000 objects | 0.1 | 0.3 | 0.5 | 0.3 | 1.3 | 0.3 | 1.6 |
| 10,000 objects | 0.1 | 0.3 | 0.5 | 0.4 | 1.3 | 0.4 | 1.8 |
| 100,000 objects | 0.2 | 0.5 | 0.7 | 1.1 | 1.8 | 1.0 | 4.4 |
| 10 lights | 0.3 | 0.6 | 1.1 | 0.4 | 3.1 | 0.4 | 1.6 |
| 100 lights | 0.3 | 0.6 | 1.1 | 0.4 | 3.1 | 0.4 | 1.6 |
| 1,000 lights | 0.3 | 0.6* | 1.1 | 0.4 | 3.1 | 0.4 | 2.9 |
| 100 characters | 0.1 | 0.3 | 0.5 | 0.3 | 1.2 | 0.3 | 1.7 |
| 1,000 characters | 0.1 | 0.3 | 1.3 | 0.3 | 1.2 | 0.7 | 2.8 |

**Without simpler meshes far away, ms a frame.** RASM and Godot draw a mesh with fewer triangles when it is small on the screen (LODs). The other engines draw every triangle.

| Scene | RASM | RASM without LODs | Godot | Godot without LODs |
|---|---|---|---|---|
| FlightHelmet | 0.53 | 0.61 | 0.69 | 0.70 |
| Sponza | 1.36 | 1.38 | 2.58 | 2.57 |
| Bistro | 5.65 | 5.97 | 5.63 | 6.05 |
| 64 Sponzas, from inside | 2.01 | 2.15 | 4.62 | 6.55 |
| 1,000 objects | 1.12 | 1.18 | 1.16 | 1.53 |
| 10,000 objects | 2.27 | 3.80 | 2.12 | 4.97 |
| 100,000 objects | 6.89 | 23.46 | 11.62 | 25.45 |
| 100 characters | 0.80 | 1.48 | 1.28 | 1.52 |
| 1,000 characters | 2.62 | 7.73 | 13.71 | 13.85 |

**Autzen, 10.65 million points**

| | Frame, ms | Memory, MiB | First full frame, s |
|---|---|---|---|
| RASM, every point | 3.43 | 1,241 | 0.7 |
| RASM, its own level of detail | 2.00 | 1,244 | 0.7 |
| RASM in Chrome, every point | 7.78 | 2,308 | 6.2 |
| Potree 1.8.2 (WebGL, in Chrome) | 4.27 | 2,779 | 6.5 |

**Vulkan, ms a frame.** On a Mac Vulkan runs through a layer on Metal, not the same one for each engine, so this measures the layer too.

| Scene | RASM, Metal | Vulkan (KosmicKrisp) | Filament, Metal | Vulkan (MoltenVK) | Godot, Metal | Vulkan (MoltenVK) |
|---|---|---|---|---|---|---|
| Sponza | 1.36 | 4.85 | 1.07 | 1.13 | 2.58 | 2.52 |
| Bistro | 5.65 | 11.29 | 5.88 | 5.98 | 5.63 | 5.67 |

**First download of a web page, MB, without the scene (brotli)**

| | MB |
|---|---|
| RASM in Chrome | 4.4 |
| three.js | 0.7 |
| Babylon.js | 1.6 |
| Potree | 0.9 |

<!-- end of tables -->

## What the numbers say

**RASM is the fastest in 7 of the 12 scenes** that several engines draw: FlightHelmet, 64 halls, 1,000 and 100,000 objects, 1,000 lights, and both scenes of characters. In Bistro Godot and RASM are level (5.63 and 5.65 ms). In the other four, one to three engines are faster.

The first run (2026-12-29) had RASM as the fastest in 5. It showed where RASM was slow, and [the fixes](https://github.com/adel-elmala/rasm/pull/240) make its frames 1 to 14 % shorter in 11 of the scenes. 1,000 lights and the scan take as long as before. The other engines are the same versions as in that run.

- **Where RASM wins:** very many objects, objects hidden behind others, many lights and animated characters. With 100,000 objects RASM takes 7 ms a frame, Godot 12, Bevy 19 and Filament 36.
- **What wins there:** in four of the seven scenes, its simpler meshes far away. Without them three.js is faster than RASM in FlightHelmet (0.55 ms against 0.61), Bevy with 100,000 objects (18.7 against 23.5) and with 1,000 characters (7.2 against 7.7), and Filament with 100 characters (1.28 against 1.48). The 64 halls RASM wins without them too.
- **Where it loses:** Sponza, mostly because of its shadow maps, the same hall with 10 or 100 lights, by a little, and 10,000 objects, where Godot is faster.
- **The CPU:** RASM's threads together work the least of the native engines in every scene. Its main thread does not: see [the weak spots](#other-weak-spots).
- **In Chrome:** a RASM frame takes 1.4 to 2.0 times as long as on Metal, and 2.3 times for the scan. It is faster than three.js and Babylon.js in the 64 halls, with 10,000 objects or more, and with characters. three.js is faster in the other seven scenes, and Babylon.js in four of those.

### Each scene RASM loses, and why

`why.py` measures these again, with one thing changed at a time. Its numbers are in [results/why.json](results/why.json).

| Scene | Faster | RASM | Why |
|---|---|---|---|
| Sponza | three.js 1.06, Filament 1.07 | 1.36 | **Shadow maps**, for most of it: they add 0.62 ms in RASM and 0.39 in the other two. Without them it is 0.74, 0.67 and 0.69 ([P60](https://github.com/adel-elmala/rasm/blob/main/docs/code_review.md)) |
| Bistro | Godot 5.63 | 5.65 | Level, but for two costs that Godot has less of. **Cut-out materials**, mostly leaves: with every material opaque RASM takes 4.30 ms, Godot 4.63 and Filament 5.43. Two thirds of what they cost RASM is in the shadow maps. And **the shadow maps** themselves: they add 1.3 ms in Godot and 3.3 in RASM, and we can explain only part of that ([P60](https://github.com/adel-elmala/rasm/blob/main/docs/code_review.md)) |
| 10,000 objects | Godot 2.12 | 2.27 | Most likely, **Godot simplifies small objects more**: simpler meshes save it 2.9 ms and RASM 1.5. If RASM may be wrong by 2 pixels in place of 1, it takes 1.92 ms ([P69](https://github.com/adel-elmala/rasm/blob/main/docs/code_review.md)) |
| 10 and 100 lights | Filament 0.74 and 1.00. With 10 also three.js 0.77, and Babylon.js by less than 0.01 | 0.78 and 1.04 | Against Filament and Babylon.js **not the lights**: without any, RASM takes 0.74 ms, they 0.68, and three.js 0.74. RASM now leaves out the passes that have nothing to do, which was a part of it. The rest is not explained ([P67](https://github.com/adel-elmala/rasm/blob/main/docs/code_review.md)) |
| Autzen, in Chrome | Potree 4.27 | 7.78 | WebGPU draws a point as one pixel only, and has no 64-bit atomics. RASM uses two compute passes for what Potree gets from WebGL ([P57](https://github.com/adel-elmala/rasm/blob/main/docs/code_review.md)) |

### Other weak spots

- **Memory:** RASM holds the most of the native engines in 9 of the 12 scenes. Its geometry pools have a fixed size, about 257 MiB by default and 1.4 GiB in Bistro. That is a large part of the gap, but not all of it ([P68](https://github.com/adel-elmala/rasm/blob/main/docs/code_review.md)). With 100,000 objects it holds 1,851 MiB, Godot 1,676 and Filament 7,085. In Bistro RASM's number is rough: the same build held 4,700 to 5,600 MiB at most in different runs.
- **The main thread:** 2.3 ms a frame in Bistro, against 0.7 in Filament, which works on other threads. Metal has no draw call that reads its count from the GPU, so RASM issues every draw that a frame might need ([P66](https://github.com/adel-elmala/rasm/blob/main/docs/code_review.md)). The GPU is the slower side there, so the frame does not get longer.
- **Vulkan on a Mac:** a frame takes 3.6 times as long as on Metal in Sponza, and 2.0 times in Bistro. RASM starts only on the KosmicKrisp driver. In a separate run Filament was slow on that driver too, 4.0 ms in Sponza ([P65](https://github.com/adel-elmala/rasm/blob/main/docs/code_review.md)). On a Mac, use Metal.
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
