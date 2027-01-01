"""Six car shapes seen from straight above, 5 cm a cell: height and what is there (0 nothing 1 paint 2 glass 3 trim and tyres 4 lamps). Nose points to +x.
From the plain unmarked cars of the vegas part (models under CC BY 4.0, credited in film/vegas/data/assets.csv). Writes prep/car_tops.npz, which is in the checkout, so this is only needed to make it again."""
import os,sys,numpy as np; H=os.path.dirname(os.path.abspath(__file__)); D=np.load(os.path.join(H,'..','..','vegas','data','cars.npz') if len(sys.argv)<2 else sys.argv[1]); m=.05; o={}
for c in ('suv','sedan','sedan80','sedan83','crew','pickup'):
    V=D[c+'_v'].astype(float)/8000; T=D[c+'_t'].astype(int); K=D[c+'_k']; w=np.ceil((np.ptp(V[:,0])+.2)/m).astype(int); h=np.ceil((np.ptp(V[:,1])+.2)/m).astype(int); x0,y0=V[:,0].min()-.1,V[:,1].min()-.1; Z=np.zeros((h,w)); C=np.zeros((h,w),np.uint8)
    P=V[T]; A,B,E=P[:,0],P[:,1],P[:,2]; n=np.ceil(np.maximum(np.hypot(*(B-A)[:,:2].T),np.hypot(*(E-A)[:,:2].T))/m*1.6).astype(int)+1
    for k in np.unique(np.minimum(n,120)):
        s=np.minimum(n,120)==k; a,b=np.meshgrid(np.arange(k+1)/k,np.arange(k+1)/k); q=a+b<=1.0001; a,b=a[q],b[q]; Q=A[s][:,None]+(B-A)[s][:,None]*a[None,:,None]+(E-A)[s][:,None]*b[None,:,None]; kk=np.repeat(K[s],len(a)); Q=Q.reshape(-1,3); i=((Q[:,1]-y0)/m).astype(int); j=((Q[:,0]-x0)/m).astype(int); r=np.argsort(Q[:,2],kind='stable'); i,j,z,kk=i[r],j[r],Q[r,2],kk[r]; np.maximum.at(Z,(i,j),z); t=z>=Z[i,j]-.012; C[i[t],j[t]]=np.array([1,2,3,4,3])[kk[t]]
    o[c+'_z']=np.round(Z*100).astype(np.uint8); o[c+'_c']=C; print(c,Z.shape,Z.max(),np.bincount(C.ravel(),minlength=5))
np.savez_compressed(os.path.join(H,'car_tops.npz'),**o)
