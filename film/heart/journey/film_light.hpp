// Additional direct light from a low-order estimate of the moving view.
// The values are RGB radiance, independent of shutter jitter or mesh density.
struct Spill {
    Lamp quadrant[4];
    V haze;
    float strength;
};
static inline V grazing(V normal,V eye,const Lamp& lamp,V trans,V rho,
                        float rim,float depth,float vein,float fresnel) {
    float nd=normal.dot(lamp.direction);
    float ft=max(0.f,-nd),fr=max(0.f,nd);
    // Translucent pink tissue thins at the outline. The thicker veins are
    // darker on the back side. Keep the tissue pigment under window light.
    float border=rim*rim;
    float thin=(.39f+.46f*border+.22f*depth)*(1.f-.39f*vein);
    V direct=trans*(thin*(.26f+.96f*ft))+rho*(.54f*fr);
    V h=(eye+lamp.direction).unit();
    float highlight=powf(max(0.f,normal.dot(h)),41.f);
    float edge=.16f*border*(.10f+ft)+.38f*fresnel;
    return (direct+V{1.f,.84f,.72f}*(edge+highlight*(.09f+.24f*depth)))*lamp.energy;
}
