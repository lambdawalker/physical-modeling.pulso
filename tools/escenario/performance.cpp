// SPDX-License-Identifier: MIT
// Compile once per product, using its pinned Common and its own engine.
#include <array>
#include <cstdio>
#include <cstdlib>
#include <cmath>
#include <algorithm>
#include <cstdint>
#include <memory>
struct MidiEvent { unsigned frame,size; unsigned char data[3]; };
#include "Engine.hpp"
#ifdef COMPACT
using namespace COMPACT;
#endif

int main(int argc,char** argv){
    constexpr int rate=48000,block=256;
    constexpr auto family=pm::model::FAMILY;
    constexpr int parts=pm::model::parts(family);
    const int route=argc>1?std::atoi(argv[1]):0;
    auto engine=std::make_unique<Engine>();
    auto& studio=engine->studio;
    studio.options.setup(family,0,true);
    studio.options.set(pm::model::routing,route);
    // The second pickup is normally off. Exercise both during bus checks.
    if(route)for(int i=0;i<parts;i++)studio.slot[i][pm::dsp::studio::polarB]=2;
    engine->activate();
    float data[4*parts+2][block]{};
    float* out[4*parts+2];
    double energy[2*parts+1]{};
    for(int f=0;f<rate*2;f+=block){
        for(unsigned j=0;j<std::size(out);j++){
            out[j]=data[j];
            std::fill_n(data[j],block,0.f);
        }
        // Repeat a close pair then leave space for an unforced decay.
        MidiEvent score[6]{};
        unsigned size=0;
        for(int i=0;i<3;i++){
            int at=i==0?0:i==1?4200:24000;
            for(int off=0;off<=1;off++){
                int frame=at+3100*off-f;
                if(frame>=0&&frame<block)
                    score[size++]={unsigned(frame),3,{uint8_t(off?128:144),NOTE,uint8_t(off?0:i==1?70:106)}};
            }
        }
#ifdef COMPACT
        engine->render(out,block,score,size,rate,route!=0);
#else
        engine->run(nullptr,out,block,score,size,rate,120,2.*f/rate,true,route!=0);
#endif
        for(int i=0;i<block;i++){
            for(unsigned j=0;j<std::size(out);j++){
                auto x=data[j][i];
                if(!std::isfinite(x)||std::abs(x)>1.001)return 2;
                energy[j/2]+=x*x;
            }
            auto x=int16_t(std::lround(16383*(data[0][i]+data[1][i])));
            std::putchar(x&255);std::putchar((uint16_t(x)>>8)&255);
        }
    }
    if(energy[0]<1.e-8)return 3;
    double secondary=0;
    for(int j=parts+1;j<=2*parts;j++)secondary+=energy[j];
    if((secondary>1.e-8)!=(route==2))return 4;
}
