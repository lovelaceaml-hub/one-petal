// Exercise both forms of the camera's surface grid on the same data.
#include "../film/micro/micro.cpp"
#include <cassert>
#include <cstdio>

static void check(int width, int height, float scale) {
    Par p{};
    p.roll = .723f;
    p.sx = 1.6f;
    p.sy = .8f;
    p.relief = 6.2f;
    p.skinPx = scale;
    Field full, compact;
    float radius = .5f * width * scale;
    float extent = .5f * height * scale;
    full.make(p, -radius, -extent, radius, extent, scale, 2, 1000000);
    compact.make(p, -radius, -extent, radius, extent, scale, 2, 0);
    assert(!full.A.empty() && !full.M[0].empty());
    assert(compact.A.empty() && compact.M[0].empty());
    assert(full.H == compact.H && full.top == compact.top);
    assert(full.mw == compact.mw && full.mh == compact.mh);
    for (int j = 0; j < full.h; ++j) {
        for (int i = 0; i < full.w; ++i) {
            uint8_t bytes[4];
            const auto *a = compact.surface(p, i, j, bytes);
            assert(std::memcmp(&full.A[4*((size_t)j*full.w+i)], a, 4) == 0);
        }
    }
    for (int level = 0; level < (int)full.M.size(); ++level) {
        for (int j = 0; j < full.mh[level]; ++j)
            for (int i = 0; i < full.mw[level]; ++i)
                assert(full.bound(level,i,j) == compact.bound(level,i,j));
    }
    for (int r = 0; r < 4096; ++r) {
        V eye{width*hs(r,11,2),height*hs(r,71,4),full.top+3.f};
        V ray{hs(r,2,10)-.5f,hs(r,1,91)-.5f,-1.f};
        float u=0, v=0;
        bool found=full.hit(eye,ray,1.e6f,u);
        assert(found==compact.hit(eye,ray,1.e6f,v) && u==v);
    }
    std::printf("Matched %d x %d grid, materials, %zu shadow levels, 4096 rays\n",
                full.w,full.h,full.M.size());
}

int main() {
    VF pattern(16*32*4);
    for (int k=0; k<(int)pattern.size(); ++k) pattern[k]=hs(k,3,8)-.5f;
    micro_folds(pattern.data(),4,16,32,72.f,36.f);
    check(200,147,.03462f);
    check(137,88,.08568f);
    check(120,76,3.25f);
    check(79,65,27.5f);
}
