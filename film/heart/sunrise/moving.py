"""Render the moving portion of the shot in Cycles, in the actual set.

Use identical sample patterns with and without the guests. The difference
retains their shadows, reflections, occlusion and indirect light, without
animating sampling noise on static surfaces. Each exposure is restartable.
"""
import argparse
from pathlib import Path
import subprocess
import sys
import time
import numpy as np
import cv2
import OpenEXR
from . import HOME,density
from .set import S, VIEW, build, arrivals, bpy

cv2.setNumThreads(1)
FIRST, END = 3528,3888


class Exposure:
    def __init__(self, root, width, threads):
        self.root = root
        self.scratch = root/'exposure.exr'
        self.w,self.h = width,width*9//16
        self.x,self.y,self.r,self.b = (
            int(.045*self.w),int(.44*self.h),int(.977*self.w),int(.971*self.h))
        build(threads)
        self.guests = arrivals.Visitors(4.)
        self.motion_blur()
        S.pose(VIEW,self.w,self.h,None)
        r,c = S.sc.render,S.cy
        r.use_persistent_data = True
        r.resolution_x,r.resolution_y,r.resolution_percentage = self.w,self.h,100
        r.use_border = r.use_crop_to_border = True
        r.border_min_x,r.border_max_x = (self.x+.5)/self.w,(self.r+.5)/self.w
        r.border_min_y,r.border_max_y = 1.-(self.b-.5)/self.h,1.-(self.y-.5)/self.h
        c.use_adaptive_sampling = c.use_denoising = False
        c.seed = 125
        c.use_animated_seed = False
        c.max_bounces = 4
        c.diffuse_bounces = 2
        c.glossy_bounces = 3
        c.sample_clamp_indirect = 5.
        t = S.sc.view_layers[0]
        t.cycles.denoising_store_passes = False
        t.use_pass_z = False
        t.use_pass_object_index = True
        r.filepath = str(self.scratch)
        r.image_settings.exr_codec = 'NONE'
        self.cache = {}

    def motion_blur(self):
        # Cycles evaluates the deformed surface across a 180-degree
        # shutter. Rigid scenery stays still, even during a fast wave.
        obj = self.guests.obj
        obj.cycles.use_deform_motion = True
        obj.cycles.motion_steps = 1
        self.open_pose = obj.shape_key_add(name='Open',from_mix=False)
        self.close_pose = obj.shape_key_add(name='Close',from_mix=False)
        self.close_pose.slider_min,self.close_pose.slider_max = -2.,3.
        for frame,value in [(0,-1.5),(1,.5),(2,2.5)]:
            self.close_pose.value = value
            self.close_pose.keyframe_insert(data_path='value',frame=frame)
        action = obj.data.shape_keys.animation_data.action
        for layer in action.layers:
            for strip in layer.strips:
                for bag in strip.channelbags:
                    for curve in bag.fcurves:
                        for key in curve.keyframe_points:
                            key.interpolation = 'LINEAR'
        S.sc.frame_set(1)
        S.sc.render.use_motion_blur = True
        S.sc.render.motion_blur_shutter = .5

    def advance(self,t):
        for key,dt in ((self.open_pose,-.25/24.),(self.close_pose,.25/24.)):
            co = arrivals.pose(t+dt)[0]
            key.data.foreach_set('co',co.ravel())
        self.guests.obj.data.shape_keys.update_tag()
        self.guests.obj.data.update()
        bpy.context.view_layer.update()

    def render(self, n):
        S.sc.cycles.samples = n
        assert bpy.context.scene.cycles.samples == n
        bpy.ops.render.render(write_still=True)
        with OpenEXR.File(str(self.scratch), separate_channels=True) as f:
            channels = {k:v.pixels for p in f.parts for k,v in p.channels.items()}
            def channel(suffix):
                return next(chan for k,chan in channels.items() if k.endswith(suffix))
            color = np.stack([channel('.Combined.'+ch) for ch in 'RGB'],-1)
            guests = next(a.copy() for k,a in channels.items()
                          if k.endswith(('.IndexOB.X','.Object Index.X')))
        assert color.shape == (self.b-self.y,self.r-self.x,3),color.shape
        return color,guests

    def reference(self,n):
        if n not in self.cache:
            p = self.root/('empty-%02d.npy'%n)
            if p.exists():
                x = np.load(p)
            else:
                self.guests.obj.hide_render = True
                x,_ = self.render(n)
                self.guests.obj.hide_render = False
                np.save(p,x)
            assert x.shape==(self.b-self.y,self.r-self.x,3)
            self.cache[n] = x
        return self.cache[n]

    def frame(self,i,n):
        base = self.reference(n)
        self.advance(i/24.-147.)
        exposed,matte = self.render(n)
        delta = exposed-base
        assert np.isfinite(delta).all()
        # A switch in sampling density without an exactly matched empty
        # exposure appears as a jump in the static surfaces. Reject the
        # frame before committing it, even on a resumed render.
        changed = float((np.abs(delta)>.01).mean())
        if changed>.26:
            raise ValueError('Non-matching static exposure at frame %d, change %.3f'%(i,changed))
        assert (matte>.5).sum()>1200
        # Preserve complete values on bodies and nearby reflections. Drop
        # changes smaller than one part in 5,800 of unit scene radiance.
        delta[np.abs(delta)<.00017] = 0.
        # Keep a lossless compressed half-float difference and a matte for
        # antialiased interior replacement. Never apply a display curve here.
        tmp = self.root/('d%04d.part'%i)
        with tmp.open('wb') as f:
            np.savez_compressed(f,rgb=delta.astype('f2'),people=np.uint8(matte>.5),
                                offset=np.array([self.x,self.y,self.w,self.h]),spp=n)
        tmp.replace(self.root/('d%04d.npz'%i))
        stats=(int((matte>.5).sum()),round(changed,4))
        print('Frame',i,'samples',n,'visitor pixels and light change',stats,flush=True)


def main():
    cli = argparse.ArgumentParser()
    cli.add_argument('--width',type=int,default=2048)
    cli.add_argument('--threads',type=int,default=4)
    cli.add_argument('--start',type=int,default=3535)
    cli.add_argument('--stop',type=int,default=END)
    cli.add_argument('--frames',nargs='+',type=int)
    cli.add_argument('--samples',type=int)
    cli.add_argument('--folder',type=Path,default=HOME/'members')
    args = cli.parse_args()
    jobs = args.frames or list(range(args.start,args.stop))
    if not FIRST<=min(jobs)<=max(jobs)<END or args.width%16:
        cli.error('Use the absolute Heart clock and a width divisible by 16')
    root = args.folder
    root.mkdir(parents=True,exist_ok=True)
    jobs = [j for j in jobs if not (root/('d%04d.npz'%j)).is_file()]
    if not jobs:
        return
    if not args.frames:
        # Inspect the greeting and the handoff in motion during the run.
        # Produce the focus and exposure checks before filling the gaps.
        order = [3624,3612,3644,3670,3690,3726,3742,3800,3863,3887,
                 3535,3552,3573,3588,3600]+list(range(3603,3652))
        jobs = list(dict.fromkeys([j for j in order if j in jobs]+jobs))
    # Group the work. A persistent Cycles session may retain the previous
    # sample limit when changing it on a subsequent frame.
    groups = {}
    for j in jobs:
        groups.setdefault(args.samples or density(j),[]).append(j)
    if len(groups)>1:
        for n,group in sorted(groups.items(),reverse=True):
            subprocess.run([sys.executable,'-m','heart.sunrise.moving',
                            '--width',str(args.width),'--threads',str(args.threads),
                            '--folder',str(root),'--samples',str(n),'--frames',
                            *map(str,group)],check=True)
        return
    n,group = next(iter(groups.items()))
    c = Exposure(root,args.width,args.threads)
    for j in group:
        start = time.monotonic()
        c.frame(j,n)
        print('Seconds', round(time.monotonic()-start,2),flush=True)


if __name__=='__main__':
    main()
