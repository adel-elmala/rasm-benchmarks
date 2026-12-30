#!/bin/bash
# Builds RASM at the commit below, or at RASM_COMMIT, and every program: ./build.sh
# Needs VCPKG_ROOT, cargo, and EMSDK (the folder of Emscripten 7, for RASM in Chrome). fetch.py and make_scenes.py run first.
set -e
cd "$(dirname "$0")"
commit=${RASM_COMMIT:-a011472eefbf834972efaf784b5fa74772a9cb90}
root=$PWD; source=$root/engines/rasm-source
if [ ! -d "$source" ]; then git clone --quiet https://github.com/adel-elmala/rasm.git "$source"; fi
git -C "$source" fetch --quiet origin
git -C "$source" checkout --quiet "$commit"

# RASM as its release is built, with WebGPU for the shaders of its page. Tracy, a profiler, stays out.
cd "$source"
cmake --preset macOS-release -DRASM_METAL=ON -DRASM_WEBGPU=ON -DRASM_TRACY=OFF -DRASM_BUILD_TESTS=OFF -DCMAKE_INSTALL_PREFIX="$root/engines/rasm"
cmake --build --preset macOS-release
cmake --install build/macOS-release
cd "$root"
cmake -S programs -B build -G Ninja -DCMAKE_BUILD_TYPE=Release -DCMAKE_PREFIX_PATH="$source/build/macOS-release/vcpkg_installed/arm64-osx"
cmake --build build
(cd programs/bevy && RUSTUP_HOME="$root/engines/rust" cargo build --release)   # the Rust of its rust-toolchain.toml, kept in engines/

if [ -n "$EMSDK" ]; then
    source "$EMSDK/emsdk_env.sh"
    (cd "$source" && cmake --preset web && cmake --build --preset web --target rasm)
    programs/rasm-web/build.sh "$source"
fi
