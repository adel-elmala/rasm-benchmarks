#!/bin/bash
# Builds programs/rasm for a web page into build-web/: programs/rasm-web/build.sh <RASM's source folder>
# There: source <emsdk>/emsdk_env.sh; cmake --preset web; cmake --build --preset web; and a native build with RASM_WEBGPU cooks the shaders.
set -e
cd "$(dirname "$0")/../.."
rasm=$(cd "$1" && pwd); web=$rasm/build/web; packages=$web/vcpkg_installed/wasm32-emscripten
mkdir -p build-web
libraries=("$web/src/librasm.a" "$web/src/librasm_renderer.a")
for name in imgui glm meshoptimizer z tinyobjloader ktx zstd astcenc-none-static laszip spdlog fmt; do libraries+=("$packages/lib/lib$name.a"); done
em++ -std=c++20 -O3 -DNDEBUG -DRASM_SHADERS='"/shaders"' -DRASM_BENCH_VERSION="\"$(git -C "$rasm" rev-parse --short HEAD)\"" -DGLM_FORCE_DEPTH_ZERO_TO_ONE -DRASM_IMGUI -I "$rasm/include" -isystem "$packages/include" programs/rasm/main.cpp "${libraries[@]}" \
    --use-port=emdawnwebgpu -sJSPI=1 -sEXIT_RUNTIME=1 -sALLOW_MEMORY_GROWTH=1 -sMAXIMUM_MEMORY=4GB -sSTACK_SIZE=1MB -sEXPORTED_RUNTIME_METHODS=FS -o build-web/rasm_bench.js
cp "$rasm/build/macOS-release/examples/cooked/shaders.wgsl.rpak" build-web/
ls -l build-web
