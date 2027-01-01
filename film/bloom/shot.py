"""Camera, sampling and picture finishing shared by both sections."""
import bpy, os, math, tempfile, numpy as np
from mathutils import Matrix
from post import read_exr, srgb
import look as K
def fresh(): bpy.ops.wm.read_factory_settings(use_empty=True); bpy.context.preferences.edit.keyframe_new_interpolation_type='LINEAR'; K.clear(); return bpy.context.scene
def linear(*owners):
    """A shutter sample must be the same in a single frame and a long batch.
    Insertions from Python can ignore the preference used by the editor."""
    for owner in owners:
        ad = owner.animation_data
        if not ad or not ad.action: continue
        for layer in ad.action.layers:
            for strip in layer.strips:
                for bag in strip.channelbags:
                    for curve in bag.fcurves:
                        for point in curve.keyframe_points: point.interpolation = 'LINEAR'
                        curve.update()
def link(col,me,Q=np.eye(3),O=(0,0,0),name=None):
    X=np.eye(4); X[:3,:3]=np.asarray(Q)*1.; X[:3,3]=O; o=bpy.data.objects.new(name or me.name,me); col.objects.link(o); o.matrix_world=Matrix(X.tolist()); return o
def setup(sc,RW,RH,a,spp):
    """Path tracing on the processor. final: enough light paths for crowns that glow through; draft: a quick look."""
    q=getattr(a,'quality','final'); r=sc.render; r.engine='CYCLES'; c=sc.cycles; c.device='CPU'; c.samples=a.spp or spp[q]; c.use_adaptive_sampling=False; c.use_denoising=True; c.denoiser='OPENIMAGEDENOISE'; c.denoising_quality='HIGH' if q=='final' else 'BALANCED'; c.denoising_prefilter='ACCURATE'; c.denoising_input_passes='RGB_ALBEDO_NORMAL'
    c.max_bounces=8 if q=='final' else 4; c.diffuse_bounces=5 if q=='final' else 2; c.glossy_bounces=2; c.transmission_bounces=6 if q=='final' else 3; c.transparent_max_bounces=8; c.caustics_reflective=c.caustics_refractive=False; c.sample_clamp_indirect=6; c.sample_clamp_direct=0; c.seed=7; c.sampling_pattern='TABULATED_SOBOL'; c.debug_use_compact_bvh=True
    r.resolution_x=RW; r.resolution_y=RH; r.resolution_percentage=100; r.use_persistent_data=True; r.threads_mode='FIXED'; r.threads=a.threads; r.use_compositing=False; r.use_sequencer=False
    crop=getattr(a,'crop',None)
    if crop: x,y,w,h=crop; r.use_border=True; r.use_crop_to_border=True; r.border_min_x=x; r.border_max_x=x+w; r.border_max_y=1-y; r.border_min_y=1-y-h
    sh=getattr(a,'shutter',.5); r.use_motion_blur=sh>0; r.motion_blur_shutter=max(sh,.01); r.motion_blur_position='CENTER'
    im=r.image_settings
    if hasattr(im,'media_type'): im.media_type='MULTI_LAYER_IMAGE'
    im.file_format='OPEN_EXR_MULTILAYER'; im.color_depth='32'; im.exr_codec='NONE'
    if hasattr(im,'use_exr_interleave'): im.use_exr_interleave=True
    r.film_transparent=False; sc.view_settings.view_transform='Standard'; sc.view_settings.look='None'; return q
def camera(sc,near=1e-5,far=6e4):
    cam=bpy.data.cameras.new('cam'); cam.clip_start=near; cam.clip_end=far; cam.sensor_width=36; cam.dof.use_dof=True; co=bpy.data.objects.new('cam',cam); sc.collection.objects.link(co); sc.camera=co; return co
PAD=8                                                      # pictures are rendered this many points larger on every side and cut to size: the denoiser spoils the outermost points
def padk(W,pad=PAD):
    """Factor for the focal length and the shift of a lens that also has to cover the margin."""
    return W/(W+2*pad)
class Shooter:
    def __init__(s,sc,mist,pad=PAD):
        s.sc=sc; s.mist=mist; s.pad=pad; r=sc.render; W,H=r.resolution_x,r.resolution_y
        if pad:
            if r.use_border: q=(r.border_min_x*W,r.border_max_x*W,r.border_min_y*H,r.border_max_y*H); r.border_min_x,r.border_max_x=[(round(v)+pad+.02)/(W+2*pad) for v in q[:2]]; r.border_min_y,r.border_max_y=[(round(v)+pad+.02)/(H+2*pad) for v in q[2:]]
            r.resolution_x=W+2*pad; r.resolution_y=H+2*pad
        s.tmp=os.path.join('/dev/shm' if os.path.isdir('/dev/shm') else tempfile.gettempdir(),'petal_bloom_%d.exr'%os.getpid()); vl=sc.view_layers[0]; vl.use_pass_combined=True; vl.use_pass_mist=mist>0
        if mist>0: m=sc.world.mist_settings; m.start=0; m.depth=mist; m.falloff='LINEAR'
    def grab(s):
        s.sc.render.filepath=s.tmp; bpy.ops.render.render(write_still=True); fn=s.tmp if os.path.exists(s.tmp) else s.tmp+'.exr'; e=read_exr(fn); os.remove(fn); g=lambda n:next(v for k,v in e.items() if k.endswith(n)); a=np.stack([g('Combined.R'),g('Combined.G'),g('Combined.B'),g('Combined.A'),g('Mist.Z') if s.mist>0 else g('Combined.A')],-1)
        for q in (a[...,:3],): q[:2]=q[2]; q[-2:]=q[-3]; q[:,:2]=q[:,2:3]; q[:,-2:]=q[:,-3:-2]        # the denoiser tints the outer two pixels
        return a
    def shoot(s,f):
        """Picture, distance, coverage. Pictures over 1 million pixels are rendered in overlapping parts, so that memory stays the same at 4K."""
        s.sc.frame_set(f); r=s.sc.render; W,H=r.resolution_x,r.resolution_y; full=not r.use_border; bx=(0,0,W,H) if full else tuple(int(round(v)) for v in (r.border_min_x*W,(1-r.border_max_y)*H,r.border_max_x*W,(1-r.border_min_y)*H)); w,h=bx[2]-bx[0],bx[3]-bx[1]; n=w*h/1.0e6
        if n<=1: a=s.grab()
        else:
            nx=math.ceil(w/1000); ny=math.ceil(h/820); ov=40; keep=(r.use_border,r.use_crop_to_border,r.border_min_x,r.border_max_x,r.border_min_y,r.border_max_y); a=np.zeros((h,w,5),np.float32); ws=np.zeros((h,w,1),np.float32); r.use_border=True; r.use_crop_to_border=True
            for j in range(ny):
                for i in range(nx):
                    x0,x1=max(0,w*i//nx-ov),min(w,w*(i+1)//nx+ov); y0,y1=max(0,h*j//ny-ov),min(h,h*(j+1)//ny+ov); r.border_min_x=(bx[0]+x0+.02)/W; r.border_max_x=(bx[0]+x1+.02)/W; r.border_max_y=1-(bx[1]+y0-.02)/H; r.border_min_y=1-(bx[1]+y1-.02)/H; q=s.grab(); assert q.shape[:2]==(y1-y0,x1-x0),(q.shape,(y1-y0,x1-x0))
                    fx=np.minimum(np.minimum((np.arange(x1-x0)+1)/ov/2 if x0 else 9.,(x1-x0-np.arange(x1-x0))/ov/2 if x1<w else 9.),1.); fy=np.minimum(np.minimum((np.arange(y1-y0)+1)/ov/2 if y0 else 9.,(y1-y0-np.arange(y1-y0))/ov/2 if y1<h else 9.),1.); k=(np.broadcast_to(fy,(y1-y0,))[:,None]*np.broadcast_to(fx,(x1-x0,))[None])[...,None].astype(np.float32); a[y0:y1,x0:x1]+=q*k; ws[y0:y1,x0:x1]+=k
            a/=ws; del ws; r.use_border,r.use_crop_to_border,r.border_min_x,r.border_max_x,r.border_min_y,r.border_max_y=keep
        if full and s.pad: a=a[s.pad:-s.pad,s.pad:-s.pad]
        return a[...,:3],(a[...,4]*s.mist if s.mist>0 else None),a[...,3]
def halation(img,W,k=.03):
    """What a good lens does to bright light: a faint, wide, smooth veil. No streaks, no rings."""
    from scipy.ndimage import gaussian_filter as G, zoom; h,w=img.shape[:2]; q=max(1,W//480); a=img[:h//q*q,:w//q*q].reshape(h//q,q,w//q,q,3).mean((1,3)); s=W/q; b=sum(c*np.stack([G(a[...,i],s*r,mode='nearest') for i in range(3)],-1) for r,c in ((.004,.5),(.014,.3),(.045,.2))); y=(np.arange(h)+.5)/q-.5; x=(np.arange(w)+.5)/q-.5
    def at(c,n): i=np.clip(np.floor(c).astype(int),0,n-2); return i,np.clip(c-i,0,1).astype(np.float32)
    i,u=at(x,b.shape[1]); b=b.astype(np.float32); b=b[:,i]*(1-u)[None,:,None]+b[:,i+1]*u[None,:,None]; j,v=at(y,b.shape[0]); o=np.empty(img.shape,np.float32)
    for r in range(0,h,256): q_=slice(r,r+256); o[q_]=img[q_]*(1-k)+(b[j[q_]]*(1-v[q_])[:,None,None]+b[j[q_]+1]*v[q_][:,None,None])*k
    return o
def to8(x,f=0,grain=.55):
    """Linear display light to 8 bit. A full level of triangular noise in each colour keeps soft dark gradients free of steps; a very light film grain, a little stronger in the middle tones, lies over it."""
    from scipy.ndimage import gaussian_filter as G; r=np.random.default_rng(1000+f); o=np.empty(x.shape,np.uint8)
    for q in range(0,len(x),256): z=x[q:q+256]; v=srgb(z)*255; d=r.random(z.shape,np.float32)+r.random(z.shape,np.float32)-1; g=G(r.normal(0,1,z.shape[:2]).astype(np.float32),.62)*2.3*grain; k=.55+.45*np.clip(v.mean(-1)/90,0,1)*np.clip((262-v.mean(-1))/90,0,1); o[q:q+256]=np.clip(v+.5+d+(g*k)[...,None],0,255).astype(np.uint8)
    return o
