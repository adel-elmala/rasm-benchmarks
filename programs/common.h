#pragma once
// What the native programs share: the scene file, the camera's path and the results file.
#include <chrono>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <ctime>
#include <fstream>
#include <string>
#include <vector>

#include <glm/glm.hpp>
#include <nlohmann/json.hpp>
#include <pthread.h>

struct Key { glm::vec3 eye, target; };

struct SceneFile
{
    nlohmann::json json;
    std::string model, environment;
    uint32_t width, height, warmup, frames, cascades, shadowSize;
    float fovY, nearZ, farZ, sunIntensity, shadowDistance, environmentIntensity;
    glm::vec3 sunDirection, sunColor;
    std::vector<Key> camera;
    std::vector<float> pictures;
};

inline glm::vec3 readVec3(const nlohmann::json& j) { return {j[0].get<float>(), j[1].get<float>(), j[2].get<float>()}; }

inline SceneFile readSceneFile(const std::string& path)
{
    std::ifstream file(path);
    if (!file) { std::fprintf(stderr, "cannot open %s\n", path.c_str()); std::exit(1); }
    const nlohmann::json j = nlohmann::json::parse(file);
    SceneFile s;
    s.json = j;
    s.model = j.value("model", ""); s.environment = j.value("environment", ""); s.environmentIntensity = j.value("environmentIntensity", 0.0f);
    s.width = j["width"]; s.height = j["height"]; s.warmup = j["warmupFrames"]; s.frames = j["frames"];
    s.fovY = j["fovY"]; s.nearZ = j["near"]; s.farZ = j["far"];
    s.sunDirection = {0.0f, -1.0f, 0.0f}; s.sunColor = glm::vec3(1.0f); s.sunIntensity = 0.0f; s.cascades = 0; s.shadowSize = 0; s.shadowDistance = 0.0f;
    if (j.contains("sun"))
    {
        s.sunDirection = glm::normalize(readVec3(j["sun"]["direction"])); s.sunColor = readVec3(j["sun"]["color"]); s.sunIntensity = j["sun"]["intensity"];
        s.cascades = j["shadow"]["cascades"]; s.shadowSize = j["shadow"]["size"]; s.shadowDistance = j["shadow"]["distance"];
    }
    for (const auto& key : j["camera"]) s.camera.push_back({readVec3(key["eye"]), readVec3(key["target"])});
    for (const auto& t : j["pictures"]) s.pictures.push_back(t);
    return s;
}

// Straight lines between the keys, each taking the same share of t's 0 to 1.
inline Key getCamera(const SceneFile& s, float t)
{
    const float at = t * static_cast<float>(s.camera.size() - 1);
    const size_t i = std::min(static_cast<size_t>(at), s.camera.size() - 2);
    const float f = at - static_cast<float>(i);
    return {glm::mix(s.camera[i].eye, s.camera[i + 1].eye, f), glm::mix(s.camera[i].target, s.camera[i + 1].target, f)};
}

// Where in its walk a character starts, in seconds. A frame is 1/60 s, so every engine shows the same poses.
inline float getPoseOffset(size_t character) { return static_cast<float>(character) * 0.137f; }

inline double nowMs() { return std::chrono::duration<double, std::milli>(std::chrono::steady_clock::now().time_since_epoch()).count(); }

// Since the start of the program, engine and all: run.py says when it started it. In a page, since the page was opened.
inline double sinceStartMs()
{
    const char* start = std::getenv("BENCH_START");
    if (!start) return nowMs();     // a page's clock starts at 0
    return std::chrono::duration<double, std::milli>(std::chrono::system_clock::now().time_since_epoch()).count() - std::strtod(start, nullptr);
}

// The CPU time of all of the process's threads, which no engine can hide on another thread.
inline double processCpuMs() { timespec t{}; clock_gettime(CLOCK_PROCESS_CPUTIME_ID, &t); return static_cast<double>(t.tv_sec) * 1e3 + static_cast<double>(t.tv_nsec) * 1e-6; }

// The thread that runs the frames.
inline double threadCpuMs() { timespec t{}; clock_gettime(CLOCK_THREAD_CPUTIME_ID, &t); return static_cast<double>(t.tv_sec) * 1e3 + static_cast<double>(t.tv_nsec) * 1e-6; }

struct Results
{
    std::vector<double> gpuMs;      // per frame, by the engine's own GPU timer
    double wallMs = 0, processCpu = 0, threadCpu = 0, loadMs = 0;
    uint32_t frames = 0;
    std::string engine, version, note;

    void write(const std::string& path) const
    {
        nlohmann::json j = {{"engine", engine}, {"version", version}, {"note", note}, {"frames", frames}, {"gpuMs", gpuMs}, {"wallMsPerFrame", wallMs / frames},
                            {"processCpuMsPerFrame", processCpu / frames}, {"threadCpuMsPerFrame", threadCpu / frames}, {"loadMs", loadMs}};
        std::ofstream(path) << j.dump(1) << "\n";
    }
};
