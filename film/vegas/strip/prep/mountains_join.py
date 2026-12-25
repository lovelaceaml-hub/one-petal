# joins the tiles of the ranges
import numpy as np,cv2,rasterio; from common import *
Z=np.vstack([np.hstack([rasterio.open(S+f'dem_{i}_{j}.tif').read(1) for i in range(6)]) for j in range(4,-1,-1)]); print(Z.shape,Z.min(),Z.max())
C=np.vstack([np.hstack([cv2.imread(S+f'mn_{i}_{j}.jpg') for i in range(4)]) for j in range(3,-1,-1)]); print(C.shape)
cv2.imwrite(S+'look_mountains_join_m.png',np.hstack([cv2.resize(C,(900,1000),interpolation=cv2.INTER_AREA),cv2.applyColorMap((np.clip((Z-500)/3000,0,1)*255).astype('u1'),2)[::4,::4][:1000,:900] if False else cv2.cvtColor(cv2.resize((np.clip((Z-400)/3200,0,1)*255).astype('u1'),(900,1000)),cv2.COLOR_GRAY2BGR)]))
np.savez(S+'mtn.npz',z=Z.astype('f4'),c=C)
