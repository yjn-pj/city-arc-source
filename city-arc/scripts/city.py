"""Create and check a city brief, then write the per-image prompts. No API keys needed."""
import argparse
import json
import math
import shutil
from pathlib import Path

# End on the 1170th frame. Music events and shot times share this edit decision list.
CUTS = [0,99,165,213,260,308,340,372,419,451,483,515,546,594,642,689,737,
        769,801,832,864,896,928,960,991,1023,1055,1087,1170]
EFFECTS = ('dawn','sky','mist','rain','water','steam','glint','night','embers','stage','wind','quiet')
# The subject changes with each city. The function of each cut stays stable.
ROLES = [
 ('第一眼就认出这座城的清晨，配一句经核实的开场白', 'dawn'),
 ('金色地平线上的片名，远景保留当地地貌或城市剪影', 'sky'),
 ('城市从何处生长，交代山海、河谷或平原', 'mist'),
 ('进入一处当地标志性建筑，讲究轮廓和朝向', 'dawn'),
 ('有人物的小景，在桥面、堤岸或街巷上留出一个动作', 'rain'),
 ('上个镜头里一件物品的材质特写', 'rain'),
 ('以水珠、釉面、玻璃或金属倒影接下一个地标', 'glint'),
 ('本地水系或另一处代表性自然景观', 'water'),
 ('城市附近的物产或田野', 'mist'),
 ('有季节感的花木、茶园、山坡或海面', 'wind'),
 ('食材的生长、摊上的原料或鲜果', 'wind'),
 ('当地人认得的招牌小吃，弧线落在碗沿或锅沿', 'steam'),
 ('这一座城独有的文化主题，找一个真实物件做引子', 'glint'),
 ('主题故事之一，具体到动作或地点', 'dawn'),
 ('主题故事之二，具体到一件相关物品', 'glint'),
 ('主题故事之三，具体到一个可见的瞬间', 'mist'),
 ('当地有代表性的历史器物', 'glint'),
 ('一处本地建筑装饰或石雕细节', 'glint'),
 ('当地工艺的指尖细节，材料换成另一种质感', 'glint'),
 ('清晨或黄昏最有本地气质的活动', 'dawn'),
 ('舞台、集市或传统民俗里的人物', 'stage'),
 ('服饰、乐器或节庆用品的纹样特写', 'glint'),
 ('表演或手艺人的全景，让观众看懂上一个特写', 'stage'),
 ('夜里有代表性的灯会、演出或夜市', 'night'),
 ('城市当代产业或生活的亮点', 'embers'),
 ('交通线跨过城市，弯曲桥面、港湾或车灯', 'night'),
 ('有本地辨识度的当代夜景，水面或楼顶收成弧线', 'night'),
 ('回到开头的同一地标，换日落时分，给片尾题字留白', 'dawn')]
assert len(ROLES) == len(CUTS)-1

def load(root):
    plan=json.loads((root/'city.json').read_text(encoding='utf-8'))
    if not isinstance(plan.get('city'),str) or not plan['city'].strip():
        raise ValueError('缺少城市名')
    rows=plan['shots']
    if len(rows)!=len(ROLES):
        raise ValueError('保留 28 条分镜并按顺序填写')
    for idx,row in enumerate(rows,1):
        for name in ('zh','en','visual'):
            if not isinstance(row.get(name),str) or not row[name].strip():
                raise ValueError(f'第 {idx} 镜缺少 {name}')
        if row.get('effect') not in EFFECTS:
            raise ValueError(f'第 {idx} 镜的 effect 可选值为 {EFFECTS}')
        if row.get('align','center') not in ('left','center','right'):
            raise ValueError('align 只能是 left / center / right')
        for key,lo,hi in [('crest',.25,.76),('bend',.01,.28),('focus',.18,.82),('height',.10,.34)]:
            value=row.get(key,.20 if key=='height' else .10 if key=='bend' else .5)
            if not isinstance(value,(float,int)) or not math.isfinite(value) or not lo<=value<=hi:
                raise ValueError(f'第 {idx} 镜请检查 {key}，取值 {lo} 至 {hi}')
        if len(row['zh'])>18 or len(row['en'])>58:
            raise ValueError(f'第 {idx} 镜字幕过长，请精简')
    return plan

def prepare(root,city):
    name=city.strip()
    if not name or len(name)>40 or any(ord(c)<32 for c in name):
        raise ValueError('请输入一座城市的名称')
    root.mkdir(exist_ok=True,parents=True)
    doc={'city':name,'shots':[]}
    for n,(role,fx) in enumerate(ROLES,1):
        doc['shots'].append(dict(shot=n,role=role,zh=name+'的弧度' if n in (2,28) else '',
            en='',visual='',effect=fx,crest=.51,bend=.10,align='center'))
    path=root/'city.json'
    with path.open('x',encoding='utf-8') as f:
        json.dump(doc,f,ensure_ascii=False,indent=2)
    (root/'images').mkdir(exist_ok=True)
    print(path.resolve())

STYLE="""Premium cinematic photography, live action location still, natural period details, subtle film grain, deep shadows, restrained amber glints against atmospheric blue, physical texture. NO overlays, no writing, no logos, no signs, no panels within a shot, no margin, no decorative strokes. Absolutely no text. Match cut on a physical arc: the top edge of the foreground object should run the whole width from 62% height at the sides UP to 51% at the very middle, a gentle convex upward arc like the curvature of earth. The subject itself makes the curve, never draw an artificial line. Keep upper caption space uncluttered and dark without adding any captions. """
def prompts(root):
    p=load(root)
    city=p['city']
    def scene(i):
        row=p['shots'][i]
        return f"Location: {city}. {row['visual']} Leave quiet upper {row.get('align','center')} negative space."
    d=root/'prompts'
    d.mkdir(exist_ok=True)
    def emit(name,txt):
        (d/(name+'.txt')).write_text(txt+'\n',encoding='utf-8')
    emit('01','A single full bleed cinematic 16:9 widescreen image. '+STYLE+scene(0))
    for i in range(9):
        prompt="A 3:5 portrait filmstrip made of THREE separate equally tall full bleed 16:9 photos stacked VERTICALLY, one above the next. Perfectly straight seams at 1/3 and 2/3 height, no separators or gutters. Each instruction applies to its own independent shot. "+STYLE
        for j,position in enumerate(('TOP','MIDDLE','BOTTOM')):
            prompt+='\n'+position+' PHOTO: '+scene(1+3*i+j)
        emit('strip-%02d'%(i+1),prompt)
    for i in range(28):
        emit('single-%02d'%(i+1),'One single full bleed cinematic 16:9 widescreen image. '+STYLE+scene(i))
    emit('title','A single line in commanding, legible Chinese movie title dry-brush calligraphy. Exact text: '+p['shots'][1]['zh']+'. Warm champagne gold leaf on solid pure black background, landscape 3:1, balanced tight glyphs, natural flying white strokes. Uncropped, empty margin on all sides. No English, no seal, no other characters, no scenery, no specks or glow outside lettering.')
    print(d.resolve())

if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cmd=cli.add_subparsers(dest='op',required=True)
    a=cmd.add_parser('init')
    a.add_argument('city')
    a.add_argument('directory',type=Path)
    a=cmd.add_parser('prompts')
    a.add_argument('directory',type=Path)
    cmd.add_parser('doctor')
    args=cli.parse_args()
    if args.op=='doctor':
        import numpy, PIL
        for app in ('ffmpeg','ffprobe'):
            if not shutil.which(app):
                raise SystemExit(f'需要 {app}')
        print('NumPy',numpy.__version__,'Pillow',PIL.__version__)
        from render import fonts
        print('Fonts:',fonts())
    elif args.op=='init':
        prepare(args.directory,args.city)
    else:
        prompts(args.directory)
