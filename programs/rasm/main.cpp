// The scene in RASM: rasm_bench <root> <scene.json> <out folder> [--no-lods] [--no-occlusion] [--no-timers] [--vulkan | --webgpu] [--shaders <folder>]
#include "../common.h"
#if !defined(__EMSCRIPTEN__)
#include "../anisotropy.h"
#include "../capture.h"
#endif
#include "rasm/rasm.h"
#include "rasm/assetLoader.h"
#include "rasm/copcFile.h"

#include <atomic>
#include <cstring>
#include <map>
#include <thread>
#include <glm/gtc/quaternion.hpp>

// Degrees that turn RASM's environment to where three.js has it.
constexpr float ENVIRONMENT_TURN = 270.0f;

// A COPC scan's points, a chunk per 65,536 of a node's, each an entity of its own at the node's middle.
static uint64_t loadScan(rasm::Engine& engine, rasm::SceneHandle scene, const std::string& path, const SceneFile& s, float density)
{
    rasm::CopcFile file;
    std::string error;
    if (!file.open(path, error)) { std::fprintf(stderr, "[error] %s\n", error.c_str()); std::exit(1); }
    const glm::dvec3 center(s.json["center"][0], s.json["center"][1], s.json["center"][2]);
    struct Chunk { rasm::MeshBuild build; glm::dvec3 origin; };
    std::vector<std::vector<Chunk>> chunks(file.getNodes().size());
    std::atomic<uint32_t> next = 0;
    const auto work = [&]
    {
        for (uint32_t n = next++; n < chunks.size(); n = next++)
        {
            rasm::PointCloudData data;
            if (file.getNodes()[n].pointCount == 0 || !file.readNode(n, rasm::PointCloudScalar::INTENSITY, data) || data.positions.empty()) continue;
            const glm::dvec3 middle = (data.boundsMin + data.boundsMax) * 0.5;
            std::vector<glm::vec3> positions;
            for (const glm::dvec3& p : data.positions) positions.emplace_back(glm::vec3(p.x - middle.x, p.z - middle.z, middle.y - p.y));
            for (size_t first = 0; first < positions.size(); first += rasm::MAX_POINT_CHUNK_POINTS)
                chunks[n].push_back({rasm::buildPointCloudChunk({.positions = positions.data() + first, .colors = data.colors.data() + first,
                                                                 .count = static_cast<uint32_t>(std::min<size_t>(positions.size() - first, rasm::MAX_POINT_CHUNK_POINTS))}),
                                     glm::dvec3(middle.x - center.x, middle.z - center.z, center.y - middle.y)});
        }
    };
#if defined(__EMSCRIPTEN__)
    work();   // a page's program has one thread
#else
    std::vector<std::thread> threads;
    for (uint32_t i = 0; i < std::thread::hardware_concurrency(); ++i) threads.emplace_back(work);
    for (std::thread& thread : threads) thread.join();
#endif
    const rasm::MaterialHandle material = engine.createMaterial(rasm::MaterialType::POINTS);
    rasm::Material style = engine.getMaterial(material);
    style.points.size = s.json["pointSize"]; style.points.sizeUnit = rasm::VectorUnit::PIXELS; style.points.shape = rasm::PointShape::SQUARE;
    style.points.colorMode = rasm::PointColorMode::COLOR; style.points.density = density;
    engine.updateMaterial(material, style);
    uint32_t count = 0;
    for (std::vector<Chunk>& node : chunks)
        for (Chunk& chunk : node)
        {
            engine.addEntityToScene(scene, engine.createEntity("chunk", engine.createMesh(std::move(chunk.build)), material, rasm::Transform{chunk.origin}));
            ++count;
        }
    std::printf("%llu points in %u chunks\n", static_cast<unsigned long long>(file.getInfo().pointCount), count);
    return file.getInfo().pointCount;
}

int main(int argc, char** argv)
{
    if (argc < 4) return 2;
#if !defined(__EMSCRIPTEN__)
    anisotropy::readArgument(argc, argv);
    for (int i = 4; i < argc; ++i)
        if (std::strcmp(argv[i], "--capture") == 0) capture::prepare();
#endif
    const std::string root = argv[1], out = argv[3];
    const SceneFile s = readSceneFile(argv[2]);
    bool lods = true, occlusion = true, timers = true, vulkan = false, webgpu = false;
    float density = 0.0f;
    float turn = ENVIRONMENT_TURN;
    std::string shaders = RASM_SHADERS;
    for (int i = 4; i < argc; ++i)
    {
        lods = lods && std::strcmp(argv[i], "--no-lods") != 0;
        occlusion = occlusion && std::strcmp(argv[i], "--no-occlusion") != 0;
        if (std::strcmp(argv[i], "--turn") == 0 && i + 1 < argc) turn = std::strtof(argv[i + 1], nullptr);
        timers = timers && std::strcmp(argv[i], "--no-timers") != 0;
        vulkan = vulkan || std::strcmp(argv[i], "--vulkan") == 0;
        webgpu = webgpu || std::strcmp(argv[i], "--webgpu") == 0;   // through Dawn without a browser; needs a RASM built with RASM_WEBGPU
        if (std::strcmp(argv[i], "--density") == 0 && i + 1 < argc) density = std::strtof(argv[i + 1], nullptr);
        if (std::strcmp(argv[i], "--shaders") == 0 && i + 1 < argc) shaders = argv[i + 1];
    }
    rasm::EngineConfig config = {.appName = "rasm_bench", .windowWidth = static_cast<int>(s.width), .windowHeight = static_cast<int>(s.height), .preferredBackend = vulkan ? rasm::Backend::VULKAN : (webgpu ? rasm::Backend::WEBGPU : rasm::Backend::METAL),
                                 .assetRoot = root, .shaderDir = shaders};
    config.platform = rasm::PlatformType::HEADLESS;
#if defined(__EMSCRIPTEN__)
    config.preferredBackend = rasm::Backend::WEBGPU;
    config.shaderPack = "/shaders.wgsl.rpak"; config.shaderPackOnly = true;
#endif
    config.meshLods = lods;
    for (int i = 4; i + 1 < argc; ++i) if (std::strcmp(argv[i], "--lod-error") == 0) config.lodErrorPixels = std::strtof(argv[i + 1], nullptr);
    config.occlusionCulling = occlusion;
    config.cacheDir = root + "/results/rasm-cache";   // kept between runs, as an application's
    if (s.json.contains("rasmPools"))
    {
        const auto& pools = s.json["rasmPools"];
        config.geometryPoolVertices = pools["vertices"]; config.geometryPoolIndices = pools["indices"];
        config.geometryPoolMeshlets = pools["meshlets"]; config.geometryPoolMeshletData = pools["meshletData"];
    }
    config.maxInstances = s.json.value("rasmInstances", config.maxInstances);   // its tables have a fixed size
    // 12 B a point with its color, and a chunk's header.
    if (s.json.contains("points")) config.geometryPoolPoints = 20u << 20;
    rasm::Engine engine(config);
    if (!engine.running()) return 1;

    const rasm::SceneHandle scene = engine.createScene();
    // A scene of copies names the model once and where its copies go: an entity per copy. The other two load a glTF file with a node per copy.
    const bool points = s.json.contains("points");
    const rasm::MeshHandle mesh = s.json.contains("places") || points ? rasm::MeshHandle{} : engine.loadGLTF(s.json.value("copiedModel", s.model));
    const rasm::Transform identity{glm::vec3(0.0f), glm::quat(1.0f, 0.0f, 0.0f, 0.0f), glm::vec3(1.0f)};
    std::vector<rasm::EntityHandle> characters;
    if (points) (void)loadScan(engine, scene, root + "/" + std::string(s.json["points"]), s, density);
    else if (s.json.contains("places"))
    {
        // One entity per object, of a mesh per shape and material: [mesh, position, rotation].
        const std::string folder = s.json["places"];
        std::vector<rasm::MeshHandle> meshes;
        std::ifstream file(root + "/" + folder + "/places.json");
        for (const auto& place : nlohmann::json::parse(file))
        {
            const size_t shape = place[0];
            while (meshes.size() <= shape) meshes.push_back(engine.loadGLTF(folder + "/mesh" + std::to_string(meshes.size()) + ".gltf"));
            engine.addEntityToScene(scene, engine.createEntity("object", meshes[shape], {}, rasm::Transform{glm::vec3(place[1], place[2], place[3]), glm::quat(place[7], place[4], place[5], place[6]), identity.scale}));
        }
    }
    else if (s.json.contains("characters")) for (const auto& place : s.json["characters"])
    {
        characters.push_back(engine.createEntity("character", mesh, {}, rasm::Transform{readVec3(place), identity.rotation, identity.scale}));
        engine.addEntityToScene(scene, characters.back());
        engine.playAnimation(characters.back(), {.clipTime = getPoseOffset(characters.size() - 1)});
    }
    else if (!s.json.contains("copies")) engine.addEntityToScene(scene, engine.createEntity("model", mesh, {}, identity));
    else for (const auto& place : s.json["copies"])
        engine.addEntityToScene(scene, engine.createEntity("model", mesh, {}, rasm::Transform{readVec3(place), identity.rotation, identity.scale}));
    if (!points) engine.setSceneEnvironment(scene, rasm::SceneEnvironment{.environment = engine.loadEnvironment(s.environment), .intensity = s.environmentIntensity, .rotation = glm::radians(turn)});
    const rasm::LightHandle sun = engine.createLight(rasm::LightType::DIRECTIONAL, s.sunColor, glm::vec3(0.0f), s.sunDirection, s.sunIntensity, 0.0f);
    engine.addLightToScene(scene, sun);
    if (s.json.contains("lights")) for (const auto& l : s.json["lights"])
        engine.addLightToScene(scene, engine.createLight(rasm::LightType::POINT, readVec3(l["color"]), readVec3(l["position"]), glm::vec3(0.0f, -1.0f, 0.0f), l["intensity"], l["range"]));
    const rasm::CameraHandle camera = engine.createCamera(rasm::CameraProjection{.type = rasm::CameraProjection::Type::PERSPECTIVE,
        .perspective{.fovY = s.fovY, .aspect = static_cast<float>(s.width) / static_cast<float>(s.height), .nearZ = s.nearZ}}, identity);
    engine.addCameraToScene(scene, camera);

    // The passes of Engine::render without its bloom: shadows, the scene, tone mapping (AgX).
    rasm::RenderGraph graph = engine.createRenderGraph();
    const rasm::RenderTargetHandle target = graph.createRenderTarget({.name = "scene", .swapchainScale = 1.0f, .colorFormats = {rasm::SCENE_COLOR_FORMAT}, .depthFormat = rasm::Format::D32_SFLOAT});
    rasm::SceneShadow shadow;
    if (s.cascades > 0) shadow = engine.addShadowPasses(graph, scene, camera, rasm::ShadowDesc{.light = sun, .cascadeCount = s.cascades, .size = s.shadowSize, .distance = s.shadowDistance});
    if (!engine.addScenePasses(graph, scene, camera, target, &shadow, s.cascades > 0 ? 1 : 0) || !engine.addToneMapPass(graph, target, camera)) return 1;
    graph.compile();
    engine.waitForLoads();

    const auto drawFrame = [&](float t, double seconds = 0.0)
    {
        if (!characters.empty()) engine.setAnimationTime(seconds);
        const Key key = getCamera(s, t);
        engine.setCameraTransform(camera, rasm::Transform{key.eye, glm::quatLookAt(glm::normalize(key.target - key.eye), glm::vec3(0.0f, 1.0f, 0.0f)), glm::vec3(1.0f)});
        engine.running();
        graph.execute(camera);
    };

    const char* backends[] = {"Vulkan", "D3D12", "Metal 4", "WebGPU"};
    Results results{.engine = "RASM", .version = std::string(RASM_BENCH_VERSION " (") + backends[static_cast<int>(config.preferredBackend)] + ")", .note = std::string(lods ? "" : "no LODs ") + (occlusion ? "" : "no occlusion culling ") + (timers ? "" : "no timers")};
    // Waits for the GPU to finish what was submitted, as the other programs do where a clock starts or stops.
    rasm::RenderContext& context = engine.getRenderContext();
    const rasm::FenceHandle done = context.createFence("benchmark");
    uint64_t doneValue = 0;
    const auto drain = [&]
    {
        context.submit(rasm::SubmitInfo{.signal = {done, ++doneValue}});
        context.waitForFence(done, doneValue);
    };
    drawFrame(0.0f);
    drain();
    results.loadMs = sinceStartMs();
    for (uint32_t i = 0; i < s.warmup; ++i) { drawFrame(0.0f); if (timers) (void)engine.getFrameStats(); }
    std::map<std::string, float> passes;
    drain();
    double wall = nowMs(), cpu = processCpuMs(), thread = threadCpuMs();
    for (uint32_t i = 0; i < s.frames; ++i)
    {
        drawFrame(static_cast<float>(i) / static_cast<float>(s.frames - 1), i / 60.0);
        if (!timers) continue;
        const rasm::FrameStats& stats = engine.getFrameStats();
        results.gpuMs.push_back(stats.gpuFrameMs);
        for (uint32_t k = 0; k < stats.gpuTimerCount; ++k) passes[stats.gpuTimers[k].name] += stats.gpuTimers[k].milliseconds / static_cast<float>(s.frames);
        if (i == s.frames / 2 || i + 1 == s.frames)
        {
            std::printf("frame %u: draws %u of %u, triangles %llu of %llu, draws per LOD", i, stats.drawsVisible, stats.draws, static_cast<unsigned long long>(stats.trianglesVisible), static_cast<unsigned long long>(stats.triangles));
            for (const uint32_t n : stats.drawsPerLod) std::printf(" %u", n);
            std::printf("\n");
        }
    }
    drain();
    results.wallMs = nowMs() - wall; results.processCpu = processCpuMs() - cpu; results.threadCpu = threadCpuMs() - thread;
    results.frames = s.frames;
    results.write(out + "/result.json");
    for (const auto& [name, ms] : passes) std::printf("pass %-34s %6.3f ms\n", name.c_str(), static_cast<double>(ms));

#if !defined(__EMSCRIPTEN__)
    for (int i = 4; i + 1 < argc; ++i)
        if (std::strcmp(argv[i], "--capture") == 0)
        {
            for (int k = 0; k < 10; ++k) drawFrame(0.5f);
            capture::begin(argv[i + 1]);
            drawFrame(0.5f);
            capture::end();
        }
#endif
    for (size_t p = 0; p < s.pictures.size(); ++p)
    {
        for (int i = 0; i < 10; ++i) drawFrame(s.pictures[p]);
        const rasm::ReadbackHandle readback = engine.readFrame();
        for (int i = 0; i < 4; ++i) drawFrame(s.pictures[p]);
        rasm::ReadbackImage image;
        if (!engine.takeReadback(readback, image) || !rasm::writePng(out + "/picture" + std::to_string(p) + ".png", image)) return 1;
    }
    return 0;
}
