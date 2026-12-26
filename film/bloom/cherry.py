"""The cherry tree as one reusable thing. build() makes it, save() stores it, place() puts a stored copy anywhere.
Local space: metres, foot of the trunk at 0,0,0. HERO is where the hero flower grows, on the side that faces the lens (-y)."""
import bpy, math, os, functools, numpy as np
from mathutils import Matrix
import ptex as T, flora as F, look as K, tree as TR
from common import mat
HERE=os.path.dirname(os.path.abspath(__file__))
def bark_small(assets):
    """Bark pictures at the size the film needs, 2.6 pixels per millimetre."""
    from PIL import Image; import numpy as np; Image.MAX_IMAGE_PIXELS=None; d=os.path.join(assets,'sakura_bark'); a,b=os.path.join(T.CACHE,'bark_diff.jpg'),os.path.join(T.CACHE,'bark_disp.png')
    if not os.path.exists(a): Image.open(os.path.join(d,'sakura_bark_diff_8k.jpg')).convert('RGB').resize((4096,4096),Image.LANCZOS).save(a,quality=95)
    if not os.path.exists(b): q=np.asarray(Image.open(os.path.join(d,'sakura_bark_disp_4k.png'))).astype(np.float32); q=q[...,0] if q.ndim==3 else q; lo,hi=np.percentile(q,(.1,99.9)); Image.fromarray((np.clip((q-lo)/(hi-lo),0,1)*255+.5).astype(np.uint8)).resize((2048,2048),Image.BOX).save(b)
    return T.CACHE
def bark_mat(assets,name='bark',far=False):
    """Scanned cherry bark on trunk and limbs, melting into smooth grey-brown young wood. Lichen where rain runs."""
    d=bark_small(assets); m=mat(name); t=K.N2(m); uv=t.uvm('flat'); r,g,b,a=t.attr(); th=t.smooth(r,.10,.30)                 # r: thickness of the wood, 1 = 10 cm radius
    c=t.tex(os.path.join(d,'bark_diff.jpg'),uv,data=False); o=t.n.new('ShaderNodeTexCoord').outputs['Object']; n=t.noise(1.7,5.,.6,vec=o); n2=t.noise(34.,4.,.65,vec=o); n3=t.noise(210.,3.,.6,vec=o)
    old=t.mix(t.smooth(n,.35,.75),t.mul(c,(.27,.26,.27)),t.mul(c,(.52,.53,.56))); st=t.mapuvs(uv,(3.,70.,1)); ring=t.noise(9.,3.,.6,vec=st); tw=t.mix(t.smooth(ring,.35,.70),(.040,.027,.023),(.118,.100,.093)); tw=t.mix(t.smooth(n3,.62,.72),tw,(.22,.175,.14))          # silvery film in rings, pale lenticels
    col=t.mix(th,tw,old)
    le=t.math('MULTIPLY',t.smooth(t.noise(1.,2.5,.5,vec=t.mapuvs(uv,(22.,210.,1))),.585,.66),t.smooth(t.noise(1.,3.,.6,vec=t.mapuvs(uv,(2.2,11.,1))),.42,.60)); le=t.math('MULTIPLY',le,t.math('ADD',.35,t.math('MULTIPLY',th,.65))); col=t.mix(t.math('MULTIPLY',le,.75),col,(.215,.150,.110))          # rows of corky lenticels that run across the trunk
    li=t.math('MULTIPLY',t.smooth(n2,.60,.70),t.smooth(n,.45,.70)); lc=t.mix(t.smooth(n3,.3,.7),(.24,.27,.21),(.40,.43,.35)); col=t.mix(t.math('MULTIPLY',li,.85),col,lc); mo=t.math('MULTIPLY',t.smooth(t.noise(3.1,4.,.6,vec=o),.55,.72),t.math('MULTIPLY',th,g)); col=t.mix(t.math('MULTIPLY',mo,.7),col,(.052,.062,.020))
    p=t.n['Principled BSDF']; t.l.new(col,p.inputs['Base Color']); p.inputs['Roughness'].default_value=.72; p.inputs['Specular IOR Level'].default_value=.32; h=t.tex(os.path.join(d,'bark_disp.png'),uv); hh=t.math('ADD',t.math('MULTIPLY',h,th),t.math('MULTIPLY',t.math('ADD',t.math('MULTIPLY',ring,.5),t.math('MULTIPLY',n3,.5)),t.math('SUBTRACT',.12,t.math('MULTIPLY',th,.10)))); hh=t.math('ADD',t.math('ADD',hh,t.math('MULTIPLY',li,.05)),t.math('MULTIPLY',le,.16)); bp=t.n.new('ShaderNodeBump'); bp.inputs['Distance'].default_value=.016; t.l.new(hh,bp.inputs['Height']); t.l.new(bp.outputs[0],p.inputs['Normal']); return m
@functools.lru_cache(1)
def bark_relief():
    from PIL import Image; return np.asarray(Image.open(os.path.join(T.CACHE,'bark_disp.png'))).astype(np.float32)/255
def wood_mesh(W,mats,name='wood',lens=(0,-1,0),fine=1.):
    """Branches as closed tubes. Trunk and limbs carry the relief of the scanned bark, flutes, knots with a sunken heart where limbs were lost, and roots that spread at the foot."""
    from scipy.ndimage import map_coordinates as Mc; m=F.Mesh(); r=np.random.default_rng(8); rk=np.random.default_rng(18)
    for C,R,_ in W:
        big=R.max(); k=int(np.clip(6+big*420*fine,5,72)) if big>.004 else 4
        if big<=.006 and fine<=1. and len(C)>6: q=np.r_[0:len(C)-1:2,len(C)-1]; C,R=C[q],R[q]
        if big>.05: # finer rings on trunk and limbs
            k=int(np.clip(big*1330,60,300)*max(fine,.2)); s=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(C,axis=0),axis=1))]); q=np.linspace(0,s[-1],max(len(C),int(s[-1]/((.0065 if big>.12 else .011)/max(fine,.2))))); C=np.stack([np.interp(q,s,C[:,j]) for j in range(3)],1); w=max(2,int(.045/(s[-1]/len(q)))); from scipy.ndimage import gaussian_filter1d as G1
            C=G1(C,w,axis=0,mode='nearest') if len(C)>4*w else C; R=np.interp(q,s,R)
        V,Fc,uv,N=F.tube(C,R,k,hint=lens); s=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(C,axis=0),axis=1))]); n=len(C); th=np.tile(np.arange(k)*2*math.pi/k,n); rr=np.repeat(R,k); v0=r.random(); a=np.abs(((th/math.pi+.5)%2)-1); U=a*math.pi*rr/1.6; v=np.repeat(s,k)/1.6+v0
        if big>.05:
            z=np.repeat(s,k); dn=rr*(.10*F.noise2(np.cos(th)*1.3+z*.8+7,np.sin(th)*1.3+z*1.3,71)+.05*F.noise2(np.cos(th)*3+z*4.,np.sin(th)*3+z*5,72)); X=V[:n*k]
            if fine>=.5: H=bark_relief(); h=len(H); dn=dn+(Mc(H,[((-v)%1)*h,(U%1)*h],order=1,mode='wrap')-.5)*.020*np.clip((rr-.03)/.09,0,1)
            for _q in range(int(rk.poisson(s[-1]*1.5))): # knots
                i0=int(rk.integers(0,n)); a0=rk.uniform(0,6.28); w=rk.uniform(.035,.080)*min(1,R[i0]/.12+.25); c0=C[i0]+N[i0*k+int(a0/6.283*k)%k]*R[i0]; d2=((X-c0)**2).sum(1)/w**2; dn=dn+w*(.42*np.exp(-d2*.9)-.34*np.exp(-d2*6.)+.05*np.sin(np.sqrt(d2)*11)*np.exp(-d2*1.3))
            if big>.2: base=np.exp(-np.maximum(X[:,2],0)/.22); dn=dn+rr*base*(.38+.42*np.maximum(0,np.cos(th*5+.8+np.sin(th*2)))**1.5)      # root flare
            V[:n*k]+=N*dn[:,None]
        up=np.concatenate([np.clip(N[:,2]*.7+.4,0,1),[0]]); U=np.append(U,0); v=np.append(v,s[-1]/1.6+v0); m.add(V,Fc,0,np.stack([U,v],1),None,np.stack([np.concatenate([np.clip(rr/.10,0,1),[0]]),up,0*U,0*U+1],1))
    return F.to_blender(m,name,mats,scale=1.,fan=False)
def rooted(W,gap=.03):
    """Only wood that still hangs on the trunk: when a limb is taken away to clear the view, everything that grew on it goes too."""
    from scipy.spatial import cKDTree; W=sorted(W,key=lambda w:-w[1].max()); left=list(W); on=[left.pop(0)]; new=on
    while new and left:
        kd=cKDTree(np.concatenate([w[0] for w in new])); rn=np.concatenate([w[1] for w in new]); d,i=kd.query(np.array([w[0][0] for w in left])); ok=d<rn[i]+gap; new=[w for w,o in zip(left,ok) if o]; left=[w for w,o in zip(left,ok) if not o]; on=on+new
    return on
def scatter_nodes(name,cols):
    """Geometry nodes: puts umbels from the given collections on points, by the attributes rot, scl, idx."""
    g=bpy.data.node_groups.new(name,'GeometryNodeTree'); g.interface.new_socket('Geometry',in_out='INPUT',socket_type='NodeSocketGeometry'); g.interface.new_socket('Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry'); N=g.nodes; L=g.links; i=N.new('NodeGroupInput'); o=N.new('NodeGroupOutput'); inst=N.new('GeometryNodeInstanceOnPoints'); ci=N.new('GeometryNodeCollectionInfo'); ci.inputs[0].default_value=cols; ci.inputs['Separate Children'].default_value=True; ci.inputs['Reset Children'].default_value=True
    def at(n,ty): a=N.new('GeometryNodeInputNamedAttribute'); a.data_type=ty; a.inputs[0].default_value=n; return a.outputs[0]
    L.new(i.outputs[0],inst.inputs['Points']); L.new(ci.outputs[0],inst.inputs['Instance']); inst.inputs['Pick Instance'].default_value=True; L.new(at('idx','INT'),inst.inputs['Instance Index']); L.new(at('rot','QUATERNION'),inst.inputs['Rotation']); L.new(at('scl','FLOAT'),inst.inputs['Scale']); L.new(inst.outputs[0],o.inputs[0]); return g
def points(name,P,Q,S,I,group,col):
    """P n,3 places; Q n,4 quaternions wxyz; S scale; I which child."""
    me=bpy.data.meshes.new(name); me.vertices.add(len(P)); me.vertices.foreach_set('co',np.asarray(P,np.float32).ravel()); a=me.attributes.new('rot','QUATERNION','POINT'); a.data.foreach_set('value',np.asarray(Q,np.float32).ravel()); a=me.attributes.new('scl','FLOAT','POINT'); a.data.foreach_set('value',np.asarray(S,np.float32)); a=me.attributes.new('idx','INT','POINT'); a.data.foreach_set('value',np.asarray(I,np.int32)); me.update(); o=bpy.data.objects.new(name,me); col.objects.link(o); md=o.modifiers.new('g','NODES'); md.node_group=group; return o
def quat(M):
    """Rotation matrices n,3,3 to quaternions wxyz."""
    from scipy.spatial.transform import Rotation; q=Rotation.from_matrix(M).as_quat(); return q[:,[3,0,1,2]]
def frames(z,rng,hang=False):
    """hang: x turns toward the pull of the earth, so that flower stalks bend the right way."""
    z=F.norm(z); h=rng.normal(0,1,z.shape); x=F.norm(np.cross(h,z))
    if hang: d=np.array([0,0,-1.])-z*(-z[:,2:3]); x=F.norm(np.where(np.linalg.norm(d,axis=1,keepdims=True)>.12,d+.10*h-z*((.10*h)*z).sum(1,keepdims=True),x)); x=F.norm(x-z*(x*z).sum(1,keepdims=True))
    return np.stack([x,np.cross(z,x),z],2)
def umbel_set(name,mats,seeds,hi,n,nst,hair,parent=None):
    """A collection of umbel variants. Hidden: only instances are seen."""
    c=bpy.data.collections.new(name); 
    @functools.lru_cache(None)
    def part(s,op): q=F.Mesh(); r=np.random.default_rng(s); F.flower(q,s+100,n,hi,op,nst=nst,hair=hair,age=r.random()*.8); return q.pack()
    pf=(lambda s,op: part(s,1.) if op==1. else part(s%6,.6)) if not hi else None
    for i,s in enumerate(seeds): me=F.to_blender(F.umbel(s,hi,n,pf,hair,nst=nst,tilt=F.TILT[i%3]),'%s_%02d'%(name,i),mats,fan=hi>0); c.objects.link(bpy.data.objects.new('%s_%02d'%(name,i),me))
    return c
# ------------------------------------------------------------ the twig at the hero flower
def twig_mat(name='twig'):
    """Young wood seen from a hand's width: grey film peeling in rings over red brown, pale corky pores, a little lichen."""
    m=mat(name); t=K.N2(m); uv=t.uvm('flat'); o=t.n.new('ShaderNodeTexCoord').outputs['Object']; r,g,b,a=t.attr(); s1=t.mapuvs(uv,(6.,900.,1)); ring=t.noise(1.,4.,.62,vec=s1); s2=t.mapuvs(uv,(14.,300.,1)); film=t.noise(1.,4.,.6,vec=s2); fine=t.noise(2600.,3.,.6,vec=o); mid=t.noise(420.,4.,.62,vec=o)
    c=t.mix(t.smooth(ring,.32,.66),(.050,.024,.017),(.130,.080,.056)); f=t.smooth(t.math('ADD',film,t.math('MULTIPLY',t.math('SUBTRACT',g,.5),.12)),.44,.58); c=t.mix(t.math('MULTIPLY',f,.82),c,t.mix(fine,(.20,.175,.155),(.36,.335,.31)))
    c=t.mix(b,c,t.mix(fine,(.30,.20,.12),(.50,.38,.25))); li=t.math('MULTIPLY',t.smooth(mid,.60,.66),t.smooth(t.noise(75.,2.,.5,vec=o),.52,.62)); c=t.mix(li,c,t.mix(fine,(.30,.35,.27),(.55,.60,.47))); c=t.mix(a,(.05,.03,.02),c) if False else c
    p=t.n['Principled BSDF']; t.l.new(c,p.inputs['Base Color']); t.l.new(t.math('SUBTRACT',.68,t.math('MULTIPLY',f,.24)),p.inputs['Roughness']); p.inputs['Specular IOR Level'].default_value=.4; h=t.math('ADD',t.math('ADD',t.math('MULTIPLY',ring,.45),t.math('MULTIPLY',f,.22)),t.math('ADD',t.math('MULTIPLY',li,.9),t.math('ADD',t.math('MULTIPLY',fine,.22),t.math('MULTIPLY',b,.5)))); bp=t.n.new('ShaderNodeBump'); bp.inputs['Distance'].default_value=2.2e-4; t.l.new(h,bp.inputs['Height']); t.l.new(bp.outputs[0],p.inputs['Normal']); return m
def twig_mesh(C,R,mats,name,k=72,ds=.00030,seed=3):
    """C,R in metres. Real relief: knots, bud scars, corky pores."""
    r=np.random.default_rng(seed); s=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(C,axis=0),axis=1))]); n=int(s[-1]/ds); q=np.linspace(0,s[-1],n); C=np.stack([np.interp(q,s,C[:,j]) for j in range(3)],1); R=np.interp(q,s,R)
    for j in range(3): f=np.fft.rfft(np.pad(C[:,j],(n//4,n//4),mode='reflect',reflect_type='odd')); fr=np.arange(len(f))/(1.5*s[-1]); C[:,j]=np.fft.irfft(f*np.exp(-(fr*.012)**2),n+2*(n//4))[n//4:n//4+n]
    V,Fc,uv,N=F.tube(C,R,k,hint=(0,1,0),cap=False); th=np.tile(np.arange(k)*2*math.pi/k,n); z=np.repeat(q,k)*1e3; rr=np.repeat(R,k)*1e3; cx,cy=np.cos(th),np.sin(th)
    d=.10*rr*F.noise2(cx*1.2+z*.05,cy*1.2+z*.07+9,81)+.045*rr*F.noise2(cx*2.6+z*.22,cy*2.6+z*.19,82)+.05*F.noise2(th*rr*.35,z*1.9,83)+.028*F.noise2(th*rr*.9,z*5.1,84); cork=np.zeros(len(V))
    for _ in range(int(s[-1]*1e3*.55)): # lenticels: lens shaped, across the twig, split along the middle
        z0=r.uniform(0,s[-1]*1e3); t0=r.uniform(0,2*math.pi); i0=int(np.clip((z0-1.2)/(s[-1]*1e3)*n,0,n-1)); i1=int(np.clip((z0+1.2)/(s[-1]*1e3)*n,1,n)); sl=slice(i0*k,i1*k); w=r.uniform(.5,1.5); h=r.uniform(.16,.34); u=((th[sl]-t0+math.pi)%(2*math.pi)-math.pi)*rr[sl]/w; v=(z[sl]-z0)/h; e=np.clip(1-u*u-v*v,0,1); d[sl]+=.24*e**.6-.16*np.exp(-(v/.22)**2)*e; cork[sl]=np.maximum(cork[sl],e**.5)
    q0=r.uniform(8,20)
    while q0<s[-1]*1e3: # rings of old bud scales
        g=np.exp(-((z-q0)/2.6)**2); d+=g*(.22+.16*np.sin(z*4.4+.8*np.sin(th*2)))*(rr/2.5); q0+=r.uniform(35,85)
    V=V+N*(d*1e-3)[:,None]; up=np.clip(N[:,2]*.5+.5,0,1); m=F.Mesh(); m.add(V,Fc,0,np.stack([th/(2*math.pi),z*1e-3],1),None,np.stack([np.clip(rr/100,0,1),up,cork,0*z+1],1)); return F.to_blender(m,name,mats,scale=1.)
# ------------------------------------------------------------ the whole tree
CACHE=T.CACHE
def tree_data(seed=4,**k):
    """Wood lines and flower places, kept on disk because growing takes 20 seconds."""
    fn=os.path.join(CACHE,'tree_%d.npz'%seed)
    if not os.path.exists(fn) or os.path.getmtime(fn)<os.path.getmtime(os.path.join(HERE,'tree.py')):
        W,p=TR.grow(seed,**k); n=np.array([len(w[0]) for w in W]); t=fn+'.%d.npz'%os.getpid(); np.savez(t,n=n,C=np.concatenate([w[0] for w in W]),R=np.concatenate([w[1] for w in W]),**{'p_'+q:v for q,v in p.items()}); os.replace(t,fn)
    z=np.load(fn); e=np.cumsum(z['n'])[:-1]; return list(zip(np.split(z['C'],e),np.split(z['R'],e),[0]*len(z['n']))),{q[2:]:z[q] for q in z.files if q.startswith('p_')}
def seats(p):
    """Where the foot of each umbel sits and which way it looks."""
    return p['c']+p['o']*(p['r']+.0072)[:,None],p['o']
def umbels(col,name,C,O,group,nvar,rng,scale=(.90,1.10)):
    if not len(C): return None
    O=F.norm(O); k=np.digitize(-O[:,2],(-.38,.36)); return points(name,C,quat(frames(O,rng,True)),rng.uniform(*scale,len(C)),3*rng.integers(0,nvar//3,len(C))+k,group,col)          # three kinds of umbel: from spurs that point up, sideways and down
def far_set(m=3,n=9,nst=11):
    """Whole spurs for everything beyond arm's length: one to four umbels round one short spur, for spurs that point up, sideways and down. One instance per spur keeps the memory of a full tree small."""
    c=bpy.data.collections.new('spur_far'); mats=K.flower_mats(None,far=True,name='far')
    @functools.lru_cache(None)
    def part(s,op): q=F.Mesh(); r=np.random.default_rng(s); F.flower(q,s+100,n,False,op,nst=nst,hair=False,age=r.random()*.8); return q.pack()
    pf=lambda s,op: part(s,1.) if op==1. else part(s%6,.6)
    for k in range(4):
        for tl in range(3):
            for v in range(m):
                r=np.random.default_rng(4000+k*100+tl*10+v); t=F.TILT[tl]; down=np.array([math.sqrt(1-t*t),0,t]); a=r.uniform(0,6.28); b=np.array([math.cos(a),math.sin(a),0]); z=np.array([0,0,1.]); q=F.Mesh()
                for u,g in enumerate((0,1.15,-1.25,2.4)[:k+1]):
                    g=g+r.normal(0,.2)*(u>0); o=F.norm(z*math.cos(g)+np.cross(b,z)*math.sin(g)+b*r.normal(.1,.35)*(u>0)); x=F.norm(down-o*(o@down)); q.put(F.umbel(100+k*37+tl*11+v*3+u*7,False,n,pf,False,nst=nst,tilt=float(np.clip(o@down,-.99,.99))),np.stack([x,np.cross(o,x),o],1),(o-z)*10.7+b*r.normal(0,6.)*(u>0))
                name='spur_far_%02d'%(k*3*m+tl*m+v); c.objects.link(bpy.data.objects.new(name,F.to_blender(q,name,mats,fan=False)))
    return c
def spur_ids(p): return np.cumsum(np.r_[True,np.linalg.norm(np.diff(p['c'],axis=0),axis=1)>.02])-1
def spurs(col,name,C,O,sid,group,rng,scale=(1.,1.2),m=3):
    """One instance for all umbels of a spur."""
    if not len(C): return None
    s,first,cnt=np.unique(sid,return_index=True,return_counts=True); P=C[first]; O=F.norm(O[first]); t=np.digitize(-O[:,2],(-.38,.36)); k=np.minimum(cnt,4)-1; return points(name,P,quat(frames(O,rng,True)),rng.uniform(*scale,len(P)),k*3*m+t*m+rng.integers(0,m,len(P)),group,col)
def asset(fn,assets,seed=4):
    """Writes the reusable tree: collection "cherry_tree", foot of the trunk at the origin, metres, textures linked by path."""
    bpy.ops.wm.read_factory_settings(use_empty=True); K.clear(); c=bpy.data.collections.new('cherry_tree'); bpy.context.scene.collection.children.link(c); W,p=tree_data(seed); o=bpy.data.objects.new('cherry_wood',wood_mesh(W,[bark_mat(assets)],fine=.55)); c.objects.link(o); U=far_set(); C,O=seats(p); spurs(c,'cherry_blossom',C,O,spur_ids(p),scatter_nodes('blossom_far',U),np.random.default_rng(3)); bpy.ops.wm.save_as_mainfile(filepath=fn,compress=True); return len(C)
def load(fn):
    """The stored tree as a collection, ready for instances."""
    with bpy.data.libraries.load(fn) as (a,b): b.collections=['cherry_tree']
    return b.collections[0]
def place(col,tree,x,y,z=0.,rot=0.,scale=1.):
    """Puts the stored tree at x,y,z."""
    o=bpy.data.objects.new('cherry',None); o.instance_type='COLLECTION'; o.instance_collection=tree; o.location=(x,y,z); o.rotation_euler=(0,0,rot); o.scale=(scale,)*3; col.objects.link(o); return o
# ------------------------------------------------------------ ground
def lawn(col,assets,x0,x1,y0,y1,z,rng,trunks,dens=1.):
    """Real grass blades in one metre tiles, dry blades between, and fallen petals that lie thickest under the crowns."""
    c=bpy.data.collections.new('grass_tiles'); src=[]
    for a,names in (('grass_bermuda_01',['medium_%s'%q for q in 'abcdef']+['small_%s'%q for q in 'abcdef']+['dead_a','dead_b','flattened_a','seedling_b']),('grass_medium_01',['mid_a_LOD2','mid_b_LOD2','mid_c_LOD2','small_a_LOD2','small_b_LOD2','tiny_a_LOD0','tiny_e_LOD0'])):
        with bpy.data.libraries.load(os.path.join(assets,a,a+'.blend')) as (A,B): B.objects=[a+'_'+q for q in names if a+'_'+q in A.objects]
        src.append([o.data for o in B.objects])
    def arr(me): n=len(me.vertices); V=np.empty(n*3); me.vertices.foreach_get('co',V); L=np.empty(len(me.loops),int); me.loops.foreach_get('vertex_index',L); u=np.empty(len(L)*2); me.uv_layers[0].data.foreach_get('uv',u); s=np.empty(len(me.polygons),int); me.polygons.foreach_get('loop_start',s); t=np.empty(len(me.polygons),int); me.polygons.foreach_get('loop_total',t); return V.reshape(-1,3),L,u.reshape(-1,2),s,t
    P=[[arr(m) for m in q] for q in src]; mats=[grass_mat(src[0][0].materials[0],assets,'grass_bermuda_01'),grass_mat(src[1][0].materials[0],assets,'grass_medium_01')]
    for v in range(5):
        VV=[];LL=[];UU=[];SS=[];TT=[];MM=[];nv=0;nl=0
        for k,num,sc in ((0,int(2600*dens),(.55,1.05)),(1,int(190*dens),(.34,.66))):
            for _ in range(num):
                V,L,u,s,t=P[k][int(rng.integers(len(P[k])))]; q=rng.uniform(*sc); a=rng.uniform(0,6.28); M=F.rotz(a)*q; V=V@M.T+[rng.uniform(-.52,.52),rng.uniform(-.52,.52),rng.uniform(-.008,0)]; V[:,:2]+=np.maximum(V[:,2:3],0)*rng.normal(0,.35,2); VV.append(V);LL.append(L+nv);UU.append(u);SS.append(s+nl);TT.append(t);MM.append(np.full(len(s),k)); nv+=len(V); nl+=len(L)
        VV,LL,UU,SS,TT,MM=map(np.concatenate,(VV,LL,UU,SS,TT,MM)); me=bpy.data.meshes.new('grass%d'%v); me.vertices.add(nv); me.vertices.foreach_set('co',VV.astype(np.float32).ravel()); me.loops.add(nl); me.loops.foreach_set('vertex_index',LL.astype(np.int32)); me.polygons.add(len(SS)); me.polygons.foreach_set('loop_start',SS.astype(np.int32)); [me.materials.append(m) for m in mats]; me.polygons.foreach_set('material_index',MM.astype(np.int32)); me.polygons.foreach_set('use_smooth',np.ones(len(SS),bool)); l=me.uv_layers.new(name='UVMap'); l.uv.foreach_set('vector',UU.astype(np.float32).ravel()); me.update(calc_edges=True); c.objects.link(bpy.data.objects.new('grass%d'%v,me))
    gx,gy=[q.ravel() for q in np.meshgrid(np.arange(x0+.5,x1-1),np.arange(y0+.5,y1-1),indexing='ij')]; n=len(gx); C=np.stack([gx,gy,np.full(n,z)],1); th=rng.integers(0,4,n)*math.pi/2; sc=rng.uniform(.88,1.18,n)
    # the last metre is grown from small tufts and ends where the ground lets it, not along a ruler
    k=int((x1-x0)*22); ex=rng.uniform(x0,x1,k); ey=y1-1.05+1.05*rng.random(k)**.8; end=y1-.05-.16*(.5+F.noise2(ex*.8,0*ex+3,95))-.11*(.5+F.noise2(ex*3.1,0*ex+5,96)); kp=ey<end-.17; ex,ey=ex[kp],ey[kp]; k=len(ex); C=np.concatenate([C,np.stack([ex,ey,np.full(k,z-.003)],1)]); th=np.concatenate([th,rng.uniform(0,6.28,k)]); sc=np.concatenate([sc,rng.uniform(.34,.60,k)]); n+=k
    points('lawn',C,np.stack([np.cos(th/2),0*th,0*th,np.sin(th/2)],1),sc,rng.integers(0,5,n),scatter_nodes('grass_nodes',c),col)
    # soil and thatch under the blades
    A=F.Mesh(); A.add([(x0,y0,z-.004),(x1,y0,z-.004),(x1,y1,z-.004),(x0,y1,z-.004)],[(0,1,2,3)]); s=mat('soil'); t=K.N2(s); o=t.n.new('ShaderNodeNewGeometry').outputs['Position']; t.l.new(t.mix(t.noise(38.,6.,.72,vec=o),(.034,.026,.015),(.165,.128,.066)),t.n['Principled BSDF'].inputs['Base Color']); t.n['Principled BSDF'].inputs['Roughness'].default_value=1.; col.objects.link(bpy.data.objects.new('soil',F.to_blender(A,'soil',[s],scale=1.)))
def grass_mat(m0,assets,a):
    """Blade photographs from the scan, with light passing through the blades."""
    m=mat('g_'+a); t=K.N2(m); d=[]
    for r,_,fs in os.walk(os.path.join(assets,a)): d+=[os.path.join(r,f) for f in fs]
    f=lambda k:next((q for q in sorted(d) if k in os.path.basename(q)),None); uv=t.n.new('ShaderNodeUVMap').outputs[0]; c=t.tex(f('_diff'),uv,data=False); al=f('_alpha'); oi=t.n.new('ShaderNodeObjectInfo').outputs['Random']; g=t.n.new('ShaderNodeNewGeometry').outputs['Position']; bw=t.n.new('ShaderNodeRGBToBW'); t.l.new(c,bw.inputs[0]); straw=t.mul(t.math('ADD',.045,t.math('MULTIPLY',bw.outputs[0],1.25)),(1.22,.98,.56)); c=t.mix(t.math('MULTIPLY',t.smooth(t.math('ADD',t.math('MULTIPLY',t.noise(.55,4.,.6,vec=g),.75),t.math('MULTIPLY',oi,.25)),.30,.62),.72),t.mul(c,(.85,1.02,.62)),straw); tr=t.mul(c,(.75,.95,.35)); c=t.mul(c,(.72,.74,.62)); t.tissue(c,tr,None,1.22,.62); 
    if al: out=t.n['Material Output']; sh=out.inputs[0].links[0].from_socket; tp=t.n.new('ShaderNodeBsdfTransparent'); mx=t.n.new('ShaderNodeMixShader'); t.l.new(t.tex(al,uv),mx.inputs[0]); t.l.new(tp.outputs[0],mx.inputs[1]); t.l.new(sh,mx.inputs[2]); t.l.new(mx.outputs[0],out.inputs[0])
    return m
def loose_parts(n=9,nvar=14,seed=300):
    """Single petals that lie on the grass or fall: cupped like a small spoon, no two alike."""
    o=[]
    for i in range(nvar): m=F.Mesh(); f=F.Form(seed+i); r=np.random.default_rng(900+i); f.cru*=1.2; f.fold*=1.3; f.kx=float(r.uniform(.06,.15)); f.b1=float(r.uniform(.15,.75)); f.b2=float(r.uniform(-.1,.5)); k=i%F.NP; sh=F.shape(k); F.petal(m,k,f,n,0,0,0,rim=n>14,rnd=(i*.37)%1); P=m.pack(); P['V']=(P['V']-np.array([0,F.RB+.5*sh.L,P['V'][:,2].mean()])).astype(np.float32); o.append(P)
    return o
def loose(mats,n=9,nvar=14,seed=300):
    c=bpy.data.collections.new('loose_petals')
    for i,P in enumerate(loose_parts(n,nvar,seed)): c.objects.link(bpy.data.objects.new('loose%02d'%i,F.to_blender(P,'loose%02d'%i,mats)))
    return c
def drifts(P,mats,nvar=24,seed=5):
    """Fallen petals as they lie together: six of a kind in a hand's breadth. P: the single petals."""
    c=bpy.data.collections.new('petal_drifts'); r=np.random.default_rng(seed)
    for i in range(nvar):
        m=F.Mesh(); flat=i>=nvar//2; q=r.normal(0,1,(6,2))*(26,26) if not flat else np.stack([np.sort(r.uniform(-95,95,6)),r.normal(0,5.,6)],1)
        for k in range(6): z=F.norm(r.normal(0,1,3)*(.07 if flat else .30)+[0,0,1.])*(-1 if r.random()<.4 else 1); m.put(P[int(r.integers(len(P)))],F.frame_from(z,r.normal(0,1,3))@F.rotz(r.uniform(0,6.28)),(*q[k],3.+1.2*k*flat if flat else r.beta(1.3,2.6)*36+6),r.uniform(.80,1.08))
        c.objects.link(bpy.data.objects.new('drift%02d'%i,F.to_blender(m,'drift%02d'%i,mats)))
    return c
def fallen(col,P,mats,x0,x1,y0,y1,z,rng,trunks,n=6500):
    """Petals on the ground: thick under the crown, in drifts where the wind has pushed them together, in a line along the edge of the lawn. They lie flat or lean on the blades and have sunk between them. n: groups of six."""
    U=drifts(P,mats); nv=len(U.objects)//2; Q=np.stack([rng.uniform(x0,x1,n*20),rng.uniform(y0,y1,n*20)],1); w=np.full(len(Q),.03); N2=F.noise2
    for tx,ty in trunks: r=np.hypot(Q[:,0]-tx,Q[:,1]-ty); w=np.maximum(w,np.exp(-(r/5.4)**3))
    d=np.clip(.42+1.7*N2(Q[:,0]*.75,Q[:,1]*.75,92)+1.2*N2(Q[:,0]*2.6,Q[:,1]*2.6,93)+.7*N2(Q[:,0]*8.5,Q[:,1]*8.5,94),0,2.)**2.1; w=w*(.02+d)*(y1-Q[:,1]>.22); Q=Q[rng.choice(len(Q),n,False,w/w.sum())]; a=rng.uniform(0,6.28,n); C=np.column_stack([Q,np.full(n,z)]); I=rng.integers(0,nv,n)
    k=int((x1-x0)*9); ex=rng.uniform(x0,x1,k); ex=ex[rng.random(k)<np.clip(.25+1.6*N2(ex*1.9,ex*0+2,97),.04,1)*np.exp(-(np.abs(ex-trunks[0][0])/8.)**2)**.5]; k=len(ex); C=np.concatenate([C,np.column_stack([ex,y1+.05+rng.normal(0,.035,k),np.full(k,z)])]); a=np.concatenate([a,rng.normal(0,.16,k)+math.pi*rng.integers(0,2,k)]); I=np.concatenate([I,nv+rng.integers(0,nv,k)])          # swept against the kerb
    return points('fallen',C,np.stack([np.cos(a/2),0*a,0*a,np.sin(a/2)],1),rng.uniform(.9,1.1,len(C)),I,scatter_nodes('b4',U),col)
def plain(col,z,x0=-15,x1=17,y0=-9,y1=14):
    """Lawn as one flat tone, for the seconds when it is only a soft blur."""
    A=F.Mesh(); A.add([(x0,y0,z),(x1,y0,z),(x1,y1,z),(x0,y1,z)],[(0,1,2,3)]); s=mat('blurred_lawn'); t=K.N2(s); o=t.n.new('ShaderNodeNewGeometry').outputs['Position']; t.l.new(t.mix(t.noise(1.3,3.,.6,vec=o),(.020,.034,.003),(.050,.066,.012)),t.n['Principled BSDF'].inputs['Base Color']); t.n['Principled BSDF'].inputs['Roughness'].default_value=1.; col.objects.link(bpy.data.objects.new('lawn_blur',F.to_blender(A,'lawn_blur',[s],scale=1.)))
