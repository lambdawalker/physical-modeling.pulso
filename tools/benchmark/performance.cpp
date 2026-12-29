// SPDX-License-Identifier: MIT
// Timed, sample-offset playback for the Linux Pulso stereo instruments.
// This host is independent of the frozen single-hit scoring protocol.
#include <travesty/audio_processor.h>
#include <travesty/component.h>
#include <travesty/events.h>
#include <travesty/factory.h>
#include <dlfcn.h>
#include <time.h>
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdio>
#include <stdexcept>
#include <vector>

namespace {
constexpr int frames = 256;
constexpr int rate = 48000;

void require(bool ok, const char* what) {
    if (!ok) throw std::runtime_error(what);
}

struct Point : v3_param_value_queue_cpp {
    v3_param_id id{};
    int offset{};
    double value{};
    Point() : v3_param_value_queue_cpp{} {
        queue.get_param_id = [](void* p) { return (*static_cast<Point**>(p))->id; };
        queue.get_point_count = [](void*) { return int32_t(1); };
        queue.get_point = [](void* p, int32_t, int32_t* pos, double* v) -> v3_result {
            auto& pt = **static_cast<Point**>(p);
            *pos = pt.offset;
            *v = pt.value;
            return V3_OK;
        };
    }
};

struct Event { int frame, note, velocity; };
std::vector<v3_event> notes;
Point input;
Point* point = &input;
v3_param_value_queue_cpp meter{};
auto* target = &meter;

int64_t threadTime() {
    timespec now{};
    require(!clock_gettime(CLOCK_THREAD_CPUTIME_ID, &now), "thread CPU timer");
    return int64_t(now.tv_sec) * 1000000000 + now.tv_nsec;
}

void play(const char* path) {
    // One configuration message, followed by time-ordered MIDI. -1 denotes
    // All Notes Off on channel 1 (the DPF input bus begins at parameter 2).
    int samples, count;
    require(std::scanf("%d %u %lf %d", &samples, &input.id, &input.value, &count) == 4,
            "schedule header");
    require(samples > frames && samples <= rate * 30 && count >= 0 && count <= 5000
            && input.value >= 0 && input.value <= 1, "schedule bounds");
    std::vector<Event> score(count);
    int previous = 0;
    for (auto& e : score) {
        require(std::scanf("%d %d %d", &e.frame, &e.note, &e.velocity) == 3, "MIDI input");
        require(e.frame >= previous && e.frame < samples && e.note >= -1 && e.note <= 127
                && e.velocity >= 0 && e.velocity <= 127, "MIDI event bounds");
        previous = e.frame;
    }

    auto* lib = dlopen(path, RTLD_NOW | RTLD_LOCAL);
    if (!lib) throw std::runtime_error(dlerror());
    auto enter = reinterpret_cast<bool(*)(void*)>(dlsym(lib, "ModuleEntry"));
    auto leave = reinterpret_cast<bool(*)()>(dlsym(lib, "ModuleExit"));
    auto get = reinterpret_cast<v3_plugin_factory_cpp**(*)()>(dlsym(lib, "GetPluginFactory"));
    require(enter && leave && get && enter(lib), "VST3 entry");
    auto factory = get();
    v3_class_info info{};
    require(!(*factory)->v1.get_class_info(factory, 0, &info), "factory");
    v3_component_cpp** component = nullptr;
    require(!(*factory)->v1.create_instance(factory, info.class_id, v3_component_iid,
                                           reinterpret_cast<void**>(&component)), "component");
    require(!(*component)->base.initialize(component, nullptr), "initialize");
    auto& comp = (*component)->comp;
    require(comp.get_bus_count(component, V3_AUDIO, V3_OUTPUT) == 1, "use stereo VST3");
    require(!comp.activate_bus(component, V3_AUDIO, V3_OUTPUT, 0, 1) &&
            !comp.activate_bus(component, V3_EVENT, V3_INPUT, 0, 1), "activate buses");
    v3_audio_processor_cpp** processor = nullptr;
    require(!(*component)->query_interface(component, v3_audio_processor_iid,
                                           reinterpret_cast<void**>(&processor)), "processor");
    auto& proc = (*processor)->proc;
    v3_process_setup setup{V3_REALTIME, V3_SAMPLE_32, frames, rate};
    require(!proc.setup_processing(processor, &setup) && !comp.set_active(component, 1)
            && !proc.set_processing(processor, 1), "start");

    v3_event_list_cpp events{};
    events.list.get_event_count = [](void*) { return uint32_t(notes.size()); };
    events.list.get_event = [](void*, int32_t i, v3_event* e) -> v3_result {
        if (i < 0 || size_t(i) >= notes.size()) return V3_INVALID_ARG;
        *e = notes[i];
        return V3_OK;
    };
    v3_param_changes_cpp changes{}, feedback{};
    changes.changes.get_param_count = [](void*) { return int32_t(1); };
    changes.changes.get_param_data = [](void*, int32_t) {
        return reinterpret_cast<v3_param_value_queue**>(&point);
    };
    meter.queue.add_point = [](void*, int32_t, double, int32_t*) -> v3_result { return V3_OK; };
    feedback.changes.add_param_data = [](void*, const v3_param_id*, int32_t*) {
        return reinterpret_cast<v3_param_value_queue**>(&target);
    };
    auto* list = &events;
    auto* params = &changes;
    auto* out = &feedback;
    std::array<float, frames> left{}, right{};
    float* channels[] = {left.data(), right.data()};
    v3_audio_bus_buffers buffer{};
    buffer.num_channels = 2;
    buffer.channel_buffers_32 = channels;
    v3_process_data block{};
    block.outputs = &buffer;
    block.num_output_buses = 1;
    block.input_events = reinterpret_cast<v3_event_list**>(&list);
    block.output_params = reinterpret_cast<v3_param_changes**>(&out);

    std::vector<int64_t> cpu;
    std::vector<float> audio(2 * samples);
    auto event = score.begin();
    for (int i = -frames; i < samples; i += frames) {
        notes.clear();
        block.nframes = std::min(frames, samples - i);
        block.input_params = i < 0 ? reinterpret_cast<v3_param_changes**>(&params) : nullptr;
        while (event != score.end() && event->frame < i + block.nframes) {
            const int offset = event->frame - i;
            if (event->note == -1) {
                input.id = 2 + 123;
                input.offset = offset;
                input.value = 0;
                block.input_params = reinterpret_cast<v3_param_changes**>(&params);
            } else {
                v3_event e{};
                e.sample_offset = offset;
                if (event->velocity) {
                    e.type = V3_EVENT_NOTE_ON;
                    e.note_on.pitch = event->note;
                    e.note_on.velocity = event->velocity / 127.f;
                } else {
                    e.type = V3_EVENT_NOTE_OFF;
                    e.note_off.pitch = event->note;
                }
                notes.push_back(e);
            }
            ++event;
        }
        buffer.channel_silence_bitset = 0;
        const auto start = threadTime();
        const auto status = proc.process(processor, &block);
        const auto cost = threadTime() - start;
        require(!status, "VST3 process");
        if (i < 0) continue;
        cpu.push_back(cost);
        for (int j = 0; j < block.nframes; ++j) {
            audio[2 * (i + j)] = left[j];
            audio[2 * (i + j) + 1] = right[j];
        }
    }
    require(std::fwrite(cpu.data(), sizeof(int64_t), cpu.size(), stdout) == cpu.size() &&
            std::fwrite(audio.data(), sizeof(float), audio.size(), stdout) == audio.size(), "output");
    proc.set_processing(processor, 0);
    comp.set_active(component, 0);
    (*processor)->unref(processor);
    (*component)->base.terminate(component);
    (*component)->unref(component);
    (*factory)->unref(factory);
    leave();
    dlclose(lib);
}
}

int main(int argc, char** argv) {
    if (argc != 2) return 2;
    try {
        play(argv[1]);
    } catch (const std::exception& e) {
        std::fprintf(stderr, "%s\n", e.what());
        return 1;
    }
}
