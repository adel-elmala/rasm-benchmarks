// One frame as a .gputrace for Xcode (--capture <file>, with MTL_CAPTURE_ENABLED=1 in the environment).
#pragma once
#include <cstdio>
#include <objc/message.h>
#include <objc/runtime.h>

extern "C" id MTLCreateSystemDefaultDevice(void);

namespace capture
{
    template <typename R, typename... A> R send(id object, const char* name, A... args) { return reinterpret_cast<R (*)(id, SEL, A...)>(objc_msgSend)(object, sel_registerName(name), args...); }

    inline id manager() { return send<id>(reinterpret_cast<id>(objc_getClass("MTLCaptureManager")), "sharedCaptureManager"); }

    // Xcode 27 crashes when it opens a frame that holds a Metal 4 compute pipeline descriptor, so while a frame is to be captured
    // the compute pipelines are made by the device, the way of Metal 3, from the same function. Call before the engine starts.
    inline id newComputePipeline(id /*compiler*/, SEL, id descriptor, id /*options*/, id* error)
    {
        const id function = send<id>(descriptor, "computeFunctionDescriptor");
        const id made = send<id>(send<id>(function, "library"), "newFunctionWithName:", send<id>(function, "name"));
        return send<id>(MTLCreateSystemDefaultDevice(), "newComputePipelineStateWithFunction:error:", made, error);
    }
    // The replay loses the functions of a library that the Metal 4 compiler made.
    inline id newLibrary(id /*compiler*/, SEL, id descriptor, id* error)
    {
        return send<id>(MTLCreateSystemDefaultDevice(), "newLibraryWithSource:options:error:", send<id>(descriptor, "source"), send<id>(descriptor, "options"), error);
    }
    inline void replace(id object, const char* name, IMP with)
    {
        Method method = class_getInstanceMethod(object_getClass(object), sel_registerName(name));
        std::printf("Metal 3 instead of %s: %s\n", name, method ? "yes" : "NO");
        if (method) method_setImplementation(method, with);
    }
    inline void prepare()
    {
        const id descriptor = send<id>(reinterpret_cast<id>(objc_getClass("MTL4CompilerDescriptor")), "new");
        const id compiler = send<id>(MTLCreateSystemDefaultDevice(), "newCompilerWithDescriptor:error:", descriptor, static_cast<id*>(nullptr));
        replace(compiler, "newComputePipelineStateWithDescriptor:compilerTaskOptions:error:", reinterpret_cast<IMP>(newComputePipeline));
        replace(compiler, "newLibraryWithDescriptor:error:", reinterpret_cast<IMP>(newLibrary));
    }

    inline void begin(const char* path)
    {
        const id text = send<id>(reinterpret_cast<id>(objc_getClass("NSString")), "stringWithUTF8String:", path);
        const id url = send<id>(reinterpret_cast<id>(objc_getClass("NSURL")), "fileURLWithPath:", text);
        const id descriptor = send<id>(reinterpret_cast<id>(objc_getClass("MTLCaptureDescriptor")), "new");
        send<void>(descriptor, "setCaptureObject:", MTLCreateSystemDefaultDevice());
        send<void>(descriptor, "setDestination:", 2l);  // a GPU trace document
        send<void>(descriptor, "setOutputURL:", url);
        id error = nullptr;
        if (!send<bool>(manager(), "startCaptureWithDescriptor:error:", descriptor, &error))
            std::printf("no capture: %s\n", error ? send<const char*>(send<id>(error, "localizedDescription"), "UTF8String") : "?");
    }

    inline void end() { send<void>(manager(), "stopCapture"); }
}
