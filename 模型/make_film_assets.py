# -*- coding: utf-8 -*-
"""影片页（网页/film/index.html）的素材：实拍照片、图纸预览、渲染图压成网页用的 jpg，实拍视频剪一小段，26栋1F 的 DXF 拆成线段 json。

运行：python -X utf8 模型/make_film_assets.py
输出：网页/film/img/*.jpg、网页/film/img/site.mp4（要装 ffmpeg；没有就跳过，影片页那一幕改放照片）、网页/film/cad26.json、
      网页/film/3d/index.html + tour.json（从 网页/ 下版本号最大的 稔田厂区_整厂三维漫游V*.zip 取出；没有这个包时影片退回 ../_test_campus.html）
换了图纸或照片后重跑一次即可；影片页不用改。

cad26.json 的坐标：以原建筑墙柱的外包矩形左下角为原点，x 向右、y 向上，单位 mm（取整）。
  phases[i] = { key, zh, lines: [[颜色序号, x0, y0, x1, y1, ...], ...], fills: [[颜色序号, x0, y0, ...], ...], texts: [[颜色序号, x, y, 字高, 转角, 对齐, 文字], ...] }
影片页按 phases 的顺序一段一段画出来。
"""
import json
import math
import json
import os
import re
import shutil
import zipfile
import subprocess
import sys

import ezdxf
from ezdxf import colors as dxfcolors
from ezdxf import path as dxfpath
from PIL import Image, ImageOps

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, '网页', 'film')
IMG = os.path.join(OUT, 'img')
os.makedirs(IMG, exist_ok=True)

# ---------------------------------------------------------------- 图片
# (源文件, 输出名, 最长边像素)
PICS = [
    ('实景实拍/1栋1层平面图.JPG', 'photo-plan.jpg', 2212),
    ('实景实拍/2栋外景.JPG', 'photo-b2.jpg', 900),
    ('实景实拍/2栋外景_2.JPG', 'photo-b2b.jpg', 900),
    ('实景实拍/宿舍.JPG', 'photo-dorm.jpg', 900),
    ('布局规划/CAD/预览/01_26栋1F.png', 'sheet-1.jpg', 1200),
    ('布局规划/CAD/预览/02_26栋2F.png', 'sheet-2.jpg', 1200),
    ('布局规划/CAD/预览/03_26栋3F.png', 'sheet-3.jpg', 1200),
    ('布局规划/CAD/预览/04_28栋1F.png', 'sheet-4.jpg', 1200),
    ('布局规划/CAD/预览/05_28栋2F.png', 'sheet-5.jpg', 1200),
    ('布局规划/CAD/预览/06_28栋3F.png', 'sheet-6.jpg', 1200),
    # 26栋1F 平面布置图的几个历史版本（影片里「一版一版调整」用），日期见文件名 / 图签
    ('布局规划/CAD/预览/稔田26栋1F平面布置图_20261128.png', 'rev-1128.jpg', 1200),
    ('布局规划/CAD/预览/稔田26栋1F平面布置图_20261203_0938.png', 'rev-1203.jpg', 1200),
    ('效果图/现状/现状_鸟瞰_西南.png', 'render-asis.jpg', 1920),
    ('效果图/生产布局v2/鸟瞰_两栋与连廊.png', 'render-both.jpg', 1920),
    ('效果图/生产布局v2/鸟瞰_26栋注塑车间.png', 'render-26.jpg', 1920),
    ('效果图/生产布局v2/鸟瞰_28栋仓库.png', 'render-28.jpg', 1920),
    ('效果图/生产布局v2/室内_仓储货架巷道.png', 'render-aisle.jpg', 1920),
]


def make_pics():
    for src, name, side in PICS:
        p = os.path.join(ROOT, src)
        if not os.path.exists(p):
            print('  缺', src)
            continue
        im = ImageOps.exif_transpose(Image.open(p)).convert('RGB')
        k = side / max(im.size)
        if k < 1:
            im = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS)
        im.save(os.path.join(IMG, name), quality=86, optimize=True)
        print(f'  {name:18s} {im.width} x {im.height}')


# ---------------------------------------------------------------- 实拍视频
# 从 实景实拍/1栋.MP4（2026-10-15 现场拍的，HEVC HLG 1080p60）剪两段接起来：(开始秒, 时长秒)
VIDEO = '实景实拍/1栋.MP4'
CLIPS = [(13.0, 3.5),    # 楼外：26栋 西立面和大门
         (53.0, 5.5)]    # 一层：空车间往里走
# HLG → SDR：线性化后 hable 压高光，转 bt709
TONEMAP = 'zscale=t=linear:npl=100,format=gbrpf32le,zscale=p=bt709,tonemap=tonemap=hable:desat=0,zscale=t=bt709:m=bt709:r=tv,format=yuv420p'


FPS = 30


def check_video(path, seconds):
    """把视频整段解码一遍：有报错，或帧数和预期差得多，就算坏的。返回 (是否完好, 说明)。"""
    r = subprocess.run(['ffmpeg', '-v', 'error', '-nostats', '-progress', 'pipe:1', '-i', path, '-map', '0:v:0', '-f', 'null', '-'],
                       capture_output=True, text=True, encoding='utf-8', errors='replace')
    if r.returncode != 0 or r.stderr.strip():
        return False, (r.stderr.strip().splitlines() or [f'ffmpeg 退出码 {r.returncode}'])[0]
    counts = re.findall(r'^frame=\s*(\d+)', r.stdout, re.M)
    got, want = (int(counts[-1]) if counts else 0), round(seconds * FPS)
    if abs(got - want) > len(CLIPS):
        return False, f'只解出 {got} 帧，应有约 {want} 帧'
    return True, f'{got} 帧'


def make_video():
    src = os.path.join(ROOT, VIDEO)
    if not shutil.which('ffmpeg') or not os.path.exists(src):
        print('  没有 ffmpeg 或没有', VIDEO, '，跳过 site.mp4')
        return
    seconds = sum(d for _, d in CLIPS)
    args = ['ffmpeg', '-v', 'error', '-y']
    for t0, d in CLIPS:
        args += ['-ss', str(t0), '-t', str(d), '-i', src]
    parts = ''.join(f'[{i}:v]fps={FPS},scale=1920:1080,{TONEMAP}[v{i}];' for i in range(len(CLIPS)))
    fc = parts + ''.join(f'[v{i}]' for i in range(len(CLIPS))) + f'concat=n={len(CLIPS)}:v=1[v]'
    out = os.path.join(IMG, 'site.mp4')
    tmp = os.path.join(IMG, 'site.tmp.mp4')
    if os.path.exists(tmp):
        os.remove(tmp)
    # 索引（moov）要放在文件开头，网页才能边下边播。用 -moov_size 在开头预留位置，不用 -movflags +faststart：
    # faststart 要回头重读并改写自己刚写的文件，在装了透明加密（DLP）的电脑上覆盖已有的 site.mp4 时会把文件写坏
    # （2026-12-19 复现：覆盖 3 次坏 3 次，文件被截断、没有索引；-moov_size 覆盖 3 次都完好）。
    # 预留量按每帧 64 字节估，不够时 ffmpeg 会直接报错。
    # 先写到临时文件，整段解码检查过再换上去：剪坏了会报错，也不会动原来那份。
    moov_room = 8192 + 64 * round(seconds * FPS)
    args += ['-filter_complex', fc, '-map', '[v]', '-an', '-c:v', 'libx264', '-preset', 'medium', '-crf', '23', '-moov_size', str(moov_room), tmp]
    subprocess.run(args, check=True)
    ok, why = check_video(tmp, seconds)
    if not ok:
        os.remove(tmp)
        raise RuntimeError(f'site.mp4 剪出来是坏的（{why}），原来的 site.mp4 没有动')
    os.replace(tmp, out)
    print(f'  site.mp4           {os.path.getsize(out) / 1e6:.1f} MB，{seconds:.1f} s，{why}')


# ---------------------------------------------------------------- 三维漫游
# 12-16 整厂三维漫游升级到 V6（node 网页/campus-src/buildTourV5.mts --v6 出的单文件包）：影片的三维各幕改用它。
# 包里只有一个 index.html（模型、图片都嵌在里面），带 window.__c 调试入口；地址加 ?film=1 时不进镜头模式，和 稔田厂区三维.html 一样跑演示。
def make_tour():
    web = os.path.join(ROOT, '网页')
    found = []
    for n in os.listdir(web):
        m = re.fullmatch(r'稔田厂区_整厂三维漫游(?:V(\d+))?\.zip', n)   # 12-16 起不带版本号的那份算最新
        if m:
            found.append((int(m.group(1) or 10**6), n))
    if not found:
        # 12-16 三维网页只留一份，单文件包不再常备：要更新影片的三维，先 node 网页/campus-src/buildTourV5.mts --zip 网页/稔田厂区_整厂三维漫游.zip
        print('  网页/ 下没有 稔田厂区_整厂三维漫游V*.zip，跳过（影片沿用 film/3d/ 里现有的一份，没有时用 ../稔田厂区三维.html）')
        return
    ver, name = max(found)
    out = os.path.join(OUT, '3d')
    os.makedirs(out, exist_ok=True)
    with zipfile.ZipFile(os.path.join(web, name)) as z:
        data = z.read('index.html')
    if b'.__c={' not in data:
        print(f'  {name} 里的页面没有 window.__c 调试入口，影片摆不了镜头：跳过')
        return
    with open(os.path.join(out, 'index.html'), 'wb') as f:
        f.write(data)
    st = os.stat(os.path.join(web, name))
    import datetime
    info = dict(version=f'V{ver}' if ver < 10**6 else '', src=name, mtime=datetime.datetime.fromtimestamp(st.st_mtime).strftime('%Y-%m-%d %H:%M'), bytes=len(data))
    with open(os.path.join(out, 'tour.json'), 'w', encoding='utf-8') as f:
        json.dump(info, f, ensure_ascii=False)
    print(f"  3d/index.html      {name}（{info['mtime']}），{len(data) / 1e6:.0f} MB")


# ---------------------------------------------------------------- DXF → 线段
DXF = '布局规划/CAD/稔田26栋1F平面布置图_20261207_1503.dxf'
# 画的先后：每段 (key, 字幕, 图层名里含这些字的归这一段)。排在前面的先匹配；最后一段兜底
PHASES = [
    ('struct', '原建筑墙、柱、楼梯', ['01-原建筑墙', '1-楼梯', '03-平面门', '1-设备管道']),
    ('outer', '外包尺寸', ['01-平面外尺寸']),
    ('wall', '新建隔墙、洁净区、防火墙、门', ['隔墙', '隔断', '防火墙', '洁净区', '稔田-门', '快速门', '新开门洞', '楼板开洞']),
    ('equip', '注塑机、行车、管廊、AMR 路线', ['稔田-设备', '稔田-行车', '稔田-管廊', 'AMR', '划线区', '货架', '家具', '产线台']),
    ('note', '尺寸、房间名、说明', ['稔田-尺寸', '房间名称', '稔田-说明', 'GB-文字']),
    ('frame', '图框', ['图框']),
]
SKIP = ['洁净吊顶', 'Defpoints']   # 吊顶板网格太密，盖住设备，影片里不画


def phase_of(layer):
    for i, (_, _, keys) in enumerate(PHASES):
        if any(k in layer for k in keys):
            return i
    return 4


def make_cad():
    doc = ezdxf.readfile(os.path.join(ROOT, DXF))
    msp = doc.modelspace()
    palette, pal_idx = [], {}

    def color_of(e):
        aci = e.dxf.get('color', 256)
        if e.dxf.hasattr('true_color'):
            r, g, b = dxfcolors.int2rgb(e.dxf.true_color)
        else:
            if aci in (0, 256):
                aci = doc.layers.get(e.dxf.layer).color if e.dxf.layer in doc.layers else 7
            aci = abs(aci)
            r, g, b = (235, 240, 238) if aci in (0, 7) else dxfcolors.aci2rgb(aci)
        if r + g + b < 150:        # 黑底上太暗的线提亮
            r, g, b = 150, 160, 158
        h = '#%02x%02x%02x' % (r, g, b)
        if h not in pal_idx:
            pal_idx[h] = len(palette)
            palette.append(h)
        return pal_idx[h]

    # 原点：原建筑墙柱的外包矩形
    xs, ys = [], []
    for e in msp:
        if e.dxf.layer.startswith('01-原建筑墙、柱') and e.dxftype() in ('LINE', 'LWPOLYLINE'):
            for v in dxfpath.make_path(e).flattening(50):
                xs.append(v.x)
                ys.append(v.y)
    x0, y0, x1, y1 = min(xs), min(ys), max(xs), max(ys)
    R = lambda v: (round(v.x - x0), round(v.y - y0))
    phases = [dict(key=k, zh=zh, lines=[], fills=[], texts=[]) for k, zh, _ in PHASES]

    def add_text(ph, e, ci):
        t = e.dxftype()
        if t == 'TEXT':
            s = e.dxf.text
            ins = e.dxf.insert
            ha, va = e.dxf.get('halign', 0), e.dxf.get('valign', 0)
            if (ha or va) and e.dxf.hasattr('align_point'):
                ins = e.dxf.align_point
            align = {0: 'l', 1: 'c', 2: 'r', 4: 'c'}.get(ha, 'l') + ('m' if va in (2,) or ha == 4 else 'b')
            h, rot = e.dxf.height, e.dxf.get('rotation', 0)
        else:
            s = e.plain_text().replace('\n', ' ')
            ins = e.dxf.insert
            ap = e.dxf.get('attachment_point', 1)
            align = 'lcr'[(ap - 1) % 3] + 'tmb'[(ap - 1) // 3]
            h = e.dxf.char_height
            rot = e.dxf.get('rotation', 0)
            if e.dxf.hasattr('text_direction'):
                d = e.dxf.text_direction
                rot = math.degrees(math.atan2(d.y, d.x))
        s = s.strip()
        if not s:
            return
        ph['texts'].append([ci, round(ins.x - x0), round(ins.y - y0), round(h), round(rot, 1), align, s])

    def add(ph, e, depth=0):
        t = e.dxftype()
        ci = color_of(e)
        if t in ('TEXT', 'MTEXT'):
            add_text(ph, e, ci)
        elif t in ('DIMENSION', 'INSERT', 'LEADER', 'MLEADER') and depth < 3:
            try:
                for v in e.virtual_entities():
                    add(ph, v, depth + 1)
            except Exception as ex:      # 个别标注没有几何块，跳过
                print('  跳过', t, ex)
        elif t == 'HATCH':
            for bp in e.paths:
                try:
                    pts = [R(v) for v in dxfpath.from_hatch_boundary_path(bp).flattening(30)]
                except Exception:
                    continue
                if len(pts) >= 3:
                    ph['fills'].append([ci] + [c for p in pts for c in p])
        elif t in ('SOLID', 'TRACE'):
            v = [R(p) for p in e.wcs_vertices()]
            ph['fills'].append([ci] + [c for p in v for c in p])
        elif t in ('LINE', 'LWPOLYLINE', 'POLYLINE', 'ARC', 'CIRCLE', 'ELLIPSE', 'SPLINE'):
            try:
                pts = [R(v) for v in dxfpath.make_path(e).flattening(30)]
            except Exception:
                return
            if len(pts) >= 2:
                ph['lines'].append([ci] + [c for p in pts for c in p])

    for e in msp:
        layer = e.dxf.layer
        if any(k in layer for k in SKIP):
            continue
        add(phases[phase_of(layer)], e)

    # 每段里从左到右画（看起来像一笔一笔往右画过去）
    for ph in phases:
        ph['lines'].sort(key=lambda a: (min(a[1::2]), min(a[2::2])))
        ph['texts'].sort(key=lambda a: (a[1], a[2]))
    allx = [c for ph in phases for a in ph['lines'] for c in a[1::2]]
    ally = [c for ph in phases for a in ph['lines'] for c in a[2::2]]
    data = dict(src=os.path.basename(DXF), bld=[round(x1 - x0), round(y1 - y0)], ext=[min(allx), min(ally), max(allx), max(ally)],
                palette=palette, phases=phases)
    with open(os.path.join(OUT, 'cad26.json'), 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, separators=(',', ':'))
    n = sum(len(p['lines']) for p in phases)
    print(f"  cad26.json 楼 {data['bld']} mm，图 {data['ext']}，{n} 条线，{sum(len(p['texts']) for p in phases)} 条文字，{len(palette)} 种颜色")
    for p in phases:
        print(f"    {p['key']:7s} 线 {len(p['lines']):4d} 填充 {len(p['fills']):3d} 文字 {len(p['texts']):3d}  {p['zh']}")


if __name__ == '__main__':
    print('图片：')
    make_pics()
    print('视频：')
    make_video()
    print('三维漫游：')
    make_tour()
    print('CAD：')
    make_cad()
    sys.exit(0)
