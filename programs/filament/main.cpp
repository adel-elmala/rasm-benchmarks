// The scene in Filament: filament_bench <root> <scene.json> <out folder> [--ubershader]
#include "../common.h"
#include "../anisotropy.h"

#include <backend/PixelBufferDescriptor.h>
#include <filament-iblprefilter/IBLPrefilterContext.h>
#include <filament/Camera.h>
#include <filament/ColorGrading.h>
#include <filament/Engine.h>
#include <filament/IndirectLight.h>
#include <filament/LightManager.h>
#include <filament/Renderer.h>
#include <filament/Scene.h>
#include <filament/Skybox.h>
#include <filament/SwapChain.h>
#include <filament/Texture.h>
#include <filament/ToneMapper.h>
#include <filament/TransformManager.h>
#include <filament/View.h>
#include <filament/Viewport.h>
#include <gltfio/AssetLoader.h>
#include <gltfio/Animator.h>
#include <gltfio/FilamentAsset.h>
#include <gltfio/FilamentInstance.h>
#include <gltfio/MaterialProvider.h>
#include <gltfio/ResourceLoader.h>
#include <gltfio/TextureProvider.h>
#include <gltfio/materials/uberarchive.h>
#include <utils/EntityManager.h>
#include <utils/NameComponentManager.h>

#define STB_IMAGE_IMPLEMENTATION
#define STB_IMAGE_STATIC
#include <stb_image.h>
#define STB_IMAGE_WRITE_IMPLEMENTATION
#define STB_IMAGE_WRITE_STATIC
#include <stb_image_write.h>

#include <algorithm>
#include <cstring>
#include <map>

using namespace filament;
using namespace filament::math;

// Degrees that turn Filament's environment to where three.js has it. A sky turns with the light.
constexpr float ENVIRONMENT_TURN = 90.0f;

int main(int argc, char** argv)
{
    if (argc < 4) return 2;
    anisotropy::readArgument(argc, argv);
    const std::string root = argv[1], out = argv[3];
    const SceneFile s = readSceneFile(argv[2]);
    bool uber = false;
    float turn = ENVIRONMENT_TURN;
    for (int i = 4; i < argc; ++i)
    {
        uber = uber || std::strcmp(argv[i], "--ubershader") == 0;
        if (std::strcmp(argv[i], "--turn") == 0 && i + 1 < argc) turn = std::strtof(argv[i + 1], nullptr);
    }

    bool vulkan = false, instancing = true;
    for (int i = 4; i < argc; ++i) instancing &= std::string(argv[i]) != "--no-instancing";
    for (int i = 4; i < argc; ++i) vulkan |= std::string(argv[i]) == "--vulkan";
    Engine* engine = Engine::create(vulkan ? Engine::Backend::VULKAN : Engine::Backend::METAL);
    if (!engine) return 1;
    if (instancing) engine->setAutomaticInstancingEnabled(true);    // equal objects in one draw; off by default
    SwapChain* swapChain = engine->createSwapChain(s.width, s.height, SwapChain::CONFIG_READABLE);
    Renderer* renderer = engine->createRenderer();
    renderer->setDisplayInfo({.refreshRate = 0.0f});    // offscreen: no pacing for a display
    Scene* scene = engine->createScene();
    View* view = engine->createView();

    // The model. JIT materials have only what each glTF material needs; the ubershader is Filament's small-binary choice.
    gltfio::MaterialProvider* materials = uber ? gltfio::createUbershaderProvider(engine, UBERARCHIVE_DEFAULT_DATA, UBERARCHIVE_DEFAULT_SIZE) : gltfio::createJitShaderProvider(engine, true);
    auto* names = new utils::NameComponentManager(utils::EntityManager::get());
    gltfio::AssetLoader* loader = gltfio::AssetLoader::create({engine, materials, names});
    const std::string modelPath = root + "/" + s.model;
    std::ifstream file(modelPath, std::ios::binary);
    const std::vector<char> bytes((std::istreambuf_iterator<char>(file)), std::istreambuf_iterator<char>());
    std::vector<gltfio::FilamentInstance*> characters(s.json.contains("characters") ? s.json["characters"].size() : 0);
    gltfio::FilamentAsset* asset = characters.empty() ? loader->createAsset(reinterpret_cast<const uint8_t*>(bytes.data()), static_cast<uint32_t>(bytes.size()))
        : loader->createInstancedAsset(reinterpret_cast<const uint8_t*>(bytes.data()), static_cast<uint32_t>(bytes.size()), characters.data(), characters.size());
    if (!asset) { std::fprintf(stderr, "cannot load %s\n", modelPath.c_str()); return 1; }
    gltfio::ResourceLoader resources({engine, modelPath.c_str(), true});
    gltfio::TextureProvider* images = gltfio::createStbProvider(engine);
    resources.addTextureProvider("image/png", images);
    resources.addTextureProvider("image/jpeg", images);
    if (!resources.loadResources(asset)) return 1;
    scene->addEntities(asset->getEntities(), asset->getEntityCount());
    for (size_t i = 0; i < characters.size(); ++i)
    {
        const glm::vec3 at = readVec3(s.json["characters"][i]);
        TransformManager& transforms = engine->getTransformManager();
        transforms.setTransform(transforms.getInstance(characters[i]->getRoot()), mat4f::translation(float3{at.x, at.y, at.z}));
    }

    // The environment: the light and the sky from the same HDR image, prefiltered on the GPU by Filament's own helper.
    int w = 0, h = 0, n = 0;
    float* pixels = stbi_loadf((root + "/" + s.environment).c_str(), &w, &h, &n, 3);
    if (!pixels) return 1;
    Texture* equirect = Texture::Builder().width(static_cast<uint32_t>(w)).height(static_cast<uint32_t>(h)).levels(0xff).format(Texture::InternalFormat::R11F_G11F_B10F)
                            .sampler(Texture::Sampler::SAMPLER_2D).usage(Texture::Usage::DEFAULT | Texture::Usage::GEN_MIPMAPPABLE).build(*engine);
    equirect->setImage(*engine, 0, Texture::PixelBufferDescriptor(pixels, static_cast<size_t>(w) * static_cast<size_t>(h) * 12, Texture::Format::RGB, Texture::Type::FLOAT, [](void* p, size_t, void*) { stbi_image_free(p); }));
    IBLPrefilterContext context(*engine);
    Texture* sky = IBLPrefilterContext::EquirectangularToCubemap(context)(equirect);
    Texture* reflections = IBLPrefilterContext::SpecularFilter(context)(sky);
    Texture* irradiance = IBLPrefilterContext::IrradianceFilter(context)(sky);
    IndirectLight* light = IndirectLight::Builder().reflections(reflections).irradiance(irradiance).intensity(s.environmentIntensity).rotation(mat3f::rotation(turn * f::PI / 180.0f, float3{0.0f, 1.0f, 0.0f})).build(*engine);
    scene->setIndirectLight(light);
    scene->setSkybox(Skybox::Builder().environment(sky).intensity(s.environmentIntensity).build(*engine));

    LightManager::ShadowOptions shadows;
    shadows.mapSize = s.shadowSize;
    shadows.shadowCascades = static_cast<uint8_t>(std::max(s.cascades, 1u));
    shadows.shadowFar = s.shadowDistance;
    for (int i = 4; i < argc; ++i) shadows.stable = shadows.stable || std::strcmp(argv[i], "--stable") == 0;  // each map around a sphere, as RASM's
    LightManager::ShadowCascades::computePracticalSplits(shadows.cascadeSplitPositions, shadows.shadowCascades, s.nearZ, s.shadowDistance, 0.7f);
    const utils::Entity sun = utils::EntityManager::get().create();
    // DIRECTIONAL, not SUN: no disc in the reflections. The color is linear, as in the scene file.
    LightManager::Builder(LightManager::Type::DIRECTIONAL).color({s.sunColor.x, s.sunColor.y, s.sunColor.z}).intensity(s.sunIntensity)
        .direction({s.sunDirection.x, s.sunDirection.y, s.sunDirection.z}).castShadows(s.cascades > 0).shadowOptions(shadows).build(*engine, sun);
    scene->addEntity(sun);
    if (s.json.contains("lights")) for (const auto& l : s.json["lights"])
    {
        const glm::vec3 at = readVec3(l["position"]), color = readVec3(l["color"]);
        const utils::Entity light = utils::EntityManager::get().create();
        LightManager::Builder(LightManager::Type::POINT).color({color.x, color.y, color.z}).intensityCandela(l["intensity"]).position({at.x, at.y, at.z}).falloff(l["range"]).build(*engine, light);
        scene->addEntity(light);
    }

    const utils::Entity cameraEntity = utils::EntityManager::get().create();
    Camera* camera = engine->createCamera(cameraEntity);
    camera->setProjection(s.fovY, static_cast<double>(s.width) / s.height, s.nearZ, s.farZ, Camera::Fov::VERTICAL);
    camera->setExposure(1.0f);  // light values reach the tone mapper as they are

    const AgxToneMapper agx;
    ColorGrading* grading = ColorGrading::Builder().toneMapper(&agx).build(*engine);
    view->setScene(scene);
    view->setCamera(camera);
    view->setViewport({0, 0, s.width, s.height});
    view->setColorGrading(grading);
    view->setAntiAliasing(View::AntiAliasing::NONE);
    view->setDithering(View::Dithering::NONE);
    view->setBloomOptions({.enabled = false});
    view->setShadowType(View::ShadowType::PCF);

    std::map<uint32_t, double> gpu;     // by frame id
    uint32_t firstFrame = 0, lastFrame = 0;
    const auto readTimes = [&]
    {
        for (const Renderer::FrameInfo& info : renderer->getFrameInfoHistory(renderer->getMaxFrameHistorySize()))
        {
            if (info.gpuFrameDuration > 0)
                gpu[info.frameId] = static_cast<double>(info.gpuFrameDuration) * 1e-6;
            lastFrame = std::max(lastFrame, info.frameId);
        }
    };
    uint32_t skipped = 0;
    const auto drawFrame = [&](float t, double seconds = 0.0)
    {
        for (size_t i = 0; i < characters.size(); ++i)
        {
            gltfio::Animator* animator = characters[i]->getAnimator();
            animator->applyAnimation(0, std::fmod(static_cast<float>(seconds) + getPoseOffset(i), animator->getAnimationDuration(0)));
            animator->updateBoneMatrices();
        }
        const Key key = getCamera(s, t);
        camera->lookAt({key.eye.x, key.eye.y, key.eye.z}, {key.target.x, key.target.y, key.target.z}, {0.0, 1.0, 0.0});
        // false suggests to skip the frame, for less latency. Its documentation allows to draw it all the same.
        if (!renderer->beginFrame(swapChain)) ++skipped;
        renderer->render(view);
        renderer->endFrame();
        readTimes();
    };

    Results results{.engine = "Filament", .version = vulkan ? "1.82.0 (Vulkan)" : "1.82.0 (Metal)", .note = uber ? "ubershader" : ""};
    drawFrame(0.0f);
    engine->flushAndWait();
    results.loadMs = sinceStartMs();
    for (uint32_t i = 0; i < s.warmup; ++i) drawFrame(0.0f);
    engine->flushAndWait();
    readTimes();
    firstFrame = lastFrame + 1;
    gpu.clear();
    skipped = 0;
    const double wall = nowMs(), cpu = processCpuMs(), thread = threadCpuMs();
    for (uint32_t i = 0; i < s.frames; ++i) drawFrame(static_cast<float>(i) / static_cast<float>(s.frames - 1), i / 60.0);
    engine->flushAndWait();
    results.wallMs = nowMs() - wall; results.processCpu = processCpuMs() - cpu; results.threadCpu = threadCpuMs() - thread;
    results.frames = s.frames;
    for (int i = 0; i < 8; ++i) drawFrame(1.0f);    // the last frames' times come a few frames later
    for (const auto& [id, ms] : gpu)
        if (id >= firstFrame) results.gpuMs.push_back(ms);
    results.gpuMs.resize(std::min<size_t>(results.gpuMs.size(), s.frames));
    results.note += " beginFrame suggested to skip " + std::to_string(skipped) + " times";
    results.write(out + "/result.json");

    for (size_t p = 0; p < s.pictures.size(); ++p)
    {
        for (int i = 0; i < 10; ++i) drawFrame(s.pictures[p]);
        std::vector<uint8_t> image(static_cast<size_t>(s.width) * s.height * 4);
        renderer->beginFrame(swapChain);
        renderer->render(view);
        renderer->readPixels(0, 0, s.width, s.height, backend::PixelBufferDescriptor(image.data(), image.size(), backend::PixelDataFormat::RGBA, backend::PixelDataType::UBYTE));
        renderer->endFrame();
        engine->flushAndWait();
        for (size_t i = 3; i < image.size(); i += 4) image[i] = 255;
        stbi_write_png((out + "/picture" + std::to_string(p) + ".png").c_str(), static_cast<int>(s.width), static_cast<int>(s.height), 4, image.data(), static_cast<int>(s.width) * 4);
    }
    std::fflush(stdout);
    std::_Exit(0);  // the process ends here; freeing every object is not part of the test
}
