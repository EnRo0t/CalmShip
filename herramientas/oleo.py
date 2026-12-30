"""Convierte una foto vertical en un retrato al óleo con la paleta de la cabina.

  python3 herramientas/oleo.py foto.jpeg retrato.jpg          una foto
  python3 herramientas/oleo.py --juego f1.jpeg f2.jpeg ...    rehace barco-retratos.js entero,
                                                              de más a menos energía
Necesita numpy, scipy y Pillow. Cada foto tarda unos segundos.
"""
import base64,io,os,sys
import numpy as np
from concurrent.futures import ProcessPoolExecutor
from PIL import Image,ImageOps
from scipy import ndimage as nd
W,H=600,800
LUZ=np.array([.3,.59,.11],np.float32)
yy,xx=np.mgrid[0:H,0:W].astype(np.float32)
def G(x,s): return nd.gaussian_filter(x,(s,s,0) if x.ndim==3 else s)
def orient(a,s=4):   # dirección de la pincelada y cuánto manda, con el tensor de estructura
    l=a@LUZ; gx,gy=nd.sobel(l,1),nd.sobel(l,0)
    E,F,K=G(gx*gx,s),G(gx*gy,s),G(gy*gy,s)
    return .5*np.arctan2(2*F,E-K)+np.pi/2, np.sqrt((E-K)**2+4*F*F)/(E+K+1e-5)
def kuwahara(a,r,th,an,q=9):   # Kuwahara anisótropo: 8 sectores estirados a lo largo de la pincelada
    n=8; el=1+an*1.1; c,s=np.cos(th),np.sin(th); m=np.zeros((n,H,W,3),np.float32); v=np.zeros((n,H,W,3),np.float32); w=np.zeros(n,np.float32)
    step=max(1,r//4)
    for dy in range(-r,r+1,step):
        for dx in range(-r,r+1,step):
            d=np.hypot(dx,dy)/r
            if d>1: continue
            g=np.exp(-2*d*d); u,t=dx*el,dy/el
            X=np.clip(np.rint(xx+u*c-t*s),0,W-1).astype(int); Y=np.clip(np.rint(yy+u*s+t*c),0,H-1).astype(int); p=a[Y,X]
            ang=np.arctan2(dy,dx)
            for k in range(n):
                f=1/n if d==0 else max(0,np.cos(ang-k*2*np.pi/n))**6
                if f<.02: continue
                m[k]+=p*g*f; v[k]+=p*p*g*f; w[k]+=g*f
    m/=w[:,None,None,None]; v=np.abs(v/w[:,None,None,None]-m*m); sd=np.sqrt(v.sum(-1))
    k=1/(1+(255*sd/3)**(q/2)); k/=k.sum(0)+1e-12
    return (m*k[...,None]).sum(0)
def lic(n,th,L):   # ruido arrastrado a lo largo de la pincelada: las cerdas
    c,s=np.cos(th),np.sin(th); o=np.zeros_like(n)
    for t in range(-L,L+1): o+=nd.map_coordinates(n,[yy+t*s,xx+t*c],order=1,mode='reflect')
    return o/(2*L+1)
def oleo(src):
    im=ImageOps.fit(ImageOps.exif_transpose(Image.open(src)).convert('RGB'),(W,H),Image.LANCZOS,centering=(.5,.35))
    a=np.asarray(im).astype(np.float32)/255; rng=np.random.default_rng(7)
    th,an=orient(a,5); big=kuwahara(a,12,th,an); th2,an2=orient(a,2.5); fine=kuwahara(a,5,th2,an2)
    # detalle fino en ojos, nariz y boca; pincelada suelta en ropa y fondo
    face=np.exp(-(((xx-W*.5)/(W*.27))**2+((yy-H*.43)/(H*.25))**2)**2)[...,None]
    p=big*(1-face)+fine*face; p=np.clip(p+.55*(p-G(p,3)),0,1)
    # paleta de la cabina: sombras pardas, luces de farol
    l=(p@LUZ)[...,None]; p=l+(p-l)*1.12
    l3=np.clip((l-.05)/.9,0,1); l3=l3*l3*(3-2*l3); p=p*(.35+.65*l3)/(.35+.65*l+1e-3)*.97
    p=p*np.array([1.05,.93,.76],np.float32)+np.array([.040,.022,.010],np.float32)*(1-l)
    # bordes en penumbra y fondo de madera (anaranjado) más oscuro, para que destaque la cara
    oval=((xx-W*.5)/(W*.46))**2+((yy-H*.50)/(H*.52))**2
    o=G(a,3); sat=1-o[...,2]/(o[...,0]+1e-3); wood=G(np.clip((sat-.50)/.14,0,1)*(1-np.exp(-(((xx-W*.5)/(W*.25))**2+((yy-H*.42)/(H*.30))**2)**3)),4)
    v=(1-.86*np.clip((oval-.40)/1.15,0,1))*(1-.42*wood); p=p*v[...,None]+np.array([.030,.016,.008],np.float32)
    # relieve del óleo, con luz desde arriba a la izquierda, y trama del lienzo
    smooth=np.where(an>.25,th,.9+.8*np.sin(xx/90+1)*np.cos(yy/110))
    hgt=lic(rng.random((H,W)).astype(np.float32),G(smooth,1),9); hgt=(hgt-hgt.mean())/hgt.std()
    hgt=hgt*.5+3*(p@LUZ); rel=nd.sobel(hgt,0)*.6+nd.sobel(hgt,1)*.4
    p*=(1-np.clip(rel*.022,-.13,.13))[...,None]; p*=(1+.025*np.sin(xx*2.1)*np.sin(yy*2.1))[...,None]
    b=io.BytesIO(); Image.fromarray((np.clip(p,0,1)*255).astype(np.uint8)).resize((480,640),Image.LANCZOS).save(b,'JPEG',quality=86)
    return b.getvalue()
if __name__=='__main__':
    A=sys.argv[1:]
    if len(A)>1 and A[0]=='--juego':
        with ProcessPoolExecutor(min(len(A)-1,os.cpu_count() or 1)) as ex: out=list(ex.map(oleo,A[1:]))
        dst=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','barco-retratos.js')
        open(dst,'w').write('// Retratos al óleo de la cabina, de más a menos energía\nwindow.RETRATOS=[\n'+',\n'.join('"data:image/jpeg;base64,'+base64.b64encode(x).decode()+'"' for x in out)+'\n];\n')
    elif len(A)==2: open(A[1],'wb').write(oleo(A[0]))
    else: sys.exit(__doc__)
