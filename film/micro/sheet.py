import sys,os;from PIL import Image,ImageDraw
# sheet.py OUT COLS WIDTH files...
o,c,w=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]);fs=sys.argv[4:];ims=[Image.open(f) for f in fs];h=ims[0].height*w//ims[0].width;r=-(-len(fs)//c)
S=Image.new('RGB',(c*(w+4),r*(h+4)),(20,20,20));d=ImageDraw.Draw(S)
for i,(f,m) in enumerate(zip(fs,ims)):
    x,y=(i%c)*(w+4),(i//c)*(h+4);S.paste(m.resize((w,h),3) if m.width!=w else m,(x,y));d.text((x+4,y+3),'%.2fs'%(int(os.path.basename(f)[:5])/24),fill=(255,255,255))
S.save(o)
