#!/bin/bash 
# compiles the tracer; needs ../ext (embree 4.4.0 and oidn 2.3.3 binary releases) 
cd "$(dirname "$0")"; E=../ext/embree; O=../ext/oidn-2.3.3.x86_64.linux 
g++ -O3 -march=x86-64-v3 -ffast-math -fno-finite-math-only -std=c++17 -I$E/include -I$O/include wg.cpp -o wg_new -L$E/lib -L$O/lib -lembree4 -lOpenImageDenoise -ltbb -lpthread -Wl,-rpath,'$ORIGIN/../ext/oidn-2.3.3.x86_64.linux/lib:$ORIGIN/../ext/embree/lib' 
[ $? = 0 ] && mv wg_new wg
