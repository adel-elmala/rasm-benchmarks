// Gives every trilinear Metal sampler the same anisotropy, whatever the engine asks for (--anisotropy N), so the engines
// filter their textures alike. It replaces the device's newSamplerStateWithDescriptor:. No engine is changed.
#pragma once
#include <cstdlib>
#include <cstring>
#include <objc/message.h>
#include <objc/runtime.h>

extern "C" id MTLCreateSystemDefaultDevice(void);

namespace anisotropy
{
    inline unsigned long gLevel = 0;
    inline IMP gOriginal = nullptr;

    inline id newSampler(id self, SEL command, id descriptor)
    {
        constexpr unsigned long MIP_FILTER_LINEAR = 2;
        if (reinterpret_cast<unsigned long (*)(id, SEL)>(objc_msgSend)(descriptor, sel_registerName("mipFilter")) == MIP_FILTER_LINEAR)
            reinterpret_cast<void (*)(id, SEL, unsigned long)>(objc_msgSend)(descriptor, sel_registerName("setMaxAnisotropy:"), gLevel);
        return reinterpret_cast<id (*)(id, SEL, id)>(gOriginal)(self, command, descriptor);
    }

    // Call first in main.
    inline void readArgument(int argc, char** argv)
    {
        for (int i = 4; i + 1 < argc; ++i)
            if (std::strcmp(argv[i], "--anisotropy") == 0) gLevel = std::strtoul(argv[i + 1], nullptr, 10);
        if (gLevel == 0) return;
        Method method = class_getInstanceMethod(object_getClass(MTLCreateSystemDefaultDevice()), sel_registerName("newSamplerStateWithDescriptor:"));
        gOriginal = method_setImplementation(method, reinterpret_cast<IMP>(newSampler));
    }
}
