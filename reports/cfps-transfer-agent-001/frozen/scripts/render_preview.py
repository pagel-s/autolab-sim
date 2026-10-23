"""Pillow engineering preview of exported USD faces. No robot is implied."""
from PIL import Image, ImageDraw, ImageFont
from pathlib import Path
import math,json
import numpy as np
root=Path(__file__).resolve().parents[1]
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def sub(a,b):return [x-y for x,y in zip(a,b)]
def norm(a):
 length=math.sqrt(dot(a,a));return [x/length for x in a]
def cross(a,b):return [a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]]
for kind in ['materials','biology']:
 eye=[3,-4,3];target=[0,0,1.1];forward=norm(sub(target,eye));right=norm(cross(forward,[0,0,1]));up=cross(right,forward)
 pixels=np.zeros((1100,1400,3),dtype=np.uint8);pixels[:]=(234,239,244);zbuffer=np.full((1100,1400),np.inf)
 faces=json.loads((root/'reports'/f'{kind}-geometry.json').read_text());faces.sort(key=lambda f:sum(dot(sub(p,eye),forward) for p in f['points'])/len(f['points']),reverse=True)
 for f in faces:
  pts=f['points'];coords=[];depths=[]
  for p in pts:
   v=sub(p,eye);depth=dot(v,forward);depths.append(depth);coords.append((700+1500*dot(v,right)/depth,550-1500*dot(v,up)/depth))
  normal=cross(sub(pts[1],pts[0]),sub(pts[2],pts[0]));length=math.sqrt(dot(normal,normal));shade=.65+.35*abs(dot(normal, norm([1,-2,3])))/max(length,1e-9)
  color=tuple(int(255*c*shade) for c in f['color'])
  for j in range(1,len(coords)-1):
   ids=[0,j,j+1];tri=np.array([coords[i] for i in ids]);zs=np.array([depths[i] for i in ids]);xmin=max(0,int(tri[:,0].min()));xmax=min(1399,int(tri[:,0].max())+1);ymin=max(0,int(tri[:,1].min()));ymax=min(1099,int(tri[:,1].max())+1)
   if xmin>xmax or ymin>ymax:continue
   xx,yy=np.meshgrid(np.arange(xmin,xmax+1)+.5,np.arange(ymin,ymax+1)+.5);a,b,c=tri
   denom=(b[1]-c[1])*(a[0]-c[0])+(c[0]-b[0])*(a[1]-c[1])
   if abs(denom)<1e-9:continue
   u=((b[1]-c[1])*(xx-c[0])+(c[0]-b[0])*(yy-c[1]))/denom;v=((c[1]-a[1])*(xx-c[0])+(a[0]-c[0])*(yy-c[1]))/denom;w=1-u-v
   depth=1/(u/zs[0]+v/zs[1]+w/zs[2]);region=zbuffer[ymin:ymax+1,xmin:xmax+1];mask=(u>=0)&(v>=0)&(w>=0)&(depth<region);region[mask]=depth[mask];pixels[ymin:ymax+1,xmin:xmax+1][mask]=color
 image=Image.fromarray(pixels);draw=ImageDraw.Draw(image)
 draw.text((38,30),kind.upper()+' LAB | USD GEOMETRY PREVIEW',fill=(20,40,60),font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',26))
 draw.text((38,1050),'Engineering prototype • robot mount only • not a physics validation or photorealistic render',fill=(45,65,85),font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',18))
 image.save(root/'reports'/f'{kind}-preview.png')
