// SPDX-License-Identifier: MIT
// Offline Linux host for trusted Pulso stereo VST3s. Build against DPF's Travesty.
#include <travesty/audio_processor.h>
#include <travesty/component.h>
#include <travesty/edit_controller.h>
#include <travesty/factory.h>
#include <travesty/events.h>
#include <dlfcn.h>
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdio>
#include <stdexcept>
#include <string>
#include <vector>

namespace {
int note, velocity, eventType;
v3_param_id inputId;
double inputValue;
void check(bool ok, const char* operation) {
    if (!ok) throw std::runtime_error(operation);
}
void run(const char* path) {
    auto* lib=dlopen(path, RTLD_NOW|RTLD_LOCAL);
    if (!lib) throw std::runtime_error(dlerror());
    auto enter=reinterpret_cast<bool(*)(void*)>(dlsym(lib,"ModuleEntry"));
    auto get=reinterpret_cast<v3_plugin_factory_cpp**(*)()>(dlsym(lib,"GetPluginFactory"));
    check(enter && get && enter(lib),"VST3 entry");
    auto factory=get();
    v3_class_info info{};
    check((*factory)->v1.get_class_info(factory,0,&info)==0,"factory");
    v3_component_cpp** c=nullptr;
    check(!(*factory)->v1.create_instance(factory,info.class_id,v3_component_iid,(void**)&c),"component");
    check(!(*c)->base.initialize(c,nullptr),"initialize");
    auto& comp=(*c)->comp;
    v3_tuid id{};
    check(!comp.get_controller_class_id(c,id),"controller ID");
    v3_edit_controller_cpp** ctrl=nullptr;
    bool separate=(*c)->query_interface(c,v3_edit_controller_iid,(void**)&ctrl)!=0;
    if(separate) {
        check(!(*factory)->v1.create_instance(factory,id,v3_edit_controller_iid,(void**)&ctrl),"controller");
        check(!(*ctrl)->base.initialize(ctrl,nullptr),"controller init");
    }
    auto& editor=(*ctrl)->ctrl;
    auto plain=[&](v3_param_id pid,double v){return editor.normalised_parameter_to_plain(ctrl,pid,v);};
    int n=editor.get_parameter_count(ctrl);
    for(int i=0;i<n;++i){
        v3_param_info p{};
        check(!editor.get_parameter_info(ctrl,i,&p),"parameter");
        std::string label;
        for(auto ch:p.title){if(!ch)break;label+=char(ch);}
        std::printf("%u\t%.9g\t%.9g\t%.9g\t%s\n",p.param_id,plain(p.param_id,0),plain(p.param_id,1),
                    plain(p.param_id,p.default_normalised_value),label.c_str());
    }
    std::puts("READY");
    std::fflush(stdout);
    v3_audio_processor_cpp** processor=nullptr;
    check(!(*c)->query_interface(c,v3_audio_processor_iid,(void**)&processor),"processor");
    auto& proc=(*processor)->proc;
    check(comp.get_bus_count(c,V3_AUDIO,V3_OUTPUT)==1,"Use stereo VST3");
    check(!comp.activate_bus(c,V3_AUDIO,V3_OUTPUT,0,1) && !comp.activate_bus(c,V3_EVENT,V3_INPUT,0,1),"buses");
    constexpr int frames=256;
    v3_process_setup setup{V3_REALTIME,V3_SAMPLE_32,frames,48000};
    check(!proc.setup_processing(processor,&setup) && !comp.set_active(c,1) && !proc.set_processing(processor,1),"start");
    v3_event_list_cpp events{};
    events.list.get_event_count=[](void*)->uint32_t {return eventType?1:0;};
    events.list.get_event=[](void*,int32_t,v3_event* e)->v3_result {
        *e={};
        if(eventType==1) {
            e->type=V3_EVENT_NOTE_ON;
            e->note_on.pitch=note;
            e->note_on.velocity=velocity/127.f;
        } else {
            e->type=V3_EVENT_NOTE_OFF;
            e->note_off.pitch=note;
        }
        return V3_OK;
    };
    auto* list=&events;
    v3_param_value_queue_cpp incoming{};
    auto* iq=&incoming;
    incoming.queue.get_param_id=[](void*){return inputId;};
    incoming.queue.get_point_count=[](void*){return int32_t(1);};
    incoming.queue.get_point=[](void*,int32_t,int32_t* frame,double* value)->v3_result{
        *frame=0;*value=inputValue;return V3_OK;
    };
    static auto** active=&iq;
    v3_param_changes_cpp changes{};
    auto* params=&changes;
    changes.changes.get_param_count=[](void*){return int32_t(1);};
    changes.changes.get_param_data=[](void*,int32_t){return (v3_param_value_queue**)active;};
    v3_param_value_queue_cpp meter{};
    meter.queue.add_point=[](void*,int32_t,double,int32_t*)->v3_result{return V3_OK;};
    static auto* target=&meter;
    v3_param_changes_cpp feedback{};
    feedback.changes.add_param_data=[](void*,const v3_param_id*,int32_t*) {
        return reinterpret_cast<v3_param_value_queue**>(&target);
    };
    auto* out=&feedback;
    float l[frames],r[frames],*channels[]={l,r};
    v3_audio_bus_buffers buffer{};
    buffer.num_channels=2;
    buffer.channel_buffers_32=channels;
    v3_process_data block{};
    block.outputs=&buffer;
    block.num_output_buses=1;
    block.input_events=(v3_event_list**)&list;
    block.output_params=(v3_param_changes**)&out;
    auto render=[&](int samples,int event,bool capture) {
        for(int i=0;i<samples;i+=frames) {
            eventType=i?0:event;
            block.nframes=std::min(frames,samples-i);
            buffer.channel_silence_bitset=0;
            check(!proc.process(processor,&block),"render");
            if(capture) for(int j=0;j<block.nframes;++j) {
                float pair[]={l[j],r[j]};
                check(fwrite(pair,sizeof(float),2,stdout)==2,"output");
            }
        }
    };
    int key;
    while(std::scanf("%d",&key)==1) {
        if(key<0) {
            double value;
            check(std::scanf("%u %lf",&inputId,&value)==2,"control");
            inputValue=editor.plain_parameter_to_normalised(ctrl,inputId,value);
            check(std::abs(plain(inputId,inputValue)-value)<.001,"parameter range");
            block.input_params=(v3_param_changes**)&params;
            render(frames,0,false);
            block.input_params=nullptr;
        } else {
            note=key;
            check(std::scanf("%d",&velocity)==1,"velocity");
            render(48000,0,false);
            render(4800,0,true);
            render(12000,1,true);
            render(79200,2,true);
            std::fflush(stdout);
        }
    }
    proc.set_processing(processor,0);
    comp.set_active(c,0);
    if(separate) (*ctrl)->base.terminate(ctrl);
    (*ctrl)->unref(ctrl);
    (*processor)->unref(processor);
    (*c)->base.terminate(c);
    (*c)->unref(c);
    (*factory)->unref(factory);
    reinterpret_cast<bool(*)()>(dlsym(lib,"ModuleExit"))();
    dlclose(lib);
}
}
int main(int argc,char** argv) {
    if(argc!=2) return 2;
    try {run(argv[1]);}
    catch(const std::exception& e){std::fprintf(stderr,"%s\n",e.what());return 1;}
}
