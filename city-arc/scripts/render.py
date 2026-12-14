"""Offline landscape film assembly. Run with --proof before rendering."""
from pathlib import Path
import os
import argparse
from functools import lru_cache
import json
import math
import shutil
import subprocess as sp
import tempfile
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops, ImageOps
from city import CUTS, load
from score import write as write_score

LZ=Image.Resampling.LANCZOS
@lru_cache(None)
def fonts():
    root=Path(os.getenv('WINDIR','C:/Windows'))/'Fonts'
    options=[os.getenv('CITY_ARC_CJK'),
        '/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc',
        '/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc',
        '/System/Library/Fonts/Supplemental/Songti.ttc',
        '/System/Library/Fonts/PingFang.ttc',str(root/'simhei.ttf'),str(root/'msyhbd.ttc')]
    c=next((f for f in options if f and Path(f).is_file()),None)
    if c is None and shutil.which('fc-match'):
        fc=sp.check_output(['fc-match','-f','%{file}','serif:lang=zh-cn'],text=True).strip()
        if fc and Path(fc).exists():c=fc
    if not c: raise SystemExit('找不到中文字体，请将 CITY_ARC_CJK 指向可用的中文 TTF、OTF 或 TTC 字体')
    ix=2 if 'Noto' in c and 'CJK' in c and c.endswith('.ttc') else 0
    probe=ImageFont.truetype(c,32,index=ix)
    if bytes(probe.getmask('城'))==bytes(probe.getmask('山')):
        raise SystemExit('当前字体不支持中文，请通过 CITY_ARC_CJK 指定中文字体')
    en=next((str(f) for f in ('/usr/share/fonts/truetype/liberation/LiberationSerif-Regular.ttf',
        '/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf',
        '/System/Library/Fonts/Supplemental/Times New Roman.ttf',root/'times.ttf') if Path(f).is_file()),c)
    return c,ix,en

def locate(folder,key):
    for ext in ('.png','.jpg','.webp','.jpeg','.PNG','.JPG'):
        p=folder/(key+ext)
        if p.is_file():return p

def read_image(p):
    with Image.open(p) as im:
        return ImageOps.exif_transpose(im).convert('RGB')

def photo(images,i):
    one=locate(images,f'{i+1:02d}')
    if one:
        im=read_image(one)
    elif i:
        k=(i-1)//3+1
        idx=(i-1)%3
        key=f'strip-{k:02d}'
        strip=locate(images,key)
        if not strip:raise FileNotFoundError(f'缺少 {key}.png 或单张 {i+1:02d}.png')
        im=read_image(strip)
        if im.height<im.width*1.34:raise ValueError(f'{key} 必须是三张上下等分的竖图')
        im=im.crop((1,round(im.height*idx/3)+3,im.width-1,round(im.height*(idx+1)/3)-3))
    else:
        raise FileNotFoundError('缺少 images/01.png')
    if im.width<800 or im.width/im.height<1.2:
        raise ValueError(f'第 {i+1} 镜需要至少 800 像素宽的横图')
    return im

def smooth(t):
    x=min(1,max(0,t))
    return x*x*(3-2*x)

def lettering(txt,cn,pt,max_width,tracking,ink):
    c,ix,en=fonts()
    factor=2
    size=int(pt*factor)
    while True:
        ft=ImageFont.truetype(c if cn else en,size,index=ix if cn else 0)
        widths=[ft.getlength(ch) for ch in txt]
        width=sum(widths)+(len(txt)-1)*tracking*factor
        if width<=max_width*factor:break
        size-=1
        if size<12:raise ValueError('字幕太长')
    canvas=Image.new('RGBA',(int(width+size*.7),int(size*2)))
    d=ImageDraw.Draw(canvas)
    x=size*.33
    for char,advance in zip(txt,widths):
        d.text((round(x+advance/2),size),char,font=ft,anchor='mm',fill=ink)
        x+=advance+tracking*factor
    if canvas.getbbox() is None:raise ValueError('字幕不可见')
    canvas=canvas.crop(canvas.getbbox())
    return canvas.resize((max(1,canvas.width//2),max(1,canvas.height//2)),LZ)

def brush(path,width):
    im=read_image(path)
    alpha=im.getchannel('R').point(lambda x:max(0,min(255,(x-14)*2)))
    if not alpha.getbbox():raise ValueError('片名素材需要金色字和纯黑底')
    im.putalpha(alpha)
    im=im.crop(alpha.getbbox())
    target=min(width/im.width,width*.298/im.height)
    return im.resize((round(target*im.width),round(target*im.height)),LZ)

def caption(root,row,i,w,h):
    hero=i in (1,27)
    left=row.get('align','center')
    light=not row.get('dark_text',False)
    center=dict(left=.292,center=.5,right=.708)[left]
    limit=w*(.83 if center==.5 else .495)
    width=int(w*(.49 if center==.5 else .402))
    title=locate(root/'images','title')
    if hero and title:
        chinese=brush(title,width)
    else:
        ink='#ffdc97' if hero else '#fff7e5' if light else '#382306'
        chinese=lettering(row['zh'],True,h*(.156 if hero else .076),width if hero else limit,h*.012,ink)
    local=any(ord(c)>0x2e7f for c in row['en'])
    english=lettering(row['en'],local,h*(.042 if local else .029 if hero else .027),limit,h*(.0071 if hero else .004),
                      '#ffebc9' if hero else '#fff7e5' if light else '#3a260e')
    separation=round(h*(.034 if hero else .024))
    margin=round(h*.026)
    stack=Image.new('RGBA',(max(chinese.width,english.width)+2*margin,
                      chinese.height+english.height+separation+2*margin))
    stack.alpha_composite(chinese,((stack.width-chinese.width)//2,margin))
    stack.alpha_composite(english,((stack.width-english.width)//2,margin+chinese.height+separation))
    shade=Image.new('RGBA',stack.size,(0,0,0,0) if light else (255,232,174,0))
    alpha=stack.getchannel('A')
    shade.putalpha(alpha.filter(ImageFilter.GaussianBlur(h*.004)).point(lambda z: min(222,z*1.8)))
    shade.alpha_composite(stack)
    height=row.get('height',.244 if hero else .217)
    x,y=round(w*center-shade.width/2),max(0,round(h*height-shade.height/2))
    if x<0 or x+shade.width>w or y+shade.height>h*.51:
        raise ValueError(f'请调整第 {i+1} 镜的字幕位置或长度')
    return shade,x,y

def atmosphere(i,row,t,elapsed,w):
    # Motion is computed on a small light buffer. All type and photography stay at output resolution.
    s=640
    th=360
    effect=row['effect']
    height=row.get('bend',.10)
    arc=lambda x: .513+height*(2*x-1)**2
    u=np.arange(s,dtype='f')[None,:]/s
    v=np.arange(th,dtype='f')[:,None]/th
    dist=v-arc(u)
    progress=(1-t if i%3==1 else t)
    px=.034+.932*progress
    ramp=smooth(t*6)*smooth((1-t)*6)
    arr=np.zeros((th,s),dtype='f')
    if effect not in ('quiet','rain'):
        # Specular reflection moving along the subject's convex contour.
        strength={'glint':1.0,'sky':.76,'night':.88,'embers':.95,'steam':.51}.get(effect,.43)
        q=(u-px)
        arr+=strength*ramp*(138*np.exp(-((q*66)**2+(dist*67)**2))+
            55*np.exp(-((q*21)**2+(dist*28)**2))+78*np.exp(-((q*9)**2+(dist*343)**2)))
    if effect in ('mist','dawn','steam','stage','wind'):
        if effect=='stage':
            arr+=32*np.exp(-((u+.44*v-.838-.09*t)*9)**2)*(1-v)
        elif effect=='wind':
            arr+=11*(.5+.5*np.sin(u*22+v*19+elapsed*3.7))*np.clip(dist*5,0,1)
        else:
            fog=noise()
            if effect=='steam':
                off=round(139*elapsed)
                a=fog[off:off+360,45:685]
                b=fog[off//2:off//2+360,78:718]
                arr+=np.clip(31+22*a+19*b,0,101)*np.exp(-((u-.46-.051*np.sin(13*v+elapsed*3))*5)**2-((dist+.106)*4.9)**2)
            else:
                off=round(41*elapsed)
                a=fog[130:490,off:off+640]
                arr+=np.clip(14+12*a,0,48)*np.exp(-((dist+.02)*7.4)**2)
    if effect=='water':
        ripple=noise()[50:410,100:740]
        arr+=np.maximum(0,np.sin(660*v+3*ripple+elapsed*11)-.39)*39*np.clip(6*dist,0,1)
    if effect=='sky':
        arr+=45*np.exp(-((u-.50)*9)**2-(dist*17)**2)*(.57+.43*math.cos(4*elapsed))
    lum=Image.fromarray(np.uint8(np.clip(arr,0,255)))
    tint=('#edf5ff' if effect in ('mist','water','steam','rain') else '#ffcd83')
    glow=ImageOps.colorize(lum,'black',tint)
    d=ImageDraw.Draw(glow)
    if effect=='rain':
        for x,y,a,b in particles(i,580):
            xx=((x-.107*elapsed*(a+.67))%1)*s
            yy=((y+elapsed*(1.05+a))%1.08-.04)*th
            n=(4+b*12)
            l=int(18+63*b*b)
            d.line((xx,yy,xx+1,yy-n),fill=(l,l+2,l+5))
    elif effect in ('night','embers','stage','glint','sky'):
        sparks=effect=='embers'
        for x,y,a,b in particles(i,410 if sparks else 80):
            life=(y+elapsed*(1.28 if sparks else .12)*(a+.41))%1
            xx=(x+(b-.4)*life*(.48 if sparks else .057))*s
            yy=(arc(x)-life*(a*.93+.17)+life*life*.77)*th if sparks else (1-life)*th*.73
            if sparks and yy>arc(x)*th:continue
            r=int((220 if sparks else 115)*math.sin(math.pi*life)*(.2+.8*b))
            d.line((xx,yy,xx-(b-.4)*11 if sparks else xx+.4,yy+4 if sparks else yy+.2),
                   fill=(r,int(r*.74),int(r*.4)))
    if effect=='quiet':return None
    return glow.resize((w,w*9//16),Image.Resampling.BILINEAR)

@lru_cache(1)
def noise():
    arr=np.zeros((1024,1024),dtype='f')
    gen=np.random.default_rng(712)
    for k,z in [(9,.56),(19,.6),(45,.38),(98,.22)]:
        n=Image.fromarray(gen.normal(size=(k,k)).astype('f'))
        arr+=np.asarray(n.resize((1024,1024),Image.Resampling.BICUBIC))*z
    return arr

@lru_cache(2)
def particles(i,count):
    return np.random.default_rng(453+i).random((count,4)).tolist()

def framing(im,row,t,i,w,h):
    # Keep the crest at the same height through the camera move.
    iw,ih=im.size
    target=.513
    anchor=row.get('crest',.51)
    room=min(anchor/target,(1-anchor)/(1-target))
    drift=(t-.5)*(1 if i%2 else -1)
    zoom=1.085+drift*(.104 if i==0 else .068)
    ch=min(ih*room,iw*9/16)/zoom
    cw=ch*16/9
    left=(iw-cw)*min(1,max(0,row.get('focus',.5)+drift*.30))
    top=ih*anchor-ch*target
    frame=im.resize((w,h),Image.Resampling.BICUBIC,box=(left,top,left+cw,top+ch))
    return frame

def runshot(root,i,row,width,proof=False):
    nframes=CUTS[i+1]-CUTS[i]
    w=width;h=w*9//16
    im=photo(root/'images',i)
    caption_im,x,y=caption(root,row,i,w,h)
    for j in ([nframes//2] if proof else range(nframes)):
        t=j/(nframes-1)
        frame=framing(im,row,t,i,w,h)
        light=atmosphere(i,row,t,j/30,w)
        if light:frame=ImageChops.add(frame,light)
        if i in (0,1,len(CUTS)-2):
            gain=.28+.72*smooth(t*4.2)
            if i==0:gain*=1-smooth((t-.87)/.13)
            mask=caption_im.getchannel('A').point(lambda a:round(a*gain))
        else:mask=caption_im.getchannel('A')
        frame.paste(caption_im,(x,y),mask)
        if i==len(CUTS)-2 and t>.82:
            gain=1-smooth((t-.82)/.18)
            frame=frame.point(lambda a:a*gain)
        yield frame

def proof(root,plan):
    n=448
    sheet=Image.new('RGB',(4*n,7*n*9//16))
    for i,row in enumerate(plan['shots']):
        im=next(runshot(root,i,row,896,True))
        sheet.paste(im.resize((n,n*9//16),LZ),(i%4*n,i//4*n*9//16))
    sheet.save(root/'proof.jpg',quality=95)
    print(root/'proof.jpg')

def validate(path,w):
    result=json.loads(sp.check_output(['ffprobe','-v','error','-show_streams','-of','json',str(path)]))
    v,a=result['streams']
    if (v['width'],v['height'],v['codec_name'],v['pix_fmt'],int(v['nb_frames']))!=(w,w*9//16,'h264','yuv420p',CUTS[-1]):
        raise RuntimeError('视频流校验失败')
    if a['codec_name']!='aac' or abs(float(a['duration'])-39)>.045 or abs(float(v['duration'])-39)>.004:
        raise RuntimeError('音视频时长不符')
    sp.run(['ffmpeg','-v','error','-xerror','-nostdin','-i',str(path),'-f','null','-'],check=True)

def render(root,plan,width,out):
    if out.exists():raise FileExistsError(f'请选择新文件名，保留已存在的文件 {out}')
    out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as td:
        video=Path(td)/'video.mp4'
        music=Path(td)/'cue.wav'
        write_score(music)
        cmd=['ffmpeg','-v','error','-nostdin','-f','rawvideo','-pix_fmt','rgb24','-s',f'{width}x{width*9//16}',
             '-r','30','-i','pipe:0','-i',str(music),'-map','0:v','-map','1:a',
             '-vf','scale=out_color_matrix=bt709,format=yuv420p','-c:v','libx264','-crf','17','-preset','fast',
             '-threads','4','-g','60','-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709',
             '-c:a','aac','-b:a','224k','-movflags','+faststart','-metadata','title='+plan['shots'][1]['zh'],str(video)]
        with sp.Popen(cmd,stdin=sp.PIPE) as proc:
            try:
                for i,row in enumerate(plan['shots']):
                    print(f'{i+1:02d}/28',row['zh'],flush=True)
                    for frame in runshot(root,i,row,width):proc.stdin.write(frame.tobytes())
            finally:
                proc.stdin.close()
            if proc.wait():raise RuntimeError('FFmpeg 编码失败')
        validate(video,width)
        if out.exists():raise FileExistsError(out)
        video.rename(out)
        print(out.resolve())

if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('directory',type=Path)
    cli.add_argument('--proof',action='store_true')
    cli.add_argument('--output',type=Path)
    cli.add_argument('--draft',action='store_true',help='快速检查用 640×360，正式交付时请省略本参数')
    args=cli.parse_args()
    root=args.directory.resolve()
    plan=load(root)
    proof(root,plan)
    if not args.proof:
        render(root,plan,640 if args.draft else 1920,args.output or root/('draft.mp4' if args.draft else 'film.mp4'))
