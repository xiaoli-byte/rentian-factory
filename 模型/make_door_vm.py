# -*- coding: utf-8 -*-
"""车间门目视化模板（2026-12-02）。

用户：进生产车间的大门要做目视化设计；同事要「artwork 和 display 区单独的文件」，先把模板、文字区、屏幕区对齐，大部分用屏幕、少量印刷画框。
四类门（用户全选）：A 无尘车间人员入口（更衣 / 风淋）、B 无尘车间物料门、C 一般车间门、D 26栋1F 注塑车间外墙大门。

一份数据（本文件 GROUPS）出全部东西：
  门立面模板 SVG（1:10，分图层）、屏幕画面模板（SVG + PNG，按像素）、印刷画面模板（SVG + PDF，1:1 mm，含出血 / 裁切 / 安全区 / 文字区）、
  总图 PDF（门位置 + 展开立面 + 平面 + 清单 + 模板一览）、展示区清单 xlsx、厂区三维页用的 网页/campus-src/door_vm.json。
门的位置取 campus_data.json（楼上 vis.doors = 装修图门洞；26栋1F 取 plant26 外墙门）。

运行：python -X utf8 模型/make_door_vm.py      输出到 RT_DOORVM_OUT（默认 scratchpad 下 door_vm_out），再转明文拷到 布局规划/。
"""
import json, math, os, re, sys, datetime
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(r'D:/稔田新办公楼')
OUT = Path(os.environ.get('RT_DOORVM_OUT', r'C:/Users/admin/AppData/Local/Temp/claude/door_vm_out'))
WEBJSON = ROOT / '网页' / 'campus-src' / 'door_vm.json'
D = json.loads((ROOT / '网页' / 'campus-src' / 'campus_data.json').read_text('utf-8'))
DATE = '2026-12-16'     # 12-16 晚 26栋3F 套用 28栋2F 后重出（此前 2026-12-02）

# ============================================================== 模板（展示区的种类）
# mm = 外形（墙上占的位置），trim = 画面成品尺寸，px = 屏幕分辨率
TPL = {
    'S1-6': dict(k='S', zh='门头条屏 6×2', en='Door-header LED strip 6×2', mm=(1920, 320), px=(768, 128), mod=(128, 64),
                 spec='室内全彩 LED P2.5，320×160 mm 模块 6×2；外框每边约 +20 mm', spec_en='Indoor full-colour LED P2.5, 320×160 mm modules 6×2; cabinet ≈ +20 mm/side'),
    'S1-4': dict(k='S', zh='门头条屏 4×2', en='Door-header LED strip 4×2', mm=(1280, 320), px=(512, 128), mod=(128, 64),
                 spec='室内全彩 LED P2.5，320×160 mm 模块 4×2', spec_en='Indoor full-colour LED P2.5, modules 4×2'),
    'S1-9': dict(k='S', zh='门头条屏 9×2', en='Door-header LED strip 9×2', mm=(2880, 320), px=(1152, 128), mod=(128, 64),
                 spec='室内全彩 LED P2.5，320×160 mm 模块 9×2', spec_en='Indoor full-colour LED P2.5, modules 9×2'),
    'S3-9': dict(k='S', zh='户外门头屏 9×2', en='Outdoor door-header LED 9×2', mm=(2880, 320), px=(720, 80), mod=(80, 40),
                 spec='户外全彩 LED P4（防水），320×160 mm 模块 9×2', spec_en='Outdoor full-colour LED P4 (weatherproof), modules 9×2'),
    'S2': dict(k='S', zh='43″ 竖屏', en='43″ portrait LCD', mm=(570, 985), px=(1080, 1920), active=(535, 952),
               spec='43″ 16:9 商显竖装，可视区约 535×952 mm（名义），外形约 570×985', spec_en='43″ 16:9 commercial LCD, portrait; active ≈ 535×952 mm (nominal), outer ≈ 570×985'),
    'P1': dict(k='P', zh='进入须知 A2', en='Entry rules A2', mm=(470, 644), trim=(420, 594), bleed=3, lip=10, safe=20,
               spec='A2 画面，25 mm 铝合金开启式画框（外形约 470×644）', spec_en='A2 print in 25 mm aluminium snap frame (outer ≈ 470×644)'),
    'P3': dict(k='P', zh='区域责任卡 A4', en='Area owner card A4', mm=(317, 230), trim=(297, 210), bleed=3, lip=6, safe=10,
               spec='A4 横版，亚克力插卡框（可抽换）', spec_en='A4 landscape in acrylic insert holder (replaceable)'),
    'P4': dict(k='P', zh='更衣流程 A1', en='Gowning procedure A1', mm=(644, 891), trim=(594, 841), bleed=3, lip=10, safe=25,
               spec='A1 画面，25 mm 铝合金开启式画框；受控文件', spec_en='A1 print in 25 mm snap frame; controlled document'),
    'P5': dict(k='P', zh='风淋说明贴', en='Air-shower sticker', mm=(200, 300), trim=(200, 300), bleed=2, lip=0, safe=8,
               spec='PVC 背胶贴，贴风淋室正面门旁', spec_en='Vinyl sticker on the air-shower front panel'),
    'P6': dict(k='P', zh='紧急出口贴 A3', en='Emergency-exit sticker A3', mm=(420, 297), trim=(420, 297), bleed=3, lip=0, safe=12,
               spec='A3 横版 PVC 背胶贴，贴楼梯侧门扇', spec_en='A3 landscape vinyl sticker on the stair-side door leaf'),
    'P7': dict(k='P', zh='户外安全牌', en='Outdoor safety panel', mm=(600, 800), trim=(600, 800), bleed=3, lip=0, safe=30,
               spec='3 mm 铝塑板 UV 直喷，四角打孔', spec_en='3 mm ACP, UV print, 4 fixing holes'),
    'P8': dict(k='P', zh='户外门名牌', en='Outdoor door name plate', mm=(1200, 400), trim=(1200, 400), bleed=3, lip=0, safe=30,
               spec='3 mm 铝塑板 UV 直喷', spec_en='3 mm ACP, UV print'),
    'F1': dict(k='F', zh='门口地贴', en='Door floor decal', mm=(900, 280), trim=(900, 280), bleed=3, lip=0, safe=20,
               spec='防滑耐磨地贴，贴在门口红色禁放框内', spec_en='Anti-slip floor decal inside the red keep-clear box'),
    'F0': dict(k='F', zh='门口禁放框', en='Keep-clear box', spec='红色 80 mm 地面线，门宽 +600 × 进深 1200', spec_en='Red 80 mm floor line, door width +600 × 1200 deep'),
    'F2': dict(k='F', zh='粘尘垫', en='Tacky mat', spec='洁净区一侧，门宽 × 900（拼接）', spec_en='Cleanroom side, door width × 900 (joined)'),
    'F5': dict(k='F', zh='黄黑警示带', en='Hazard band', spec='黄黑斑马 600 mm，门下禁止停留', spec_en='Yellow/black 600 mm, no standing under the door'),
    'X1': dict(k='X', zh='门框防撞护角', en='Door-jamb guards', spec='黄黑防撞护角 1.2 m 高，两侧门框', spec_en='Yellow/black corner guards 1.2 m, both jambs'),
    'X2': dict(k='X', zh='防撞柱', en='Bollards', spec='黄黑防撞柱，门洞两侧外墙', spec_en='Yellow/black bollards outside, both sides'),
}
KC = dict(S='#2f6fd0', P='#e07b1a', F='#d93a3a', X='#8a7a12')
KZH = dict(S='屏幕', P='印刷', F='地面', X='配件')
KEN = dict(S='Screen', P='Print', F='Floor', X='Accessory')

# ============================================================== 门、立面（展开墙面）
def vdoor(fk, name, near=None):
    """campus_data vis.doors 里的门（世界坐标），同名多樘时用 near 选"""
    c = [d for d in D['vis'][fk]['doors'] if d['id'] == name]
    if near: c.sort(key=lambda d: abs(d['s'][0] - near[0]) + abs(d['s'][1] - near[1]))
    assert c, (fk, name)
    return c[0]['s']

P26 = [d for d in json.loads(re.search(r'"doors": \[\s*\{.*?\n \]', (ROOT / '无人仓储系统/server/src/layout/plant26.ts').read_text('utf-8'), re.S).group(0)[9:])]
OY26 = D['buildings']['26']['origin'][1]
def p26(name):
    d = next(x for x in P26 if x['name'] == name)
    assert d['wall'] == 'W'
    return [0.0, OY26 + d['s0'], 0.0, OY26 + d['s1']], d['h']

WS = {   # 车间名（屏幕、牌子上的字）
    'clean': ('塑料包胶类组装车间', 'Plastic & Overmold Assembly'),
    'pack2': ('包装车间2', 'Packaging Workshop 2'),
    'pack': ('包装车间', 'Packaging Workshop'),
    'sew': ('车缝车间', 'Sewing Workshop'),
    'mold': ('注塑车间', 'Injection Molding'),
}

# 每组 = 总图一页 + 一个立面模板 SVG。panels：展开立面（segs 按观察者从左到右，d = 往右的方向，n = 墙面朝观察者）
GROUPS = []
def G(**k): GROUPS.append(k); return k

def seg(u0, u1, p0, d, n, **k): return dict(u0=u0, u1=u1, p0=p0, d=d, n=n, **k)

def u_of(panel, s):
    """世界坐标门段 → 立面 u（取在哪段墙上）"""
    best = None
    for g in panel['segs']:
        us, off = [], 0
        for (x, y) in [(s[0], s[1]), (s[2], s[3])]:
            dx, dy = x - g['p0'][0], y - g['p0'][1]
            us.append(g['u0'] + dx * g['d'][0] + dy * g['d'][1]); off = max(off, abs(dx * g['n'][0] + dy * g['n'][1]))
        a, b = min(us), max(us)
        if off < 0.3 and a >= g['u0'] - 0.05 and b <= g['u1'] + 0.05:
            best = (round(a, 3), round(b, 3))
    assert best, (panel['key'], s)
    return best

def door(panel, did, s, h, zh, en, w=None, kind='door'):
    u0, u1 = u_of(panel, s)
    d = dict(id=did, u0=u0, u1=u1, h=h, zh=zh, en=en, s=s, kind=kind)
    panel['doors'].append(d)
    return d

def item(panel, iid, tpl, u0, z0, zh, en, door=None, w=None, h=None):
    t = TPL[tpl]
    w = w if w is not None else t['mm'][0] / 1000
    h = h if h is not None else t['mm'][1] / 1000
    it = dict(id=iid, tpl=tpl, k=t['k'], u0=round(u0, 3), u1=round(u0 + w, 3), z0=round(z0, 3), z1=round(z0 + h, 3), zh=zh, en=en, door=door, panel=panel['key'])
    panel['items'].append(it)
    return it

def centered(d, tpl): return (d['u0'] + d['u1']) / 2 - TPL[tpl]['mm'][0] / 2000

S2Z = 1.45 - 0.985 / 2          # 竖屏中心 1450
P1Z = 1.50 - 0.644 / 2          # 画框中心 1500
P3Z = 1.50 - 0.230 / 2
UPPER_DOOR_H = 2.1              # 楼上门高按 2.1 m 画（装修图核对）
HDR = UPPER_DOOR_H + 0.10       # 条屏底边 = 门顶 + 100
GAP_D, GAP = 0.40, 0.30         # 离门框 400，件与件 300

def lobby(key, fk, title, title_en, segE, segS, ceil, dB, dC, ws_c, codeB, codeC):
    """电梯厅：东墙（包装车间门 C）+ 南墙（无尘车间物料门 B）展开"""
    P = dict(key=key + '-L', fk=fk, title=f'电梯厅东墙 + 南墙展开（从电梯厅看）', title_en='Lift lobby, east + south walls unfolded (view from the lobby)',
             segs=[segE, segS], ceil=ceil, ceil_zh=f'吊顶 {ceil:.1f} m', doors=[], items=[], notes=[])
    C = door(P, codeC, dC, UPPER_DOOR_H, f'{WS[ws_c][0]}门', f'{WS[ws_c][1]} door', kind='door')
    B = door(P, codeB, dB, UPPER_DOOR_H, '无尘车间物料门', 'Cleanroom material door', kind='door')
    cz, ce = WS[ws_c]
    item(P, f'{codeC}-S1', 'S1-6', centered(C, 'S1-6'), HDR, f'{cz}｜车间名 + 生产状态', f'{ce} | name + status', codeC)
    u = segS['u0'] + GAP_D                              # 东墙门两边只剩 0.5–0.65 m，竖屏、画框挂到南墙转角边
    item(P, f'{codeC}-S2', 'S2', u, S2Z, f'{cz}｜进入要求、生产状态、计划达成', f'{ce} | entry rules, status, plan vs actual', codeC); u += 0.57 + GAP
    item(P, f'{codeC}-P1', 'P1', u, P1Z, '进入须知（禁止 / 指令标志，受控）', 'Entry rules (statutory signs, controlled)', codeC); u += 0.47 + GAP
    item(P, f'{codeC}-P3', 'P3', u, P3Z, '区域责任卡（插卡可换）', 'Area owner card (insert)', codeC)
    item(P, f'{codeB}-S1', 'S1-6', centered(B, 'S1-6'), HDR, '无尘车间｜物料入口 + 生产状态', 'Cleanroom | MATERIAL ENTRY + status', codeB)
    u = B['u0'] - GAP_D - 0.57
    item(P, f'{codeB}-S2', 'S2', u, S2Z, '物料进入要求、生产状态 / 批号、温湿度压差', 'Material rules, status / lot, T · RH · ΔP', codeB)
    item(P, f'{codeB}-P3', 'P3', u - GAP - 0.317, P3Z, '区域责任卡（插卡可换）', 'Area owner card (insert)', codeB)
    item(P, f'{codeB}-P1', 'P1', B['u1'] + GAP_D, P1Z, '进入须知（物料门：人员走更衣风淋）', 'Entry rules (staff use the gowning room)', codeB)
    return P, B, C

def floor_items(P, d, tpl_list, inside_n=True):
    """地面件：门口禁放框（观察者一侧 1.2 m）、粘尘垫（另一侧 0.9 m）、护角"""
    s, (nx, ny) = d['s'], P['segs'][0]['n']
    for g in P['segs']:
        if g['u0'] - 0.05 <= d['u0'] and d['u1'] <= g['u1'] + 0.05: nx, ny = g['n']
    x0, y0, x1, y1 = min(s[0], s[2]), min(s[1], s[3]), max(s[0], s[2]), max(s[1], s[3])
    hz = abs(y1 - y0) < 0.02
    out = []
    for t in tpl_list:
        if t == 'F0':   # 门宽 +0.3 两边、朝观察者 1.2
            r = [x0 - 0.3, y0, x1 + 0.3, y0 + ny * 1.2] if hz else [x0, y0 - 0.3, x0 + nx * 1.2, y1 + 0.3]
        elif t == 'F2':
            r = [x0, y0, x1, y0 - ny * 0.9] if hz else [x0, y0, x0 - nx * 0.9, y1]
        elif t == 'X1':
            r = s
        elif t == 'F5':   # 外墙门洞：墙外 0.6、墙内 0.6（墙厚 0.2）
            r = [x0 - 0.6, y0, x0, y1]
        else:
            continue
        r = [min(r[0], r[2]), min(r[1], r[3]), max(r[0], r[2]), max(r[1], r[3])]
        out.append(dict(id=f"{d['id']}-{t}", tpl=t, k=TPL[t]['k'], rect=[round(v, 3) for v in r], door=d['id'], n=[nx, ny]))
    return out

# ---------------------------------------------------------------- 1. 26栋3F 电梯厅：B1 无尘车间物料门、C1 包装车间门
# 12-16 晚 用户「现在26栋3楼要按照28栋2楼的布局完全一致」（floors_upper._mirror26_3f）：这组照 28栋2F 电梯厅那组，坐标按两栋柱网映射（FU.mir26）
import floors_upper as FU
OY28 = D['buildings']['28']['origin'][1]
def m26(x, y28w):
    """28栋 世界坐标 → 26栋 世界坐标（墙、房间按柱网映射）"""
    lx, ly = FU.mir26(x, y28w - OY28)
    return lx, round(ly + OY26, 3)
fk = '26-3F'
_xe, _yN = m26(20.69, OY28 + 45.16); _, _yS = m26(20.69, OY28 + 42.18); _xw, _ = m26(6.83, OY28 + 42.18)
P_L26, B1, C1 = lobby('26-3F', fk, '', '',
                      seg(0, round(_yN - _yS, 2), (_xe, _yN), (0, -1), (-1, 0), zh='电梯厅东墙', en='E wall'),
                      seg(round(_yN - _yS, 2), round(_yN - _yS + _xe - _xw, 2), (_xe, _yS), (-1, 0), (0, 1), zh='电梯厅南墙', en='S wall'),
                      3.0, vdoor(fk, '塑料包胶类组装车间', near=m26(9.31, OY28 + 42.18)), vdoor(fk, '包装车间', near=m26(20.69, OY28 + 42.69)), 'pack', 'B1', 'C1')
_b0, _b1 = m26(6.2, 70.7), m26(22.0, 77.6)
G(key='26-3F-L', fk=fk, zh='26栋3F 电梯厅：B1 无尘车间物料门 + C1 包装车间门', en='Bldg 26 3F lift lobby: B1 cleanroom material door + C1 Packaging door',
  ws={'B1': 'clean', 'C1': 'pack'}, panels=[P_L26], floor=floor_items(P_L26, B1, ['F0', 'F2', 'X1']) + floor_items(P_L26, C1, ['F0', 'X1']),
  bbox=[_b0[0], _b0[1], _b1[0], _b1[1]], view='从电梯厅看 · View from the lift lobby')

# ---------------------------------------------------------------- 2. 28栋2F 电梯厅：B2、C2
fk = '28-2F'
P_L28, B2, C2 = lobby('28-2F', fk, '', '',
                      seg(0, 2.98, (20.69, 75.16), (0, -1), (-1, 0), zh='电梯厅东墙', en='E wall'),
                      seg(2.98, 16.84, (20.69, 72.18), (-1, 0), (0, 1), zh='电梯厅南墙', en='S wall'),
                      3.0, vdoor(fk, '塑料包胶类组装车间', near=(9.31, 72.18)), vdoor(fk, '包装车间', near=(20.69, 72.69)), 'pack', 'B2', 'C2')
G(key='28-2F-L', fk=fk, zh='28栋2F 电梯厅：B2 无尘车间物料门 + C2 包装车间门', en='Bldg 28 2F lift lobby: B2 cleanroom material door + C2 Packaging door',
  ws={'B2': 'clean', 'C2': 'pack'}, panels=[P_L28], floor=floor_items(P_L28, B2, ['F0', 'F2', 'X1']) + floor_items(P_L28, C2, ['F0', 'X1']),
  bbox=[6.2, 70.7, 22.0, 77.6], view='从电梯厅看 · View from the lift lobby')

# ---------------------------------------------------------------- 3/4. 更衣 / 风淋（人员入口）A1 26栋3F、A2 28栋2F
BOOTH_H = 2.15
def gowning(fk, code, x_left, y_front, booth_x, y_alcove, x_alc_end, lockers_from, booth_door, exit_door):
    """从更衣区南半间往北看：左边一小段墙、风淋室正面（凸出）、东边凹进去的那面墙（东墙更衣柜伸进来）"""
    P = dict(key=f'{fk}-A', fk=fk, title='更衣区北面（风淋室入口）', title_en='Gowning room, north face (air-shower entry)',
             segs=[seg(0, booth_x[0] - x_left, (x_left, y_front), (1, 0), (0, -1), zh='墙', en='wall'),
                   seg(booth_x[0] - x_left, booth_x[1] - x_left, (booth_x[0], y_front), (1, 0), (0, -1), zh='风淋室正面', en='Air-shower front', booth=BOOTH_H),
                   seg(booth_x[1] - x_left, x_alc_end - x_left, (booth_x[1], y_alcove), (1, 0), (0, -1), zh='凹进的墙', en='Recessed wall',
                       recess=round(abs(y_alcove - y_front), 2), lockers=(lockers_from - x_left, x_alc_end - x_left))],
             ceil=3.0, ceil_zh='吊顶 3.0 m', doors=[], items=[], notes=[])
    d = door(P, code, booth_door, 2.0, '风淋室门（进）', 'Air-shower door (in)', kind='booth')
    item(P, f'{code}-S1', 'S1-4', centered(d, 'S1-4'), BOOTH_H + 0.10, '洁净区人员入口 + 生产状态', 'CLEANROOM STAFF ENTRY + status', code)
    g3 = P['segs'][2]
    u = g3['u0'] + 0.30
    item(P, f'{code}-S2', 'S2', u, S2Z, '更衣要求、温湿度压差、当班人数', 'Gowning rules, T · RH · ΔP, staff on shift', code); u += 0.57 + 0.25
    item(P, f'{code}-P4', 'P4', u, 1.45 - 0.891 / 2, '更衣流程（受控文件）', 'Gowning procedure (controlled)', code)
    lp = P['segs'][1]['u0'], d['u0']                     # 风淋室正面门左边那条板
    item(P, f'{code}-P5', 'P5', (lp[0] + lp[1]) / 2 - 0.10, 1.20, '风淋使用说明', 'Air-shower instructions', code)
    fl = []
    x0, x1 = min(exit_door[0], exit_door[2]), max(exit_door[0], exit_door[2])
    fl.append(dict(id=f'{code}-F2', tpl='F2', k='F', rect=[round(x0 - 0.15, 3), exit_door[1], round(x1 + 0.15, 3), round(exit_door[1] + 0.9, 3)], door=code, n=[0, 1]))
    return P, d, fl

fk = '26-3F'
# 12-16 晚 26栋3F 布局同 28栋2F：更衣区北面照 28栋2F（西墙 = 刷胶房东墙、北墙疏散门、风淋室正面凸出、东边凹口）；
# 墙按柱网映射，风淋室（设备）尺寸不变、中心映射；原来单独一块的「南楼梯门（楼梯一侧）」不再有（南楼梯门挪到楼梯间东墙、通更衣区，门不在这面墙上）
_cx, _cy = m26(11.91, OY28 + 4.75)                        # 风淋室中心（28栋 lx 11.21–12.61、ly 3.75–5.75）
xW, yW0, yN, xE = m26(9.16, OY28 + 4.13)[0], m26(9.16, OY28 + 4.13)[1], m26(9.16, OY28 + 5.65)[1], m26(13.33, OY28)[0]
xB0, xB1, yF = round(_cx - 0.70, 3), round(_cx + 0.70, 3), round(_cy - 1.0, 3)
uN = yN - yW0
P_A1 = dict(key=f'{fk}-A', fk=fk, title='更衣区西墙 + 北面（风淋室入口、疏散门）', title_en='Gowning room, west wall + north face (air-shower entry, emergency exit)',
            segs=[seg(0, uN, (xW, yW0), (0, 1), (1, 0), zh='西墙（刷胶房东墙）', en='W wall'),
                  seg(uN, uN + xB0 - xW, (xW, yN), (1, 0), (0, -1), zh='北墙（疏散门）', en='N wall (emergency exit)', recess=round(yN - yF, 2)),
                  seg(uN + xB0 - xW, uN + xB1 - xW, (xB0, yF), (1, 0), (0, -1), zh='风淋室正面', en='Air-shower front', booth=BOOTH_H),
                  seg(uN + xB1 - xW, uN + xE - xW, (xB1, yN), (1, 0), (0, -1), zh='凹进的墙', en='Recessed wall', recess=round(yN - yF, 2))],
            ceil=3.0, ceil_zh='吊顶 3.0 m', doors=[], items=[], notes=[])
A1 = door(P_A1, 'A1', vdoor(fk, '更衣区', near=(xB0 + 0.39, yF)), 2.0, '风淋室门（进）', 'Air-shower door (in)', kind='booth')
A1e = door(P_A1, 'A1e', vdoor(fk, '更衣区', near=(m26(9.31, OY28 + 5.65)[0], yN)), UPPER_DOOR_H, '疏散门（只出不进）', 'Emergency exit (exit only)')
gB = P_A1['segs'][2]
item(P_A1, 'A1-S1', 'S1-4', (gB['u0'] + gB['u1']) / 2 - TPL['S1-4']['mm'][0] / 2000, BOOTH_H + 0.10, '洁净区人员入口 + 生产状态', 'CLEANROOM STAFF ENTRY + status', 'A1')
item(P_A1, 'A1-P5', 'P5', (gB['u0'] + A1['u0']) / 2 - 0.10, 1.20, '风淋使用说明', 'Air-shower instructions', 'A1')
item(P_A1, 'A1-S2', 'S2', 0.05, S2Z, '更衣要求、温湿度压差、当班人数', 'Gowning rules, T · RH · ΔP, staff on shift', 'A1')
item(P_A1, 'A1-P4', 'P4', 0.05 + 0.57 + 0.15, 1.45 - 0.891 / 2, '更衣流程（受控文件）', 'Gowning procedure (controlled)', 'A1')
item(P_A1, 'A1e-P6', 'P6', (A1e['u0'] + A1e['u1']) / 2 - 0.21, HDR, '紧急出口 / 禁止由此进入洁净区', 'Emergency exit / no entry to cleanroom', 'A1e')
_ex = vdoor(fk, '塑料包胶类组装车间', near=(xB0 + 0.39, yF + 2.05))      # 风淋室北门（出口）
flA1 = [dict(id='A1-F2', tpl='F2', k='F', rect=[round(min(_ex[0], _ex[2]) - 0.15, 3), round(yF + 2.0, 3), round(max(_ex[0], _ex[2]) + 0.15, 3), round(yF + 2.9, 3)], door='A1', n=[0, 1])]
_b0, _b1 = m26(7.6, 29.7), m26(14.3, 37.6)
G(key='26-3F-A', fk=fk, zh='26栋3F 更衣 / 风淋：A1 无尘车间人员入口 + A1e 疏散门', en='Bldg 26 3F gowning / air shower: A1 cleanroom staff entry + A1e emergency exit',
  ws={'A1': 'clean', 'A1e': 'clean'}, panels=[P_A1], floor=flA1, bbox=[_b0[0], _b0[1], _b1[0], _b1[1]], view='从更衣区往北看 · View north inside the gowning room')

fk = '28-2F'
# 12-04（floors_upper._chg28_1204_edit）：更衣区北墙挪到 ly 5.65，风淋室（lx 11.21–12.61，12-03 按匠芯挪到东边）正面在 ly 3.75、往更衣区里凸 1.9 m；
# 北墙上风淋室西边是疏散门（lx 9.31–10.91，只出不进），东边剩 0.72 m 的小凹口。原来按 12-02 的格局（风淋室在西头 lx 9.16–10.61）排，
# 12-03 风淋室挪走后条屏、说明贴悬在半空、竖屏顶着风淋室侧板、更衣流程埋进风淋室里（用户 12-04 截图「朝向都不对」）→ 按现格局重排：
#   条屏、风淋说明贴在风淋室正面；北墙门两边只剩 0.15 / 0.30 m，竖屏、更衣流程挂西墙（刷胶房东墙 ly 4.13–5.65，面朝东）；
#   疏散门门头贴「紧急出口 / 禁止由此进入洁净区」（三维页门扇是开着画的，贴门扇上会悬空）；粘尘垫在风淋室北门外
OY28 = D['buildings']['28']['origin'][1]
xW, yW0, yN, yF, xB0, xB1, xE = 9.16, OY28 + 4.13, OY28 + 5.65, OY28 + 3.75, 11.21, 12.61, 13.33
uN = yN - yW0
P_A2 = dict(key=f'{fk}-A', fk=fk, title='更衣区西墙 + 北面（风淋室入口、疏散门）', title_en='Gowning room, west wall + north face (air-shower entry, emergency exit)',
            segs=[seg(0, uN, (xW, yW0), (0, 1), (1, 0), zh='西墙（刷胶房东墙）', en='W wall'),
                  seg(uN, uN + xB0 - xW, (xW, yN), (1, 0), (0, -1), zh='北墙（疏散门）', en='N wall (emergency exit)', recess=round(yN - yF, 2)),
                  seg(uN + xB0 - xW, uN + xB1 - xW, (xB0, yF), (1, 0), (0, -1), zh='风淋室正面', en='Air-shower front', booth=BOOTH_H),
                  seg(uN + xB1 - xW, uN + xE - xW, (xB1, yN), (1, 0), (0, -1), zh='凹进的墙', en='Recessed wall', recess=round(yN - yF, 2))],
            ceil=3.0, ceil_zh='吊顶 3.0 m', doors=[], items=[], notes=[])
A2 = door(P_A2, 'A2', vdoor(fk, '更衣区', near=(11.6, yF)), 2.0, '风淋室门（进）', 'Air-shower door (in)', kind='booth')
A2e = door(P_A2, 'A2e', vdoor(fk, '更衣区', near=(9.31, yN)), UPPER_DOOR_H, '疏散门（只出不进）', 'Emergency exit (exit only)')
gB = P_A2['segs'][2]
item(P_A2, 'A2-S1', 'S1-4', (gB['u0'] + gB['u1']) / 2 - TPL['S1-4']['mm'][0] / 2000, BOOTH_H + 0.10, '洁净区人员入口 + 生产状态', 'CLEANROOM STAFF ENTRY + status', 'A2')
item(P_A2, 'A2-P5', 'P5', (gB['u0'] + A2['u0']) / 2 - 0.10, 1.20, '风淋使用说明', 'Air-shower instructions', 'A2')
item(P_A2, 'A2-S2', 'S2', 0.05, S2Z, '更衣要求、温湿度压差、当班人数', 'Gowning rules, T · RH · ΔP, staff on shift', 'A2')
item(P_A2, 'A2-P4', 'P4', 0.05 + 0.57 + 0.15, 1.45 - 0.891 / 2, '更衣流程（受控文件）', 'Gowning procedure (controlled)', 'A2')
item(P_A2, 'A2e-P6', 'P6', (A2e['u0'] + A2e['u1']) / 2 - 0.21, HDR, '紧急出口 / 禁止由此进入洁净区', 'Emergency exit / no entry to cleanroom', 'A2e')
_ex = vdoor(fk, '塑料包胶类组装车间', near=(11.6, yN + 0.05))           # 风淋室北门（出口）
flA2 = [dict(id='A2-F2', tpl='F2', k='F', rect=[round(min(_ex[0], _ex[2]) - 0.15, 3), round(OY28 + 5.75, 3), round(max(_ex[0], _ex[2]) + 0.15, 3), round(OY28 + 6.65, 3)], door='A2', n=[0, 1])]
G(key='28-2F-A', fk=fk, zh='28栋2F 更衣 / 风淋：A2 无尘车间人员入口 + A2e 疏散门', en='Bldg 28 2F gowning / air shower: A2 cleanroom staff entry + A2e emergency exit',
  ws={'A2': 'clean', 'A2e': 'clean'}, panels=[P_A2], floor=flA2, bbox=[7.6, 29.7, 14.3, 37.6], view='从更衣区往北看 · View north inside the gowning room')

# ---------------------------------------------------------------- 5. 26栋2F 车缝车间门 C3（走廊东墙）
fk = '26-2F'
P_C3 = dict(key='26-2F-C', fk=fk, title='走廊东墙（车缝车间西墙，从走廊看）', title_en='Corridor east wall (view from the corridor)',
            segs=[seg(0, 6.56, (8.84, -19.5), (0, -1), (-1, 0), zh='走廊东墙', en='Corridor E wall')], ceil=3.2, ceil_zh='梁底 3.2 m（无吊顶）', doors=[], items=[], notes=[])
C3 = door(P_C3, 'C3', vdoor(fk, '车缝车间门'), UPPER_DOOR_H, '车缝车间门', 'Sewing workshop door')
cz, ce = WS['sew']
item(P_C3, 'C3-S1', 'S1-6', centered(C3, 'S1-6'), HDR, f'{cz}｜车间名 + 生产状态', f'{ce} | name + status', 'C3')
item(P_C3, 'C3-S2', 'S2', C3['u0'] - GAP_D - 0.57, S2Z, f'{cz}｜进入要求、生产状态、计划达成', f'{ce} | entry rules, status, plan vs actual', 'C3')
item(P_C3, 'C3-P3', 'P3', C3['u0'] - GAP_D - 0.57 - GAP - 0.317, P3Z, '区域责任卡（插卡可换）', 'Area owner card (insert)', 'C3')
item(P_C3, 'C3-P1', 'P1', C3['u1'] + GAP_D, P1Z, '进入须知（禁止 / 指令标志，受控）', 'Entry rules (statutory signs, controlled)', 'C3')
G(key='26-2F-C', fk=fk, zh='26栋2F 走廊：C3 车缝车间门', en='Bldg 26 2F corridor: C3 Sewing workshop door',
  ws={'C3': 'sew'}, panels=[P_C3], floor=floor_items(P_C3, C3, ['F0', 'X1']), bbox=[5.9, -27.0, 12.2, -18.6], view='从走廊看 · View from the corridor')

# ---------------------------------------------------------------- 6. 26栋1F 西面：D2 西北卷帘门、D1 西侧装卸口（外墙，室外看）
fk = '26-1F'
sD2, hD2 = p26('西北卷帘门')   # 12-02 西侧装卸口封墙（整层百万级无尘车间），D1 去掉
P_D2 = dict(key='26-1F-D2', fk=fk, title='西北卷帘门（室外看）', title_en='NW roller door (outside view)',
            segs=[seg(0, 7.0, (0.0, OY26 + 46.3), (0, -1), (-1, 0), zh='西外墙', en='W facade')], ceil=4.8, ceil_zh='2F 楼面约 +4.8 m', doors=[], items=[], notes=[], outdoor=True)
D2 = door(P_D2, 'D2', sD2, hD2, '西北卷帘门（模具 / 物料）', 'NW roller door (moulds / materials)', kind='roller')
mz, me = WS['mold']
item(P_D2, 'D2-S3', 'S3-9', centered(D2, 'S3-9'), hD2 + 0.15, f'{mz}｜模具 / 物料进出 + 卷帘门状态', f'{me} | moulds & materials + door status', 'D2')
item(P_D2, 'D2-P7', 'P7', D2['u1'] + GAP_D, 1.10, '户外安全牌：限速、注意叉车、门下禁止停留', 'Safety: speed limit, forklifts, no standing under door', 'D2')
P_D2i = dict(key='26-1F-D2i', fk=fk, title='西北卷帘门（室内面）', title_en='NW roller door (inside face)',
             segs=[seg(0, 7.0, (0.2, OY26 + 39.3), (0, 1), (1, 0), zh='西墙内面', en='W wall inside')], ceil=4.3, ceil_zh='梁底 4.3 m', doors=[], items=[], notes=[])
D2i = door(P_D2i, 'D2', [0.2, sD2[1], 0.2, sD2[3]], hD2, '西北卷帘门（室内）', 'NW roller door (inside)', kind='roller')
item(P_D2i, 'D2-S1', 'S1-9', centered(D2i, 'S1-9'), hD2 + 0.15, '卷帘门状态 / 叉车作业提示', 'Door status / forklift warning', 'D2')
def d_floor(d):
    s = d['s']; y0, y1 = min(s[1], s[3]), max(s[1], s[3])
    return [dict(id=f"{d['id']}-F5", tpl='F5', k='F', rect=[-0.6, round(y0, 3), 0.0, round(y1, 3)], door=d['id'], n=[-1, 0]),
            dict(id=f"{d['id']}-F5i", tpl='F5', k='F', rect=[0.2, round(y0, 3), 0.8, round(y1, 3)], door=d['id'], n=[1, 0]),
            dict(id=f"{d['id']}-X2", tpl='X2', k='X', rect=[-0.5, round(y0 - 0.35, 3), -0.3, round(y1 + 0.35, 3)], door=d['id'], n=[-1, 0])]
G(key='26-1F-D', fk=fk, zh='26栋1F 注塑车间西面大门：D2 西北卷帘门（西侧装卸口 12-02 封墙）', en='Bldg 26 1F molding hall west door: D2 NW roller door (W loading dock walled up 2 Dec)',
  ws={'D2': 'mold'}, panels=[P_D2, P_D2i], floor=d_floor(D2),
  bbox=None, plans=[[-3.6, 8.6, 5.4, 17.4]], view='室外看（西） · View from outside (west)')

DOOR_INFO = {   # 门 → 门类、楼层、中英文名
    'A1': ('A', '26栋3F', '无尘车间人员入口（更衣 / 风淋）', 'Cleanroom staff entry (gowning / air shower)'),
    'A1e': ('A', '26栋3F', '无尘车间疏散门（更衣区侧）', 'Cleanroom emergency exit (gowning-room side)'),
    'A2': ('A', '28栋2F', '无尘车间人员入口（更衣 / 风淋）', 'Cleanroom staff entry (gowning / air shower)'),
    'A2e': ('A', '28栋2F', '无尘车间疏散门（更衣区侧）', 'Cleanroom emergency exit (gowning-room side)'),
    'B1': ('B', '26栋3F', '无尘车间物料门（电梯厅）', 'Cleanroom material door (lift lobby)'),
    'B2': ('B', '28栋2F', '无尘车间物料门（电梯厅）', 'Cleanroom material door (lift lobby)'),
    'C1': ('C', '26栋3F', '包装车间门（电梯厅）', 'Packaging door (lift lobby)'),
    'C2': ('C', '28栋2F', '包装车间门（电梯厅）', 'Packaging door (lift lobby)'),
    'C3': ('C', '26栋2F', '车缝车间门（走廊）', 'Sewing workshop door (corridor)'),
    'D2': ('D', '26栋1F', '注塑车间西北卷帘门', 'Molding hall NW roller door'),
}
TYPES = [
    ('A', '无尘车间人员入口', 'Cleanroom staff entry', 'A1 26栋3F · A2 28栋2F', '风淋上方条屏 4×2；43″ 竖屏', '更衣流程 A1；风淋说明贴；疏散门紧急出口贴（26栋3F、28栋2F 更衣区疏散门门头）', '风淋出口粘尘垫'),
    ('B', '无尘车间物料门', 'Cleanroom material door', 'B1 26栋3F · B2 28栋2F', '门头条屏 6×2；43″ 竖屏', '进入须知 A2；区域责任卡 A4', '红色禁放框 + 地贴；车间侧粘尘垫；防撞护角'),
    ('C', '一般车间门', 'Workshop door', 'C1 26栋3F · C2 28栋2F · C3 26栋2F', '门头条屏 6×2；43″ 竖屏', '进入须知 A2；区域责任卡 A4', '红色禁放框 + 地贴；防撞护角'),
    ('D', '注塑车间外墙大门', 'Molding hall exterior door', 'D2 西北卷帘门', 'D2 户外条屏 9×2 + 室内条屏 9×2', '户外安全牌 600×800', '门洞内外黄黑带；防撞柱'),
]

# ============================================================== 世界坐标（三维页用）
def world_of(panel, u, off):
    for g in panel['segs']:
        if g['u0'] - 1e-6 <= u <= g['u1'] + 1e-6:
            t = u - g['u0']
            return (g['p0'][0] + g['d'][0] * t + g['n'][0] * off, g['p0'][1] + g['d'][1] * t + g['n'][1] * off), g['n']
    raise ValueError((panel['key'], u))

ALL_ITEMS = []   # 墙面件 + 地面件，带组 / 门信息
for g in GROUPS:
    for P in g['panels']:
        for it in P['items']:
            it['fk'] = g['fk']; it['group'] = g['key']; ALL_ITEMS.append(it)
    for f in g['floor']:
        f['fk'] = g['fk']; f['group'] = g['key']; ALL_ITEMS.append(f)

# ============================================================== 画布（矢量图元 → SVG / matplotlib PDF·PNG）
def tw(s, size):
    return sum(size * (1.0 if ord(c) > 0x2e80 else (0.62 if c.isupper() or c.isdigit() else 0.5)) for c in s)

class Cv:
    def __init__(s, w, h, unit='mm'):
        s.w, s.h, s.unit, s.L, s.order, s.cur = w, h, unit, {}, [], None
    def layer(s, key, label):
        if key not in s.L: s.L[key] = (label, []); s.order.append(key)
        s.cur = key; return s
    def _a(this, **o): this.L[this.cur][1].append(o)
    def rect(s, x, y, w, h, fill=None, stroke=None, sw=0.3, dash=None, op=1.0, r=0):
        s._a(t='rect', x=x, y=y, w=w, h=h, fill=fill, stroke=stroke, sw=sw, dash=dash, op=op, r=r)
    def line(s, pts, stroke='#000', sw=0.3, dash=None, op=1.0):
        s._a(t='line', pts=pts, stroke=stroke, sw=sw, dash=dash, op=op)
    def poly(s, pts, fill=None, stroke=None, sw=0.3, op=1.0):
        s._a(t='poly', pts=pts, fill=fill, stroke=stroke, sw=sw, op=op)
    def circle(s, cx, cy, r, fill=None, stroke=None, sw=0.3, op=1.0):
        s._a(t='circ', cx=cx, cy=cy, r=r, fill=fill, stroke=stroke, sw=sw, op=op)
    def text(s, x, y, txt, size, color='#1d2422', wt='normal', anchor='start', rot=0, maxw=0, op=1.0):
        if maxw and tw(txt, size) > maxw: size = size * maxw / tw(txt, size)
        s._a(t='text', x=x, y=y, s=txt, size=size, color=color, wt=wt, anchor=anchor, rot=rot, op=op)
    def hatch(s, x, y, w, h, c1, c2, per):
        s.rect(x, y, w, h, fill=c1)
        k = -h
        while k < w + h:
            pts = clip_rect([(x + k, y + h), (x + k + per / 2, y + h), (x + k + per / 2 + h, y), (x + k + h, y)], x, y, x + w, y + h)
            if len(pts) >= 3: s.poly(pts, fill=c2)
            k += per
    def embed(s, o, x, y, sc, skip=()):
        for key in o.order:
            if key in skip: continue
            for op in o.L[key][1]:
                q = dict(op)
                if 'x' in q: q['x'] = x + q['x'] * sc
                if 'y' in q: q['y'] = y + q['y'] * sc
                if 'cx' in q: q['cx'] = x + q['cx'] * sc; q['cy'] = y + q['cy'] * sc; q['r'] *= sc
                for k in ('w', 'h', 'size', 'r') if q['t'] != 'circ' else ('size',):
                    if k in q and q[k]: q[k] *= sc
                if 'pts' in q: q['pts'] = [(x + a * sc, y + b * sc) for a, b in q['pts']]
                if 'sw' in q and q['sw']: q['sw'] = max(q['sw'] * sc, 0.05)
                if q.get('dash'): q['dash'] = tuple(v * sc for v in q['dash'])
                s.L[s.cur][1].append(q)

def clip_rect(pts, x0, y0, x1, y1):
    def clip(pts, inside, inter):
        out = []
        for i in range(len(pts)):
            a, b = pts[i - 1], pts[i]
            ia, ib = inside(a), inside(b)
            if ib:
                if not ia: out.append(inter(a, b))
                out.append(b)
            elif ia: out.append(inter(a, b))
        return out
    def ix(xc):
        return lambda a, b: (xc, a[1] + (b[1] - a[1]) * (xc - a[0]) / (b[0] - a[0]))
    def iy(yc):
        return lambda a, b: (a[0] + (b[0] - a[0]) * (yc - a[1]) / (b[1] - a[1]), yc)
    for ins, it in [(lambda p: p[0] >= x0, ix(x0)), (lambda p: p[0] <= x1, ix(x1)), (lambda p: p[1] >= y0, iy(y0)), (lambda p: p[1] <= y1, iy(y1))]:
        pts = clip(pts, ins, it)
        if not pts: return []
    return pts

FONT_SVG = "'Microsoft YaHei','DengXian','PingFang SC',sans-serif"
def f(v): return f'{v:.3f}'.rstrip('0').rstrip('.')
def to_svg(cv, path, note=''):
    u = '' if cv.unit == 'px' else cv.unit
    o = ['<?xml version="1.0" encoding="UTF-8"?>',
         f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:inkscape="http://www.inkscape.org/namespaces/inkscape" width="{f(cv.w)}{u}" height="{f(cv.h)}{u}" viewBox="0 0 {f(cv.w)} {f(cv.h)}">']
    if note: o.append(f'<!-- {escape(note)} -->')
    for key in cv.order:
        lab, ops = cv.L[key]
        o.append(f'<g id="{key}" data-name="{escape(lab)}" inkscape:groupmode="layer" inkscape:label="{escape(lab)}">')
        for q in ops:
            st = []
            if q['t'] in ('rect', 'poly', 'circ'):
                st.append(f'fill="{q["fill"]}"' if q['fill'] else 'fill="none"')
            if q['t'] != 'text':
                if q.get('stroke'): st.append(f'stroke="{q["stroke"]}" stroke-width="{f(q["sw"])}"')
                if q.get('dash'): st.append(f'stroke-dasharray="{" ".join(f(v) for v in q["dash"])}"')
                if q.get('op', 1) < 1: st.append(f'opacity="{f(q["op"])}"')
            a = ' '.join(st)
            if q['t'] == 'rect':
                r = f' rx="{f(q["r"])}"' if q['r'] else ''
                o.append(f'<rect x="{f(q["x"])}" y="{f(q["y"])}" width="{f(q["w"])}" height="{f(q["h"])}"{r} {a}/>')
            elif q['t'] == 'line':
                o.append(f'<polyline points="{" ".join(f(x) + "," + f(y) for x, y in q["pts"])}" fill="none" {a}/>')
            elif q['t'] == 'poly':
                o.append(f'<polygon points="{" ".join(f(x) + "," + f(y) for x, y in q["pts"])}" {a}/>')
            elif q['t'] == 'circ':
                o.append(f'<circle cx="{f(q["cx"])}" cy="{f(q["cy"])}" r="{f(q["r"])}" {a}/>')
            elif q['t'] == 'text':
                anc = {'start': 'start', 'middle': 'middle', 'end': 'end'}[q['anchor']]
                tr = f' transform="rotate({q["rot"]} {f(q["x"])} {f(q["y"])})"' if q['rot'] else ''
                op = f' opacity="{f(q["op"])}"' if q.get('op', 1) < 1 else ''
                o.append(f'<text x="{f(q["x"])}" y="{f(q["y"])}" font-family="{FONT_SVG}" font-size="{f(q["size"])}" font-weight="{"bold" if q["wt"] == "bold" else "normal"}" fill="{q["color"]}" text-anchor="{anc}"{tr}{op}>{escape(q["s"])}</text>')
        o.append('</g>')
    o.append('</svg>')
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text('\n'.join(o), 'utf-8')

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import patches as mp
from matplotlib.font_manager import FontProperties
from matplotlib.backends.backend_pdf import PdfPages
matplotlib.rcParams['pdf.fonttype'] = 42
matplotlib.rcParams['lines.scale_dashes'] = False
FP = {'normal': FontProperties(fname='C:/Windows/Fonts/Deng.ttf'), 'bold': FontProperties(fname='C:/Windows/Fonts/Dengb.ttf')}

def to_fig(cv, upi):
    """upi：每英寸多少单位（mm → 25.4；px → 100，配 dpi 100）"""
    fig = plt.figure(figsize=(cv.w / upi, cv.h / upi))
    ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, cv.w); ax.set_ylim(cv.h, 0); ax.axis('off')
    k = 72 / upi
    zo = 0
    for key in cv.order:
        for q in cv.L[key][1]:
            zo += 1
            ls = (0, tuple(v * k for v in q['dash'])) if q.get('dash') else 'solid'
            lw = q.get('sw', 0) * k if q.get('stroke') else 0
            ec = q.get('stroke') or 'none'
            if q['t'] == 'rect':
                if q['r']:
                    p = mp.FancyBboxPatch((q['x'], q['y']), q['w'], q['h'], boxstyle=f'round,pad=0,rounding_size={q["r"]}', fc=q['fill'] or 'none', ec=ec, lw=lw, ls=ls, alpha=q['op'], zorder=zo)
                else:
                    p = mp.Rectangle((q['x'], q['y']), q['w'], q['h'], fc=q['fill'] or 'none', ec=ec, lw=lw, ls=ls, alpha=q['op'], zorder=zo)
                ax.add_patch(p)
            elif q['t'] == 'poly':
                ax.add_patch(mp.Polygon(q['pts'], closed=True, fc=q['fill'] or 'none', ec=ec, lw=lw, alpha=q['op'], zorder=zo))
            elif q['t'] == 'circ':
                ax.add_patch(mp.Circle((q['cx'], q['cy']), q['r'], fc=q['fill'] or 'none', ec=ec, lw=lw, alpha=q['op'], zorder=zo))
            elif q['t'] == 'line':
                xs, ys = zip(*q['pts'])
                ax.plot(xs, ys, color=q['stroke'], lw=q['sw'] * k, ls=ls, alpha=q['op'], zorder=zo, solid_capstyle='butt')
            elif q['t'] == 'text':
                ax.text(q['x'], q['y'], q['s'], fontproperties=FP[q['wt']], fontsize=q['size'] * k, color=q['color'],
                        ha={'start': 'left', 'middle': 'center', 'end': 'right'}[q['anchor']], va='baseline', rotation=-q['rot'], rotation_mode='anchor', alpha=q['op'], zorder=zo)
    return fig

def to_pdf(cv, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    fig = to_fig(cv, 25.4); fig.savefig(path); plt.close(fig)

def to_png(cv, path, upi=100, dpi=100):
    path.parent.mkdir(parents=True, exist_ok=True)
    fig = to_fig(cv, upi); fig.savefig(path, dpi=dpi); plt.close(fig)

# ============================================================== 屏幕画面模板（像素）
GREEN, YELLOW, RED, GREY, BLUE, ORANGE = '#1f9d55', '#f2c12e', '#d93a3a', '#6b7680', '#2f6fd0', '#f08a24'
ZONE, SAFE, TRIM = '#16a34a', '#06a3c4', '#e0218a'
STATES = [('生产中', 'RUNNING', GREEN), ('清场中', 'LINE CLEARANCE', YELLOW), ('停用', 'IDLE', GREY), ('异常 · 禁止进入', 'STOP · NO ENTRY', RED)]

def zone(cv, x, y, w, h, label, size, color=ZONE):
    cv.rect(x, y, w, h, stroke=color, sw=max(size * 0.08, 0.2), dash=(size * 0.35, size * 0.25))
    cv.text(x + size * 0.3, y + size * 1.05, label, size, color, 'bold', maxw=w - size * 0.6)

def scr_header(key):
    t = TPL[key]; W, H = t['px']; mw, mh = t['mod']
    out = key.startswith('S3')
    cv = Cv(W, H, 'px')
    m = 4 if H < 100 else 6
    cv.layer('Background', '00 底色 Background').rect(0, 0, W, H, fill='#0b1620')
    cv.layer('Modules', '01 模块拼缝（参考，不出图）Module seams – guide')
    for x in range(mw, W, mw): cv.line([(x, 0), (x, H)], '#3b5163', 1, dash=(4, 4))
    for y in range(mh, H, mh): cv.line([(0, y), (W, y)], '#3b5163', 1, dash=(4, 4))
    cv.layer('Safe', '02 安全边距（参考）Safe margin – guide').rect(m, m, W - 2 * m, H - 2 * m, stroke=SAFE, sw=1.5, dash=(6, 4))
    st = 170 if out else (150 if W <= 512 else 170)
    ic = H - 2 * m
    nx0 = m + ic + 12
    nw = W - m - st - 10 - nx0
    lab = 9 if H < 100 else 11
    cv.layer('Zones', '03 文字区（参考）Text zones – guide')
    zone(cv, m, m, ic, ic, '标识 ICON', lab)
    zone(cv, nx0, m, nw, ic, '车间名 中 / EN  NAME', lab)
    zone(cv, W - m - st, m, st, ic, '状态 STATUS', lab)
    cv.layer('Sample', '04 示意内容（替换）Sample content – replace')
    cv.rect(m + 4, m + 4, ic - 8, ic - 8, fill='#21867a', r=8)
    cv.text(m + ic / 2, m + ic * 0.62, '3F', ic * 0.42, '#ffffff', 'bold', 'middle')
    zh, en = {'S1-4': ('洁净区入口', 'CLEANROOM ENTRY'), 'S1-6': ('塑料包胶类组装车间', 'PLASTIC & OVERMOLD ASSEMBLY')}.get(key, ('注塑车间', 'INJECTION MOLDING'))
    cv.text(nx0 + 4, m + ic * 0.56, zh, ic * 0.46, '#ffffff', 'bold', maxw=nw - 8)
    cv.text(nx0 + 4, m + ic * 0.92, en, ic * 0.2, '#9fb4c6', 'bold', maxw=nw - 8)
    sx = W - m - st
    cv.rect(sx + 4, m + 4, st - 8, ic - 8, fill=GREEN, r=6)
    cv.text(sx + st / 2, m + ic * 0.56, '生产中', ic * 0.38, '#ffffff', 'bold', 'middle', maxw=st - 16)
    cv.text(sx + st / 2, m + ic * 0.86, 'RUNNING', ic * 0.17, '#e6f4ea', 'bold', 'middle', maxw=st - 16)
    return cv

def scr_portrait():
    W, H = 1080, 1920
    cv = Cv(W, H, 'px'); m = 48
    cv.layer('Background', '00 底色 Background').rect(0, 0, W, H, fill='#f4f6f5')
    cv.layer('Safe', '01 安全边距 48 px（参考）Safe margin – guide').rect(m, m, W - 2 * m, H - 2 * m, stroke=SAFE, sw=2, dash=(10, 6))
    Z = [('Z1 标题 车间名 中 / EN · 楼层 · 区域代号  TITLE', 0, 300), ('Z2 状态 生产中 / 清场中 / 停用 + 产品 / 批号  STATUS', 300, 520),
         ('Z3 进入要求 图标 3×2  ENTRY RULES (icons)', 540, 1240), ('Z4 数据 2×2：温湿度压差 / 计划达成  DATA TILES', 1260, 1680),
         ('Z5 负责人 · 时间  OWNER · CLOCK', 1700, 1872)]
    cv.layer('Zones', '02 文字区（参考）Text zones – guide')
    for lab, y0, y1 in Z: zone(cv, m, max(y0, m), W - 2 * m, y1 - max(y0, m), lab, 22)
    cv.layer('Sample', '03 示意内容（替换）Sample content – replace')
    cv.rect(0, 0, W, 300, fill='#12324f')
    cv.rect(m, 70, 230, 64, fill='#21867a', r=10); cv.text(m + 115, 114, '26栋 3F · B1', 34, '#ffffff', 'bold', 'middle')
    cv.text(m, 212, '塑料包胶类组装车间', 84, '#ffffff', 'bold', maxw=W - 2 * m)
    cv.text(m, 270, 'PLASTIC & OVERMOLD ASSEMBLY · CLEANROOM', 36, '#a9c3da', 'bold', maxw=W - 2 * m)
    cv.rect(0, 300, W, 220, fill=GREEN)
    cv.text(m, 420, '生产中', 104, '#ffffff', 'bold'); cv.text(m + 340, 420, 'RUNNING', 52, '#e6f4ea', 'bold')
    cv.text(m, 485, '产品 Product ______    批号 Lot ______', 36, '#ffffff', maxw=W - 2 * m)
    cv.text(m, 606, '进入要求  Entry requirements', 40, '#1d2422', 'bold')
    icons = [('穿洁净服', 'Cleanroom suit'), ('戴帽', 'Hair cover'), ('戴口罩', 'Face mask'), ('换鞋 / 鞋套', 'Shoe covers'), ('防静电手环', 'ESD wrist strap'), ('风淋后进入', 'Air shower first')]
    for i, (zh, en) in enumerate(icons):
        cx, cy = m + 164 + (i % 3) * 328, 760 + (i // 3) * 300
        cv.circle(cx, cy, 92, fill=BLUE); cv.text(cx, cy + 14, '图标', 40, '#ffffff', 'bold', 'middle')
        cv.text(cx, cy + 140, zh, 36, '#1d2422', 'bold', 'middle'); cv.text(cx, cy + 180, en, 24, '#5b6662', 'normal', 'middle')
    tiles = [('温度', 'Temp', '— ℃'), ('湿度', 'RH', '— %'), ('压差', 'ΔP', '— Pa'), ('洁净级别', 'Class', '待定 TBC')]
    for i, (zh, en, v) in enumerate(tiles):
        x, y = m + (i % 2) * 504, 1290 + (i // 2) * 200
        cv.rect(x, y, 480, 180, fill='#ffffff', stroke='#c9d2cf', sw=2, r=14)
        cv.text(x + 24, y + 54, f'{zh} {en}', 32, '#5b6662', 'bold'); cv.text(x + 24, y + 148, v, 72, '#12324f', 'bold', maxw=430)
    cv.rect(m, 1710, 120, 150, fill='#d7dedb', r=8); cv.text(m + 60, 1795, '照片', 28, '#5b6662', 'normal', 'middle')
    cv.text(m + 150, 1765, '车间负责人 Owner  ______', 34, '#1d2422', 'bold'); cv.text(m + 150, 1825, '电话 Tel  ______    当班 On shift  __ 人', 30, '#3a4046')
    cv.text(W - m, 1825, 'YYYY-MM-DD hh:mm', 30, '#3a4046', 'bold', 'end')
    return cv

# ============================================================== 印刷画面模板（mm，含出血）
def pr_base(key):
    t = TPL[key]; tw_, th = t['trim']; b = t['bleed']
    cv = Cv(tw_ + 2 * b, th + 2 * b, 'mm')
    return cv, t, tw_, th, b

def pr_guides(cv, t, tw_, th, b):
    s = t['safe']; lip = t['lip']
    cv.layer('Trim', '90 裁切线（参考）Trim – guide').rect(b, b, tw_, th, stroke=TRIM, sw=0.35)
    if lip: cv.layer('FrameLip', '91 画框压边（参考）Frame lip – guide').rect(b + lip, b + lip, tw_ - 2 * lip, th - 2 * lip, stroke='#d93a3a', sw=0.3, dash=(3, 2))
    cv.layer('Safe', '92 安全区（参考）Safe area – guide').rect(b + s, b + s, tw_ - 2 * s, th - 2 * s, stroke=SAFE, sw=0.35, dash=(4, 2))
    cv.layer('Bleed', '93 出血边（参考）Bleed edge – guide').rect(0, 0, tw_ + 2 * b, th + 2 * b, stroke=TRIM, sw=0.2, dash=(1.5, 1.5))

def doc_footer(cv, x, y, w, size):
    cv.rect(x, y - size * 1.6, w, size * 2.2, fill='#eef1f0')
    cv.text(x + size * 0.6, y, '文件编号 Doc No. ______   版本 Rev __   生效 Effective ____-__-__   批准 Approved ____', size, '#3a4046', maxw=w - size * 1.2)

def p1():
    cv, t, W, H, b = pr_base('P1'); s = t['safe']
    cv.layer('Background', '00 底色 Background').rect(0, 0, W + 2 * b, H + 2 * b, fill='#ffffff')
    cv.layer('Zones', '01 文字区（参考）Text zones – guide')
    zs = [('标题 TITLE', 0, 112), ('指令标志 3×2 MANDATORY SIGNS', 128, 332), ('禁止标志 3×1 PROHIBITION SIGNS', 344, 452), ('规则 RULES', 464, 540), ('受控信息 DOC CONTROL', 548, 574)]
    for lab, y0, y1 in zs: zone(cv, b + s, b + max(y0, s), W - 2 * s, y1 - max(y0, s), lab, 4.2)
    cv.layer('Sample', '02 示意内容（替换）Sample content – replace')
    cv.rect(0, 0, W + 2 * b, b + 112, fill='#12324f')
    cv.text(b + s, b + 62, '进入须知', 34, '#ffffff', 'bold'); cv.text(b + s + 150, b + 62, 'ENTRY RULES', 16, '#a9c3da', 'bold')
    cv.text(b + s, b + 96, '塑料包胶类组装车间 · Plastic & Overmold Assembly', 11, '#ffffff', maxw=W - 2 * s)
    man = [('必须穿工作服', 'Wear workwear'), ('必须戴工作帽', 'Wear hair cover'), ('必须戴口罩', 'Wear face mask'), ('必须换鞋 / 鞋套', 'Shoe covers'), ('必须戴防静电手环', 'ESD wrist strap'), ('必须洗手消毒', 'Wash & sanitise')]
    cw = (W - 2 * s) / 3
    for i, (zh, en) in enumerate(man):
        cx, cy = b + s + cw * (i % 3) + cw / 2, b + 170 + (i // 3) * 92
        cv.circle(cx, cy, 26, fill=BLUE); cv.text(cx, cy + 4, '图标', 9, '#ffffff', 'bold', 'middle')
        cv.text(cx, cy + 40, zh, 7.5, '#1d2422', 'bold', 'middle', maxw=cw - 8); cv.text(cx, cy + 49, en, 5.5, '#5b6662', 'normal', 'middle', maxw=cw - 8)
    pro = [('禁止吸烟', 'No smoking'), ('禁止饮食', 'No food or drink'), ('非本区人员禁止入内', 'Authorised staff only')]
    for i, (zh, en) in enumerate(pro):
        cx, cy = b + s + cw * i + cw / 2, b + 384
        cv.circle(cx, cy, 26, fill='#ffffff', stroke=RED, sw=4.5); cv.line([(cx - 18, cy - 18), (cx + 18, cy + 18)], RED, 4.5)
        cv.text(cx, cy + 40, zh, 7.5, '#1d2422', 'bold', 'middle', maxw=cw - 8); cv.text(cx, cy + 49, en, 5.5, '#5b6662', 'normal', 'middle', maxw=cw - 8)
    for i, ln in enumerate(['1. 个人物品放更衣柜，不带入车间 · Personal items stay in lockers', '2. 进出随手关门 · Keep doors closed', '3. 物料走物料门，人员走更衣 / 风淋 · Materials and people use separate doors']):
        cv.text(b + s + 4, b + 486 + i * 15, ln, 7, '#1d2422', maxw=W - 2 * s - 8)
    doc_footer(cv, b + s, b + 566, W - 2 * s, 5.5)
    pr_guides(cv, t, W, H, b); return cv

def p3():
    cv, t, W, H, b = pr_base('P3'); s = t['safe']
    cv.layer('Background', '00 底色 Background').rect(0, 0, W + 2 * b, H + 2 * b, fill='#ffffff')
    cv.layer('Zones', '01 文字区（参考）Text zones – guide')
    for lab, x, y, w, h in [('标题 TITLE', s, s, W - 2 * s, 30), ('照片 PHOTO 60×80', s, 52, 64, 84), ('信息 FIELDS', 88, 52, W - 88 - s, 84), ('6S 检查 CHECK', s, 146, W - 2 * s, 36), ('受控 DOC', s, 186, W - 2 * s, H - 186 - s)]:
        zone(cv, b + x, b + y, w, h, lab, 3.2)
    cv.layer('Sample', '02 示意内容（替换）Sample content – replace')
    cv.rect(0, 0, W + 2 * b, b + 40, fill='#21867a'); cv.text(b + s + 2, b + 30, '区域责任卡  AREA OWNER', 15, '#ffffff', 'bold', maxw=W - 2 * s)
    cv.rect(b + s + 2, b + 54, 60, 80, fill='#d7dedb'); cv.text(b + s + 32, b + 98, '照片 Photo', 6, '#5b6662', 'normal', 'middle')
    for i, (zh, en) in enumerate([('区域', 'Area'), ('责任人', 'Owner'), ('电话', 'Tel'), ('班组', 'Team')]):
        y = b + 66 + i * 19
        cv.text(b + 92, y, f'{zh} {en}', 7.5, '#5b6662', 'bold'); cv.line([(b + 140, y + 1), (b + W - s - 2, y + 1)], '#9aa5ad', 0.3)
    for i in range(12):
        x = b + s + 2 + i * ((W - 2 * s - 4) / 12)
        cv.rect(x, b + 150, (W - 2 * s - 4) / 12 - 2, 28, stroke='#9aa5ad', sw=0.3); cv.text(x + 2, b + 156, f'{i + 1}月', 4.5, '#5b6662')
    doc_footer(cv, b + s, b + H - s - 2, W - 2 * s, 4)
    pr_guides(cv, t, W, H, b); return cv

def p4():
    cv, t, W, H, b = pr_base('P4'); s = t['safe']
    cv.layer('Background', '00 底色 Background').rect(0, 0, W + 2 * b, H + 2 * b, fill='#ffffff')
    cw, gx, ch, gy, y0 = 262, 20, 150, 13, 150
    cv.layer('Zones', '01 文字区（参考）Text zones – guide')
    zone(cv, b + s, b + s, W - 2 * s, 130 - s, '标题 TITLE', 6)
    for i in range(8):
        zone(cv, b + s + (i % 2) * (cw + gx), b + y0 + (i // 2) * (ch + gy), cw, ch, f'步骤 STEP {i + 1}：照片 + 说明', 5)
    zone(cv, b + s, b + 796, W - 2 * s, 20, '受控 DOC', 5)
    cv.layer('Sample', '02 示意内容（替换）Sample content – replace')
    cv.rect(0, 0, W + 2 * b, b + 130, fill='#12324f')
    cv.text(b + s, b + 74, '更衣流程', 44, '#ffffff', 'bold'); cv.text(b + s + 200, b + 74, 'GOWNING PROCEDURE', 20, '#a9c3da', 'bold')
    cv.text(b + s, b + 112, '塑料包胶类组装车间（无尘）· 每次进入都按此顺序 · Follow every time you enter', 12, '#ffffff', maxw=W - 2 * s)
    steps = [('换鞋', 'Change shoes'), ('脱外衣、存个人物品', 'Store coat & personal items'), ('洗手', 'Wash hands'), ('手部消毒', 'Sanitise hands'),
             ('戴帽（头发全部收进）', 'Hair cover'), ('穿洁净服', 'Cleanroom suit'), ('戴口罩、手套', 'Mask & gloves'), ('镜前检查 → 风淋', 'Mirror check → air shower')]
    for i, (zh, en) in enumerate(steps):
        x, y = b + s + (i % 2) * (cw + gx), b + y0 + (i // 2) * (ch + gy)
        cv.rect(x, y, cw, ch, fill='#f4f6f5', r=6)
        cv.circle(x + 22, y + 22, 15, fill=BLUE); cv.text(x + 22, y + 28, str(i + 1), 16, '#ffffff', 'bold', 'middle')
        cv.rect(x + 46, y + 10, cw - 56, 96, fill='#d7dedb'); cv.text(x + 46 + (cw - 56) / 2, y + 62, '照片 / 图示 Photo', 9, '#5b6662', 'normal', 'middle')
        cv.text(x + 12, y + 126, zh, 13, '#1d2422', 'bold', maxw=cw - 24); cv.text(x + 12, y + 142, en, 9, '#5b6662', maxw=cw - 24)
    doc_footer(cv, b + s, b + 810, W - 2 * s, 7)
    pr_guides(cv, t, W, H, b); return cv

def p5():
    cv, t, W, H, b = pr_base('P5'); s = t['safe']
    cv.layer('Background', '00 底色 Background').rect(0, 0, W + 2 * b, H + 2 * b, fill='#ffffff')
    cv.layer('Zones', '01 文字区（参考）Text zones – guide')
    zone(cv, b + s, b + s, W - 2 * s, 44 - s, '标题 TITLE', 3)
    zone(cv, b + s, b + 54, W - 2 * s, 196, '步骤 STEPS ×4', 3)
    zone(cv, b + s, b + 258, W - 2 * s, H - 258 - s, '注意 NOTES', 3)
    cv.layer('Sample', '02 示意内容（替换）Sample content – replace')
    cv.rect(0, 0, W + 2 * b, b + 44, fill='#12324f'); cv.text(b + s, b + 30, '风淋  AIR SHOWER', 15, '#ffffff', 'bold', maxw=W - 2 * s)
    for i, (zh, en) in enumerate([('关好外门', 'Close outer door'), ('双臂上举、转身', 'Raise arms, turn around'), ('吹淋结束再开内门', 'Wait for the cycle to end'), ('两门不同时打开', 'Never open both doors')]):
        y = b + 62 + i * 48
        cv.circle(b + s + 12, y + 14, 10, fill=BLUE); cv.text(b + s + 12, y + 18, str(i + 1), 10, '#ffffff', 'bold', 'middle')
        cv.text(b + s + 28, y + 14, zh, 9, '#1d2422', 'bold', maxw=W - 2 * s - 30); cv.text(b + s + 28, y + 25, en, 6, '#5b6662', maxw=W - 2 * s - 30)
    cv.text(b + s, b + 272, '吹淋时间按设备设定 · Cycle time per equipment setting', 5.5, '#3a4046', maxw=W - 2 * s)
    pr_guides(cv, t, W, H, b); return cv

def p6():
    cv, t, W, H, b = pr_base('P6'); s = t['safe']
    cv.layer('Background', '00 底色 Background').rect(0, 0, W + 2 * b, H + 2 * b, fill='#ffffff')
    cv.layer('Zones', '01 文字区（参考）Text zones – guide')
    zone(cv, b + s, b + s, 126, 126, '出口图标 EXIT ICON', 4); zone(cv, b + 150, b + s, W - 150 - s, 126, '紧急出口 EXIT TEXT', 4)
    zone(cv, b + s, b + 162, 110, H - 162 - s, '禁止图标 NO-ENTRY', 4); zone(cv, b + 134, b + 162, W - 134 - s, H - 162 - s, '禁止进入 TEXT', 4)
    cv.layer('Sample', '02 示意内容（替换）Sample content – replace')
    cv.rect(0, 0, W + 2 * b, b + 150, fill='#12a05c')
    cv.rect(b + s + 8, b + s + 8, 110, 110, stroke='#ffffff', sw=3); cv.text(b + s + 63, b + 82, '出口图标', 14, '#ffffff', 'bold', 'middle')
    cv.text(b + 160, b + 74, '紧急出口', 44, '#ffffff', 'bold'); cv.text(b + 160, b + 112, 'EMERGENCY EXIT', 22, '#e6f4ea', 'bold')
    cv.rect(0, b + 150, W + 2 * b, H + b - 150, fill='#ffffff')
    cx, cy = b + s + 55, b + 222
    cv.circle(cx, cy, 44, fill='#ffffff', stroke=RED, sw=8); cv.line([(cx - 31, cy - 31), (cx + 31, cy + 31)], RED, 8)
    cv.text(b + 140, b + 214, '非紧急情况禁止由此进入洁净区', 20, RED, 'bold', maxw=W - 140 - s)
    cv.text(b + 140, b + 244, 'NO ENTRY TO THE CLEANROOM · USE THE GOWNING ROOM', 10, '#3a4046', 'bold', maxw=W - 140 - s)
    pr_guides(cv, t, W, H, b); return cv

def p7():
    cv, t, W, H, b = pr_base('P7'); s = t['safe']
    cv.layer('Background', '00 底色 Background').rect(0, 0, W + 2 * b, H + 2 * b, fill='#ffffff')
    cv.layer('Zones', '01 文字区（参考）Text zones – guide')
    zone(cv, b + s, b + s, W - 2 * s, 150 - s, '标题 TITLE', 7)
    for i in range(4): zone(cv, b + s + (i % 2) * 275, b + 170 + (i // 2) * 260, 265, 250, f'标志 SIGN {i + 1}', 7)
    zone(cv, b + s, b + 700, W - 2 * s, 70, '位置 LOCATION', 7)
    cv.layer('Holes', '03 安装孔 φ6（参考）Fixing holes – guide')
    for hx, hy in [(25, 25), (W - 25, 25), (25, H - 25), (W - 25, H - 25)]: cv.circle(b + hx, b + hy, 3, stroke='#000000', sw=0.4)
    cv.layer('Sample', '02 示意内容（替换）Sample content – replace')
    cv.rect(0, 0, W + 2 * b, b + 150, fill=YELLOW); cv.text(b + s, b + 100, '注意安全', 64, '#1f2326', 'bold'); cv.text(b + s + 290, b + 100, 'CAUTION', 34, '#1f2326', 'bold')
    sg = [('限速 5 km/h', 'Speed limit 5 km/h', 'limit'), ('当心叉车', 'Forklifts operating', 'warn'), ('门下禁止停留', 'No standing under door', 'no'), ('人员走人行通道', 'Pedestrians use walkway', 'man')]
    for i, (zh, en, k) in enumerate(sg):
        x, y = b + s + (i % 2) * 275, b + 170 + (i // 2) * 260
        cx, cy = x + 132, y + 100
        if k == 'warn':
            cv.poly([(cx, cy - 72), (cx + 82, cy + 62), (cx - 82, cy + 62)], fill=YELLOW, stroke='#1f2326', sw=8)
        elif k == 'man':
            cv.circle(cx, cy, 72, fill=BLUE); cv.text(cx, cy + 10, '图标', 28, '#ffffff', 'bold', 'middle')
        else:
            cv.circle(cx, cy, 72, fill='#ffffff', stroke=RED, sw=12)
            if k == 'no': cv.line([(cx - 51, cy - 51), (cx + 51, cy + 51)], RED, 12)
            else: cv.text(cx, cy + 20, '5', 60, '#1f2326', 'bold', 'middle')
        cv.text(cx, y + 210, zh, 26, '#1f2326', 'bold', 'middle', maxw=250); cv.text(cx, y + 238, en, 14, '#3a4046', 'normal', 'middle', maxw=250)
    cv.text(b + s, b + 748, '26栋 1F 注塑车间 · 卸货口  Bldg 26 1F Molding hall · Loading dock', 18, '#3a4046', 'bold', maxw=W - 2 * s)
    pr_guides(cv, t, W, H, b); return cv

def p8():
    cv, t, W, H, b = pr_base('P8'); s = t['safe']
    cv.layer('Background', '00 底色 Background').rect(0, 0, W + 2 * b, H + 2 * b, fill='#12324f')
    cv.layer('Zones', '01 文字区（参考）Text zones – guide')
    zone(cv, b + s, b + s, 280, H - 2 * s, '标志 LOGO', 12); zone(cv, b + 340, b + s, W - 340 - s, 200, '中文名 NAME (CN)', 12)
    zone(cv, b + 340, b + 250, W - 340 - s - 260, H - 250 - s, 'EN', 12); zone(cv, b + W - s - 240, b + 250, 240, H - 250 - s, '门号 CODE', 12)
    cv.layer('Sample', '02 示意内容（替换）Sample content – replace')
    cv.rect(b + s + 20, b + s + 30, 240, 280, fill='#1d4a72', r=12); cv.text(b + s + 140, b + 210, 'LOGO', 52, '#ffffff', 'bold', 'middle')
    cv.text(b + 350, b + 190, '注塑车间 · 卸货口', 120, '#ffffff', 'bold', maxw=W - 360 - s)
    cv.text(b + 350, b + 330, 'INJECTION MOLDING · LOADING DOCK', 44, '#a9c3da', 'bold', maxw=W - 350 - s - 270)
    cv.rect(b + W - s - 230, b + 262, 220, 98, fill=YELLOW, r=10); cv.text(b + W - s - 120, b + 332, '26-1F D1', 50, '#1f2326', 'bold', 'middle')
    pr_guides(cv, t, W, H, b); return cv

def f1():
    cv, t, W, H, b = pr_base('F1'); s = t['safe']
    cv.layer('Background', '00 底色 Background').rect(0, 0, W + 2 * b, H + 2 * b, fill='#ffffff')
    cv.layer('Zones', '01 文字区（参考）Text zones – guide'); zone(cv, b + s + 20, b + s + 20, W - 2 * s - 40, H - 2 * s - 40, '文字 TEXT（两种：物料门 / 一般门）', 8)
    cv.layer('Sample', '02 示意内容（替换）Sample content – replace')
    cv.rect(b + 12, b + 12, W - 24, H - 24, stroke=RED, sw=18)
    cv.text(b + W / 2, b + 150, '物料入口 · 保持畅通', 82, RED, 'bold', 'middle', maxw=W - 2 * s - 60)
    cv.text(b + W / 2, b + 214, 'MATERIAL ENTRY · KEEP CLEAR', 38, '#1f2326', 'bold', 'middle', maxw=W - 2 * s - 60)
    pr_guides(cv, t, W, H, b); return cv

ART = {}
def file_of(key, ext):
    t = TPL[key]
    if t['k'] == 'S':
        return f"{key}_{t['zh'].replace(' ', '').replace('″', 'in')}_{t['px'][0]}x{t['px'][1]}px.{ext}"
    return f"{key}_{t['zh'].replace(' ', '')}_{t['trim'][0]}x{t['trim'][1]}mm.{ext}"

# ============================================================== 立面（总图里 + 1:10 模板）
def kz(k): return KC[k]

def draw_panel(cv, P, x0, y0, sc, fs=2.0, dims=True, title=True):
    """P：一段展开立面；(x0, y0)：左上；sc：图上 mm / 实际 m；返回占的高度"""
    top = P['ceil']
    U0, U1 = P['segs'][0]['u0'], P['segs'][-1]['u1']
    X = lambda u: x0 + (u - U0) * sc
    Y = lambda z: y0 + (top - z) * sc
    cv.layer('Ref', '00 参考：墙、门、地面、吊顶（锁定）Reference – lock')
    if title:
        cv.text(x0, y0 - fs * 1.2, f"{P['title']}  {P['title_en']}", fs * 1.15, '#1d2422', 'bold')
    for g in P['segs']:
        cv.rect(X(g['u0']), Y(top), (g['u1'] - g['u0']) * sc, top * sc, fill='#eceeed' if not P.get('outdoor') else '#e8e2d8', stroke='#9aa3a8', sw=fs * 0.06)
        if g.get('booth'):
            cv.rect(X(g['u0']), Y(g['booth']), (g['u1'] - g['u0']) * sc, g['booth'] * sc, fill='#d5dde3', stroke='#5f6e7a', sw=fs * 0.1)
            cv.text(X((g['u0'] + g['u1']) / 2), Y(g['booth']) - fs * 0.5 + fs * 1.6, '风淋室 Air shower', fs * 0.75, '#3a4046', 'normal', 'middle', maxw=(g['u1'] - g['u0']) * sc)
        if g.get('recess'):
            cv.text(X(g['u0']) + fs * 0.4, Y(top) + fs * 1.3, f"后退 {g['recess']:.2f} m · recessed", fs * 0.75, '#5f6e7a')
        if g.get('lockers'):
            a, c = g['lockers']
            cv.hatch(X(a), Y(1.8), (c - a) * sc, 1.8 * sc, '#cfd4d2', '#b5bcb9', fs * 1.2)
            cv.text(X((a + c) / 2), Y(0.9), '更衣柜', fs * 0.8, '#3a4046', 'bold', 'middle'); cv.text(X((a + c) / 2), Y(0.9) + fs, 'Lockers', fs * 0.7, '#3a4046', 'normal', 'middle')
    for g in P['segs'][1:]:
        cv.line([(X(g['u0']), Y(top)), (X(g['u0']), Y(0))], '#5f6e7a', fs * 0.08, dash=(fs * 0.6, fs * 0.4))
        if not P['segs'][0].get('booth') and not g.get('booth') and not g.get('recess') and g['d'] != P['segs'][0]['d']:
            cv.text(X(g['u0']) + fs * 0.3, Y(top) + fs * 1.3, '转角 corner', fs * 0.75, '#5f6e7a')
    for d in P['doors']:
        w = (d['u1'] - d['u0']) * sc
        fill = '#ffffff' if d['kind'] != 'roller' else '#cdd3d6'
        cv.rect(X(d['u0']), Y(d['h']), w, d['h'] * sc, fill=fill, stroke='#3a4046', sw=fs * 0.12)
        if d['kind'] == 'roller':
            for k in range(1, int(d['h'] / 0.25)):
                cv.line([(X(d['u0']), Y(k * 0.25)), (X(d['u1']), Y(k * 0.25))], '#9aa3a8', fs * 0.04)
        elif d['kind'] == 'door' and d['u1'] - d['u0'] > 1.2:
            cv.line([(X((d['u0'] + d['u1']) / 2), Y(d['h'])), (X((d['u0'] + d['u1']) / 2), Y(0))], '#3a4046', fs * 0.06)
        cv.text(X((d['u0'] + d['u1']) / 2), Y(d['h'] * 0.55), d['id'], fs * 1.6, '#1d2422', 'bold', 'middle')
        cv.text(X((d['u0'] + d['u1']) / 2), Y(d['h'] * 0.55) + fs * 1.3, d['zh'], fs * 0.75, '#3a4046', 'normal', 'middle', maxw=w * 0.95)
        cv.text(X((d['u0'] + d['u1']) / 2), Y(d['h'] * 0.55) + fs * 2.3, f"{(d['u1'] - d['u0']) * 1000:.0f} × {d['h'] * 1000:.0f}", fs * 0.75, '#3a4046', 'normal', 'middle', maxw=w * 0.95)
    cv.line([(X(U0) - fs, Y(0)), (X(U1) + fs, Y(0))], '#1f2326', fs * 0.25)
    if P['ceil_zh']:
        cv.line([(X(U0), Y(top)), (X(U1), Y(top))], '#5f6e7a', fs * 0.12, dash=(fs * 1.2, fs * 0.6))
        cv.text(X(U1), Y(top) - fs * 0.4, P['ceil_zh'], fs * 0.75, '#5f6e7a', 'normal', 'end')
    for i, n in enumerate(P.get('notes', [])):
        cv.text(X(U0), Y(0) + fs * (4.6 + i * 1.1), n, fs * 0.75, '#b45309', 'bold')
    cv.layer('Items', '01 展示区：屏幕（蓝）/ 印刷（橙）Display areas – screens blue, prints orange')
    for it in P['items']:
        t = TPL[it['tpl']]; c = kz(it['k'])
        x, y, w, h = X(it['u0']), Y(it['z1']), (it['u1'] - it['u0']) * sc, (it['z1'] - it['z0']) * sc
        cv.rect(x, y, w, h, fill=c, op=0.22); cv.rect(x, y, w, h, stroke=c, sw=fs * 0.12)
        if it['tpl'] == 'S2':   # 可视区
            a = t['active']; ix = (t['mm'][0] - a[0]) / 2000 * sc; iy = (t['mm'][1] - a[1]) / 2000 * sc
            cv.rect(x + ix, y + iy, w - 2 * ix, h - 2 * iy, stroke=c, sw=fs * 0.06, dash=(fs * 0.4, fs * 0.3))
        lab1, lab2 = it['id'], f"{t['mm'][0]}×{t['mm'][1]} · 底 {it['z0'] * 1000:.0f}"
        if w > tw(lab1, fs * 0.95) * 1.05 and h > fs * 2.6:
            cv.text(x + w / 2, y + h / 2 - fs * 0.15, lab1, fs * 0.95, c, 'bold', 'middle', maxw=w * 0.92)
            cv.text(x + w / 2, y + h / 2 + fs * 0.95, lab2, fs * 0.62, '#1d2422', 'normal', 'middle', maxw=w * 0.95)
        else:   # 小件：字写在件的正上方
            cv.text(x + w / 2, y - fs * 1.05, lab1, fs * 0.85, c, 'bold', 'middle')
            cv.text(x + w / 2, y - fs * 0.3, lab2, fs * 0.55, '#1d2422', 'normal', 'middle')
    if dims:
        cv.layer('Dims', '02 尺寸（mm）Dimensions')
        ticks = sorted({round(v, 3) for it in P['items'] for v in (it['u0'], it['u1'])} | {round(v, 3) for d in P['doors'] for v in (d['u0'], d['u1'])} | {U0, U1})
        yd = Y(0) + fs * 2.2
        cv.line([(X(ticks[0]), yd), (X(ticks[-1]), yd)], '#5f6e7a', fs * 0.06)
        for k, u in enumerate(ticks):
            cv.line([(X(u), yd - fs * 0.5), (X(u), yd + fs * 0.5)], '#5f6e7a', fs * 0.08)
            if k:
                L = (u - ticks[k - 1]) * 1000
                if (u - ticks[k - 1]) * sc > tw(f'{L:.0f}', fs * 0.62) + fs * 0.3:
                    cv.text(X((u + ticks[k - 1]) / 2), yd - fs * 0.35, f'{L:.0f}', fs * 0.62, '#3a4046', 'normal', 'middle')
        # 高度：每类件一次（右侧标注）
        hz = sorted({(it['z0'], it['z1'], it['tpl']) for it in P['items']}, key=lambda v: v[0])
        xr = X(U1) + fs * 1.5
        for z0, z1, tp in hz[:6]:
            pass
    return (top * sc) + fs * 4

def plan_view(cv, g, bbox, x0, y0, sc, fs=2.0, label=True):
    """平面局部：房间、门、墙面件（色条）、地面件；北上"""
    bx0, by0, bx1, by1 = bbox
    X = lambda x: x0 + (x - bx0) * sc
    Y = lambda y: y0 + (by1 - y) * sc
    fl = D['floors'][g['fk']]
    COL = dict(core='#d9dcdc', passage='#f3f3f1', corridor='#f3f3f1', walk='#f3f3f1', clean='#d7ecd9', work='#e3f1e3', rest='#eaf2ee', lab='#f6e9b8', store='#efe7d5', hall='#e3f1e3', open='#e9efe6', room='#e3f1e3', wall='#e7e9e8')
    cv.layer('Plan', '10 平面（参考）Plan – reference')
    cv.rect(X(bx0), Y(by1), (bx1 - bx0) * sc, (by1 - by0) * sc, fill='#ffffff' if g['fk'] != '26-1F' else '#f7f3ea', stroke='#9aa3a8', sw=0.2)
    if g['fk'] == '26-1F':
        sx0, sx1 = max(bx0, 0.0), min(bx1, 27.05)
        cv.rect(X(sx0), Y(by1), (sx1 - sx0) * sc, (by1 - by0) * sc, fill='#e3f1e3')
        cv.text(X(bx0) + fs * 0.5, Y(by1) + fs * 1.6, '室外 Outside', fs * 0.8, '#7a6a12', 'bold')
    for r in fl['rooms']:
        for q in r['rects']:
            a0, b0, a1, b1 = max(q[0], bx0), max(q[1], by0), min(q[2], bx1), min(q[3], by1)
            if a1 - a0 < 0.05 or b1 - b0 < 0.05: continue
            cv.rect(X(a0), Y(b1), (a1 - a0) * sc, (b1 - b0) * sc, fill=COL.get(r['kind'], '#eeeeee'), stroke='#8a9198', sw=0.15)
    for r in fl['rooms']:
        q = max(r['rects'], key=lambda q: (q[2] - q[0]) * (q[3] - q[1]))
        a0, b0, a1, b1 = max(q[0], bx0), max(q[1], by0), min(q[2], bx1), min(q[3], by1)
        if (a1 - a0) * sc < 14 or (b1 - b0) * sc < 5: continue
        cv.text(X((a0 + a1) / 2), Y((b0 + b1) / 2) + fs * 0.3, r['name'], fs * 0.8, '#5b6662', 'bold', 'middle', maxw=(a1 - a0) * sc * 0.9)
    if g['fk'] == '26-1F':
        cv.line([(X(0), Y(by0)), (X(0), Y(by1))], '#1f2326', 0.6)
    doors = D['vis'].get(g['fk'], {}).get('doors', [])
    for d in doors:
        s = d['s']
        if not (bx0 <= (s[0] + s[2]) / 2 <= bx1 and by0 <= (s[1] + s[3]) / 2 <= by1): continue
        cv.line([(X(s[0]), Y(s[1])), (X(s[2]), Y(s[3]))], '#ffffff', 0.9); cv.line([(X(s[0]), Y(s[1])), (X(s[2]), Y(s[3]))], '#5f6e7a', 0.2, dash=(0.6, 0.4))
    cv.layer('PlanItems', '11 平面上的展示区 Display areas on plan')
    for P in g['panels']:
        for d in P['doors']:
            s = d['s']
            if not (bx0 <= (s[0] + s[2]) / 2 <= bx1 and by0 <= (s[1] + s[3]) / 2 <= by1): continue
            cv.line([(X(s[0]), Y(s[1])), (X(s[2]), Y(s[3]))], '#1f2326', 0.9)
            mx, my = (s[0] + s[2]) / 2, (s[1] + s[3]) / 2
            nx, ny = world_of(P, (d['u0'] + d['u1']) / 2, 0)[1]
            tx, ty = X(mx - nx * 0.15), Y(my - ny * 0.15)
            cv.rect(tx - fs * 1.1, ty - fs * 0.75, fs * 2.2, fs * 1.5, fill='#1f2326', r=fs * 0.3)
            cv.text(tx, ty + fs * 0.35, d['id'], fs * 0.85, '#ffffff', 'bold', 'middle', maxw=fs * 2.0)
        for it in P['items']:
            (ax, ay), (nx, ny) = world_of(P, it['u0'], 0.0)
            (bx, by), _ = world_of(P, it['u1'], 0.0)
            hdr = it['tpl'][:2] in ('S1', 'S3')          # 门头条屏在门上方：平面上画成虚线、不标字（避免压住门口地面件的字）
            off = 0.30 if hdr else 0.12
            ox, oy = nx * off, ny * off
            pts = [(X(ax + ox), Y(ay + oy)), (X(bx + ox), Y(by + oy))]
            cv.line(pts, kz(it['k']), 0.5 if hdr else 1.0, dash=(1.0, 0.6) if hdr else None)
            if hdr: continue
            mx, my = (ax + bx) / 2 + nx * 0.55, (ay + by) / 2 + ny * 0.55
            cv.text(X(mx), Y(my) + fs * 0.3, it['id'].split('-', 1)[1], fs * 0.7, kz(it['k']), 'bold', 'middle')
        # 视点箭头
        mid = (P['segs'][0]['u0'] + P['segs'][-1]['u1']) / 2
        (vx, vy), (nx, ny) = world_of(P, mid, 0)
        if bx0 < vx < bx1 and by0 < vy < by1 and P['key'] != '26-1F-D2i':
            a, b = (vx + nx * 1.6, vy + ny * 1.6), (vx + nx * 0.7, vy + ny * 0.7)
            cv.line([(X(a[0]), Y(a[1])), (X(b[0]), Y(b[1]))], '#7b5ea7', 0.35)
            hx, hy = -nx, -ny; px, py = -hy, hx
            cv.poly([(X(b[0] + hx * 0.25), Y(b[1] + hy * 0.25)), (X(b[0] + px * 0.18), Y(b[1] + py * 0.18)), (X(b[0] - px * 0.18), Y(b[1] - py * 0.18))], fill='#7b5ea7')
            cv.text(X(a[0]), Y(a[1]) + fs * 1.1, '视点', fs * 0.7, '#7b5ea7', 'bold', 'middle')
    for it in g['floor']:
        r = it['rect']
        a0, b0, a1, b1 = r
        if it['tpl'] == 'F0':
            fw = 0.08
            for q in [[a0, b0, a1, b0 + fw], [a0, b1 - fw, a1, b1], [a0, b0, a0 + fw, b1], [a1 - fw, b0, a1, b1]]:
                cv.rect(X(q[0]), Y(q[3]), (q[2] - q[0]) * sc, (q[3] - q[1]) * sc, fill=RED)
        elif it['tpl'] == 'F2':
            cv.rect(X(a0), Y(b1), (a1 - a0) * sc, (b1 - b0) * sc, fill='#9cc7e6', stroke='#2f6fd0', sw=0.15)
        elif it['tpl'] == 'F5':
            cv.hatch(X(a0), Y(b1), (a1 - a0) * sc, (b1 - b0) * sc, YELLOW, '#1f2326', 0.25 * sc)
        elif it['tpl'] == 'X1':
            for (px, py) in [(r[0], r[1]), (r[2], r[3])]:
                cv.rect(X(px) - 0.6, Y(py) - 0.6, 1.2, 1.2, fill=YELLOW, stroke='#1f2326', sw=0.15)
        elif it['tpl'] == 'X2':
            for py in (r[1], r[3]):
                cv.circle(X((r[0] + r[2]) / 2), Y(py), 0.08 * sc, fill=YELLOW, stroke='#1f2326', sw=0.2)
        if it['tpl'] in ('F0', 'F2'):
            cv.text(X((a0 + a1) / 2), Y((b0 + b1) / 2) + fs * 0.3, it['id'].split('-', 1)[1], fs * 0.7, '#1f2326', 'bold', 'middle')
    # 指北
    cv.text(X(bx1) - fs * 1.2, Y(by1) + fs * 1.6, '北 N ↑', fs * 0.8, '#1f2326', 'bold', 'end')

STD_SC = [20, 25, 30, 40, 50, 75, 100, 150, 200]
def pick_scale(wm, hm, aw, ah):
    for den in STD_SC:
        s = 1000 / den
        if wm * s <= aw and hm * s <= ah: return den
    return STD_SC[-1]

A3 = (420, 297)
def sheet_frame(cv, no, total, zh, en):
    cv.layer('Frame', '图框 Sheet frame')
    cv.rect(0, 0, A3[0], A3[1], fill='#ffffff')
    cv.rect(0, 0, A3[0], 16, fill='#1f2326')
    cv.text(10, 10.6, f'凯颜集团 · 稔田厂区  车间门目视化 · {zh}', 6.2, '#ffffff', 'bold', maxw=290)
    cv.text(410, 7.6, 'Kaiyan Group · Rentian plant — workshop door visual management', 3.0, '#c9d2cf', 'normal', 'end')
    cv.text(410, 12.4, en, 3.0, '#c9d2cf', 'normal', 'end', maxw=115)
    cv.line([(10, 289), (410, 289)], '#9aa3a8', 0.2)
    cv.text(10, 293.5, f'{DATE} · 示意：位置、尺寸以现场和设备选型复核为准 · Indicative; verify on site and against the chosen models', 2.6, '#5b6662')
    cv.text(410, 293.5, f'{no} / {total}', 2.8, '#1d2422', 'bold', 'end')

def items_table(cv, rows, x, y, w, fs=2.25):
    cols = [('编号 ID', 17), ('类别', 11), ('模板 Template', 42), ('外形 mm', 24), ('底–顶 mm', 21), ('内容 Content', w - 115)]
    cv.layer('Table', '20 清单 Schedule')
    rh = fs * 2.2
    cv.rect(x, y, w, rh, fill='#e8eef0')
    cx = x
    for lab, cw in cols: cv.text(cx + 1, y + rh * 0.68, lab, fs * 0.9, '#1d2422', 'bold', maxw=cw - 2); cx += cw
    for i, r in enumerate(rows):
        yy = y + rh * (i + 1)
        if i % 2: cv.rect(x, yy, w, rh, fill='#f6f8f7')
        cx = x
        for j, (lab, cw) in enumerate(cols):
            v = r[j]
            col = KC.get(r[-1], '#1d2422') if j == 1 else '#1d2422'
            cv.text(cx + 1, yy + rh * 0.68, v, fs * 0.82, col, 'bold' if j in (0, 1) else 'normal', maxw=cw - 2); cx += cw
    return rh * (len(rows) + 1)

def rows_for(g):
    out = []
    for P in g['panels']:
        for it in P['items']:
            t = TPL[it['tpl']]
            out.append([it['id'], KZH[it['k']], f"{it['tpl']} {t['zh']}", f"{t['mm'][0]}×{t['mm'][1]}", f"{it['z0'] * 1000:.0f}–{it['z1'] * 1000:.0f}", it['zh'], it['k']])
    for it in g['floor']:
        t = TPL[it['tpl']]; r = it['rect']
        size = '—' if it['tpl'].startswith('X') else f"{(r[2] - r[0]) * 1000:.0f}×{(r[3] - r[1]) * 1000:.0f}"
        out.append([it['id'], KZH[it['k']], f"{it['tpl']} {t['zh']}", size, '地面' if it['k'] == 'F' else '—', t['spec'], it['k']])
    return out

def group_sheet(g, no, total):
    cv = Cv(*A3); sheet_frame(cv, no, total, g['zh'], g['en'])
    panels = g['panels']
    wm = sum(P['segs'][-1]['u1'] - P['segs'][0]['u0'] for P in panels)
    hm = max(P['ceil'] for P in panels)
    gap = 14
    den = pick_scale(wm, hm, 396 - gap * (len(panels) - 1), 104)
    sc = 1000 / den
    x = 12
    for P in panels:
        draw_panel(cv, P, x, 30, sc, fs=2.1)
        x += (P['segs'][-1]['u1'] - P['segs'][0]['u0']) * sc + gap
    cv.layer('Frame', '图框 Sheet frame')
    cv.text(408, 22, f'立面 1:{den}（展开）· Elevation 1:{den}, unfolded · {g["view"]}', 2.6, '#1d2422', 'bold', 'end')
    # 平面
    plans = g.get('plans') or [g['bbox']]
    py0, ph, pw_tot = 160, 120, 190
    each = (pw_tot - 6 * (len(plans) - 1)) / len(plans)
    psc = min(min(each / (b[2] - b[0]), ph / (b[3] - b[1])) for b in plans)
    pden = next((d for d in [50, 75, 100, 150, 200, 250, 300, 400] if 1000 / d <= psc), 500)
    psc = 1000 / pden
    xx = 12
    for b in plans:
        plan_view(cv, g, b, xx, py0, psc, fs=2.2)
        xx += (b[2] - b[0]) * psc + 6
    cv.layer('Frame', '图框 Sheet frame')
    cv.text(12, py0 - 3, f'平面 1:{pden} · Plan — 色条 = 墙上展示区（蓝 屏幕 / 橙 印刷），红框 = 门口禁放，蓝块 = 粘尘垫，黄黑 = 警示带', 2.5, '#1d2422', 'bold')
    items_table(cv, rows_for(g), 210, py0 - 6, 198)
    return cv

def overview(total):
    cv = Cv(*A3); sheet_frame(cv, 1, total, '总图：门位置、四类门放什么', 'Overview: door locations and what each door type gets')
    cv.layer('Std', '标准 Standard')
    x, y = 12, 26
    cv.text(x, y, '四类门 · 每樘门放什么  Door types', 4.2, '#1d2422', 'bold')
    cols = [('类', 8), ('门 Door', 44), ('位置 Where', 50), ('屏幕 Screens', 52), ('印刷 Prints', 60), ('地面 / 配件 Floor · accessories', 58)]
    y += 4; rh = 11
    cv.rect(x, y, 272, 6, fill='#e8eef0'); cx = x
    for lab, w in cols: cv.text(cx + 1, y + 4.2, lab, 2.4, '#1d2422', 'bold'); cx += w
    y += 6
    for i, (k, zh, en, where, sc_, pr, fl) in enumerate(TYPES):
        if i % 2: cv.rect(x, y, 272, rh, fill='#f6f8f7')
        vals = [(k, 5.0, 'bold', '#1d2422'), (zh, 2.6, 'bold', '#1d2422'), (where, 2.2, 'normal', '#1d2422'), (sc_, 2.2, 'normal', KC['S']), (pr, 2.2, 'normal', KC['P']), (fl, 2.2, 'normal', KC['F'])]
        cx = x
        for j, ((v, s, wt, c), (_, w)) in enumerate(zip(vals, cols)):
            if j == 1:
                cv.text(cx + 1, y + 4.6, v, s, c, wt, maxw=w - 2); cv.text(cx + 1, y + 8.4, en, 2.0, '#5b6662', maxw=w - 2)
            else:
                # 最多两行
                parts = v.split('；')
                line1 = '；'.join(parts[:2]) if len(parts) > 2 else parts[0]
                line2 = '；'.join(parts[2:]) if len(parts) > 2 else ('；'.join(parts[1:]) if len(parts) > 1 else '')
                cv.text(cx + 1, y + (7 if not line2 else 4.6), line1, s, c, wt, maxw=w - 2)
                if line2: cv.text(cx + 1, y + 8.6, line2, s, c, wt, maxw=w - 2)
            cx += w
        y += rh
    y += 8
    cv.text(x, y, '做法  Rules', 4.2, '#1d2422', 'bold'); y += 5.5
    notes = [
        ('屏幕放会变的内容：车间名、生产状态（生产中 / 清场中 / 停用 / 异常）、产品批号、温湿度压差、计划达成。', 'Screens: name, status, product / lot, T · RH · ΔP, plan vs actual.'),
        ('印刷放法规要求的固定标志和受控文件（禁止 / 指令标志、更衣流程），停电也要看得到。', 'Prints: statutory signs and controlled documents — must stay visible without power.'),
        ('条屏底边 = 门顶 + 100（楼上门高按 2.1 m 画，装修图核对）；竖屏中心 1450；画框中心 1500。', 'Strip bottom = door head + 100; portrait centre 1450; frames centre 1500.'),
        ('屏幕离门框 ≥ 400，件与件 300，避开门扇和地牛；物料门门框加 1.2 m 黄黑护角。', 'Screens ≥ 400 from the jamb, 300 between items; corner guards on material doors.'),
        ('每块屏背后预留电源 + 网口（条屏另留控制卡位）；数据来源（MES / 环境监测）待 IT、生产部定。', 'Power + data behind each screen; data source (MES / monitoring) TBC by IT & production.'),
        ('LED 按 320×160 模块拼（室内 P2.5 / 户外 P4），LCD 按 43″ 名义尺寸；以选定型号规格书为准。', 'LED in 320×160 modules; LCD at nominal 43″; confirm with chosen models.'),
        ('洁净级别等品质部回复确认单再填；外墙画面不得遮窗，窗位现场核对。', 'Cleanroom class TBC by QA; exterior panels must not cover windows.'),
    ]
    for zh, en in notes:
        cv.text(x, y, '· ' + zh, 2.35, '#1d2422', maxw=272); cv.text(x + 2.5, y + 3.2, en, 2.0, '#5b6662', maxw=270); y += 7.4
    # 图例
    lx, ly = 296, 26
    cv.text(lx, ly, '图例  Legend', 4.2, '#1d2422', 'bold'); ly += 3
    for k in 'SPFX':
        ly += 7
        cv.rect(lx, ly - 4, 8, 5, fill=KC[k], op=0.25); cv.rect(lx, ly - 4, 8, 5, stroke=KC[k], sw=0.3)
        cv.text(lx + 11, ly, f'{k}  {KZH[k]} {KEN[k]}', 2.8, KC[k], 'bold')
    ly += 10
    cv.text(lx, ly, '模板文件  Template files', 3.2, '#1d2422', 'bold'); ly += 5
    for ln in ['01 门立面模板（SVG，1:10，分图层）', '    Elevation templates, SVG 1:10, layered', '02 屏幕画面模板（SVG + PNG，按像素）', '    Screen artboards, SVG + PNG at native px',
               '03 印刷画面模板（SVG + PDF，1:1，含出血）', '    Print artboards, SVG + PDF 1:1 with bleed', '04 展示区清单（xlsx）', '    Display schedule, xlsx',
               '参考图层（文字区、安全区、裁切、拼缝）', '出图前关闭或删除 · hide guide layers on export']:
        cv.text(lx, ly, ln, 2.3, '#1d2422' if not ln.startswith('    ') else '#5b6662'); ly += 4.0
    # 门位置：楼长方向横放（北在右、东在上），一排四层
    cv.layer('Key', '门位置 Key plans（北在右）Key plans – north to the right')
    keys = [('26-1F', '26栋 1F', 'Bldg 26 1F'), ('26-2F', '26栋 2F', 'Bldg 26 2F'), ('26-3F', '26栋 3F', 'Bldg 26 3F'), ('28-2F', '28栋 2F', 'Bldg 28 2F')]
    sc = 1.7
    cv.text(12, 174, '门位置（北在右）  Door locations — north to the right', 4.2, '#1d2422', 'bold')
    cv.line([(330, 173), (330 + 10 * sc, 173)], '#1f2326', 0.6); cv.text(330 + 10 * sc + 2, 174, '10 m', 2.4, '#1f2326')
    for i, (fk, zh, en) in enumerate(keys):
        px, py = 12 + i * 100, 178
        b = D['buildings'][fk[:2]]; ox, oy = b['origin']; W, H = b['size']
        X = lambda y: px + (y - oy) * sc                  # 北在右
        Y = lambda x: py + 11 + (W - (x - ox)) * sc       # 东在上
        cv.text(px, py + 4, zh, 3.2, '#1d2422', 'bold'); cv.text(px + 18, py + 4, en, 2.2, '#5b6662')
        COL = dict(core='#d9dcdc', passage='#f3f3f1', corridor='#f3f3f1', walk='#f3f3f1', clean='#d7ecd9', work='#e3f1e3', rest='#eaf2ee', lab='#f6e9b8', store='#efe7d5', hall='#e3f1e3', open='#e9efe6', room='#e3f1e3', wall='#e7e9e8')
        cv.rect(X(oy), Y(ox + W), H * sc, W * sc, fill='#ffffff', stroke='#1f2326', sw=0.35)
        for r in D['floors'][fk]['rooms']:
            for q in r['rects']:
                a0, b0, a1, b1 = max(q[0], ox), max(q[1], oy), min(q[2], ox + W), min(q[3], oy + H)
                if a1 - a0 < 0.05 or b1 - b0 < 0.05: continue
                cv.rect(X(b0), Y(a1), (b1 - b0) * sc, (a1 - a0) * sc, fill=COL.get(r['kind'], '#eeeeee'), stroke='#9aa3a8', sw=0.1)
        cv.text(X(oy + H) + 1.5, Y(ox + W / 2) + 1, '北 N →', 2.2, '#1f2326', 'bold')
        for g in GROUPS:
            if g['fk'] != fk: continue
            for P in g['panels']:
                for d in P['doors']:
                    if P['key'] == '26-1F-D2i': continue
                    s = d['s']; mx, my = (s[0] + s[2]) / 2, (s[1] + s[3]) / 2
                    cv.line([(X(s[1]), Y(s[0])), (X(s[3]), Y(s[2]))], RED, 1.2)
                    tx, ty = X(my), Y(mx)
                    cv.circle(tx, ty, 3.0, fill=RED); cv.text(tx, ty + 1.0, d['id'], 2.4 if len(d['id']) < 3 else 1.8, '#ffffff', 'bold', 'middle')
    y = 246
    cv.text(12, y, '门号  Door IDs', 3.4, '#1d2422', 'bold')
    for i, (did, (k, fl, zh, en)) in enumerate(DOOR_INFO.items()):
        x, yy = 12 + (i // 5) * 200, y + 7 + (i % 5) * 7
        cv.circle(x + 3, yy - 1.2, 2.6, fill=RED); cv.text(x + 3, yy - 0.3, did, 2.0 if len(did) < 3 else 1.5, '#ffffff', 'bold', 'middle')
        cv.text(x + 8, yy, f'{fl}  {zh}', 2.5, '#1d2422', 'bold', maxw=95); cv.text(x + 105, yy, en, 2.2, '#5b6662', maxw=92)
    return cv

def thumbs_screens(no, total, arts):
    cv = Cv(*A3); sheet_frame(cv, no, total, '屏幕画面模板一览', 'Screen artboards (native pixels)')
    cv.layer('Thumbs', '缩略图 Thumbnails')
    s2 = arts['S2']; sc = 0.062
    cv.embed(s2, 14, 30, sc)
    cv.text(14, 30 + 1920 * sc + 5, 'S2 43″ 竖屏 1080×1920 px', 3.0, '#1d2422', 'bold'); cv.text(14, 30 + 1920 * sc + 9, '可视区约 535×952 mm · portrait LCD', 2.3, '#5b6662')
    y = 30
    for key in ['S1-9', 'S1-6', 'S1-4', 'S3-9']:
        a = arts[key]; t = TPL[key]; sc = min(300 / a.w, 0.25 if key != 'S3-9' else 0.4)
        cv.embed(a, 100, y, sc)
        cv.text(100, y + a.h * sc + 5, f"{key} {t['zh']} {t['px'][0]}×{t['px'][1]} px · {t['mm'][0]}×{t['mm'][1]} mm", 3.0, '#1d2422', 'bold')
        cv.text(100, y + a.h * sc + 9, t['spec'] + ' · ' + t['spec_en'], 2.2, '#5b6662', maxw=300)
        y += a.h * sc + 18
    y += 2
    cv.text(100, y, '文字与状态色  Type & status colours', 3.4, '#1d2422', 'bold'); y += 6
    for zh, en in [('条屏：中文字高 ≥ 48 px（约 120 mm），英文 ≥ 20 px；两行以内。', 'LED strips: CN ≥ 48 px, EN ≥ 20 px; max two lines.'),
                   ('竖屏：正文 ≥ 32 px，标题 ≥ 80 px；四边留 48 px。', 'Portrait: body ≥ 32 px, title ≥ 80 px; 48 px margin.'),
                   ('LED 拼缝层只作参考：细字和细线别压在拼缝上。', 'Module-seam layer is a guide; keep hairlines off seams.'),
                   ('状态色全厂统一（与安灯同色）：', 'Status colours plant-wide (same as andon):')]:
        cv.text(100, y, '· ' + zh, 2.5, '#1d2422', maxw=300); cv.text(102.5, y + 3.3, en, 2.1, '#5b6662', maxw=300); y += 7.6
    x = 102
    for zh, en, c in STATES:
        w = tw(zh + ' ' + en, 2.4) + 6
        cv.rect(x, y - 3.5, w, 5.5, fill=c, r=1); cv.text(x + 3, y + 0.4, f'{zh} {en}', 2.4, '#ffffff' if c != YELLOW else '#1f2326', 'bold'); x += w + 4
    return cv

def thumbs_prints(no, total, arts):
    cv = Cv(*A3); sheet_frame(cv, no, total, '印刷画面模板一览', 'Print artboards (1:1 mm, with bleed)')
    cv.layer('Thumbs', '缩略图 Thumbnails')
    sc = 1 / 7
    rows = [[('P4', 14), ('P1', 112), ('P7', 186), ('P5', 286), ('P3', 330)], [('P8', 14), ('P6', 200), ('F1', 274)]]
    ys = [30, 178]
    for row, y in zip(rows, ys):
        for key, x in row:
            a = arts[key]; t = TPL[key]
            cv.embed(a, x, y, sc)
            cv.text(x, y + a.h * sc + 4.5, f"{key} {t['zh']}", 2.8, '#1d2422', 'bold', maxw=max(a.w * sc, 40))
            cv.text(x, y + a.h * sc + 8, f"{t['trim'][0]}×{t['trim'][1]} mm · 出血 {t['bleed']}", 2.2, '#5b6662', maxw=max(a.w * sc, 40))
    y = 258
    cv.text(14, y, '图层：00 底色 → 01 文字区（参考）→ 02 示意内容（替换）→ 90–93 裁切 / 画框压边 / 安全区 / 出血（参考，出图前关闭）', 2.5, '#1d2422', 'bold'); y += 4.5
    cv.text(14, y, 'Layers: background → text zones (guide) → sample content (replace) → trim / frame lip / safe / bleed (guides, hide on export)', 2.2, '#5b6662'); y += 6
    cv.text(14, y, '禁止 / 指令标志的图形按 GB 2894 标准图形放，示意里的「图标」圆圈只占位；受控画面（进入须知、更衣流程）底部留文件编号、版本、生效日期。', 2.5, '#1d2422', maxw=392); y += 4.5
    cv.text(14, y, 'Use the standard GB 2894 safety-sign artwork in the icon slots; controlled prints keep doc no., revision and effective date at the bottom.', 2.2, '#5b6662', maxw=392)
    return cv

# ============================================================== 1:10 立面模板 SVG（给设计用）
def elevation_svg(g):
    panels = g['panels']
    sc = 100.0      # 1:10 → 每米 100 mm
    gap = 400
    wm = sum(P['segs'][-1]['u1'] - P['segs'][0]['u0'] for P in panels)
    hm = max(P['ceil'] for P in panels)
    W = wm * sc + gap * (len(panels) - 1) + 120; H = hm * sc + 160
    last = panels[-1]; x_last = 60 + (wm - (last['segs'][-1]['u1'] - last['segs'][0]['u0'])) * sc + gap * (len(panels) - 1)
    W = max(W, x_last + tw(f"{last['title']}  {last['title_en']}", 14 * 1.15) + 60, 60 + tw(g['zh'] + '  ·  1:10（图上 1 mm = 实际 10 mm）', 18) + 60)   # 标题别出画板
    cv = Cv(W, H, 'mm')
    cv.layer('Title', '99 说明 Notes')
    cv.text(60, 34, f"{g['zh']}  ·  1:10（图上 1 mm = 实际 10 mm）", 18, '#1d2422', 'bold')
    cv.text(60, 56, f"{g['en']} · scale 1:10 (1 mm = 10 mm real) · {g['view']}", 11, '#5b6662')
    x = 60
    for P in panels:
        draw_panel(cv, P, x, 110, sc, fs=14)
        x += (P['segs'][-1]['u1'] - P['segs'][0]['u0']) * sc + gap
    return cv

# ============================================================== 清单 xlsx
def write_xlsx(path):
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
    from openpyxl.utils import get_column_letter
    wb = Workbook(); ws = wb.active; ws.title = '展示区清单 Schedule'
    hdr = ['编号 ID', '门 Door', '门类 Type', '楼栋楼层 Floor', '门名称', 'Door name', '类别 Kind', '模板 Template', '模板文件 File', '外形 / 范围 mm (W×H)',
           '分辨率 px', '底边 mm', '顶边 mm', '内容（中）', 'Content (EN)', '规格 Spec', 'Spec (EN)', '电源 / 网络 Power · data', '数量 Qty']
    ws.append(hdr)
    th = Font(bold=True, color='FFFFFF'); fill = PatternFill('solid', fgColor='1F2326')
    for c in ws[1]: c.font = th; c.fill = fill; c.alignment = Alignment(vertical='center', wrap_text=True)
    kf = {'S': 'DCE7F7', 'P': 'FBE6D2', 'F': 'F8DADA', 'X': 'F1ECCF'}
    for it in ALL_ITEMS:
        t = TPL[it['tpl']]; di = DOOR_INFO[it['door']]
        if 'rect' in it:
            r = it['rect']
            size = '—' if it['k'] == 'X' else f"{(r[2] - r[0]) * 1000:.0f}×{(r[3] - r[1]) * 1000:.0f}（地面）"
            z0 = z1 = ''
            zh, en = t['zh'], t['en']
        else:
            size = f"{t['mm'][0]}×{t['mm'][1]}"; z0, z1 = round(it['z0'] * 1000), round(it['z1'] * 1000); zh, en = it['zh'], it['en']
        px = f"{t['px'][0]}×{t['px'][1]}" if 'px' in t else ''
        fileref = (file_of(it['tpl'], 'svg') if ('px' in t or 'trim' in t) else '—')
        pw = '电源 + 网口（屏后 86 盒）' if it['k'] == 'S' else ''
        if it['tpl'].startswith('S1') or it['tpl'].startswith('S3'): pw = '电源 + 网口 + 控制卡位（条屏背后 / 吊顶内）'
        qty = 2 if it['tpl'] in ('X1', 'X2') else 1
        ws.append([it['id'], it['door'], di[0], di[1], di[2], di[3], f"{KZH[it['k']]} {KEN[it['k']]}", f"{it['tpl']} {t['zh']}", fileref, size, px, z0, z1, zh, en, t['spec'], t['spec_en'], pw, qty])
        for c in ws[ws.max_row]: c.fill = PatternFill('solid', fgColor=kf[it['k']]) if c.column == 7 else PatternFill(); c.alignment = Alignment(vertical='top', wrap_text=True)
    widths = [10, 6, 6, 9, 22, 26, 11, 18, 34, 16, 11, 8, 8, 30, 32, 36, 36, 26, 6]
    for i, w in enumerate(widths, 1): ws.column_dimensions[get_column_letter(i)].width = w
    ws.freeze_panes = 'B2'; ws.auto_filter.ref = ws.dimensions
    # 汇总
    s2 = wb.create_sheet('汇总 Summary')
    s2.append(['模板 Template', '名称', 'Name', '类别 Kind', '外形 mm', '分辨率 px', '数量 Qty', '用在 Used at'])
    for c in s2[1]: c.font = th; c.fill = fill
    for key, t in TPL.items():
        its = [it for it in ALL_ITEMS if it['tpl'] == key]
        if not its: continue
        q = sum(2 if key in ('X1', 'X2') else 1 for _ in its)
        s2.append([key, t['zh'], t['en'], f"{KZH[t['k']]} {KEN[t['k']]}", f"{t['mm'][0]}×{t['mm'][1]}" if 'mm' in t else '按门', f"{t['px'][0]}×{t['px'][1]}" if 'px' in t else '', q,
                   '、'.join(sorted({it['door'] for it in its}))])
    for i, w in enumerate([10, 18, 30, 14, 14, 12, 8, 30], 1): s2.column_dimensions[get_column_letter(i)].width = w
    nS = sum(1 for it in ALL_ITEMS if it['k'] == 'S'); nP = sum(1 for it in ALL_ITEMS if it['k'] == 'P')
    s2.append([]); s2.append(['合计', f'屏幕 {nS} 块，印刷画面 {nP} 张（地面、配件另计）', f'{nS} screens, {nP} prints (floor & accessories extra)'])
    # 说明
    s3 = wb.create_sheet('说明 Notes')
    lines = [
        ('车间门目视化 · 展示区清单', 'Workshop door visual management — display schedule'),
        (f'日期 {DATE}；数据来源：厂区布局（装修图门洞、26栋1F 外墙门）', f'Date {DATE}; source: plant layout (contractor door openings, Bldg 26 1F facade doors)'),
        ('编号：门号-件号。S 屏幕、P 印刷、F 地面、X 配件。', 'ID = door-item. S screen, P print, F floor, X accessory.'),
        ('高度从完成地面算；楼上门高按 2.1 m 画（装修图核对），风淋室高按 2.15 m。', 'Heights from finished floor; upper-floor doors drawn 2.1 m high (check), air shower 2.15 m.'),
        ('屏幕尺寸按 LED 320×160 模块、43″ LCD 名义尺寸，以选定型号规格书为准。', 'Screen sizes from 320×160 LED modules and nominal 43″ LCD; confirm with chosen models.'),
        ('本表不含价格。', 'No prices in this schedule.'),
        ('洁净级别待品质部回复《无尘车间洁净等级确认单》后填写。', 'Cleanroom class to be filled after QA replies.'),
    ]
    for zh, en in lines: s3.append([zh]); s3.append([en]); s3.append([])
    s3.column_dimensions['A'].width = 110
    s3['A1'].font = Font(bold=True, size=14)
    path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(path)

# ============================================================== 三维页数据
def write_web_json():
    out = []
    for it in ALL_ITEMS:
        t = TPL[it['tpl']]; di = DOOR_INFO[it['door']]
        ws_key = next(g['ws'][it['door']] for g in GROUPS if g['key'] == it['group'])
        name = WS[ws_key]
        e = dict(id=it['id'], fk=it['fk'], k=it['k'], tpl=it['tpl'], door=it['door'], type=di[0], zh=name[0], en=name[1])
        if 'rect' in it:
            e.update(rect=it['rect'], n=it['n'])
        else:
            P = next(P for g in GROUPS for P in g['panels'] if P['key'] == it['panel'])
            um = (it['u0'] + it['u1']) / 2
            (x, y), n = world_of(P, um, 0.0)
            e.update(c=[round(x, 3), round(y, 3)], n=list(n), w=round(it['u1'] - it['u0'], 3), z0=it['z0'], z1=it['z1'],
                     booth=bool(next((g for g in P['segs'] if g['u0'] <= um <= g['u1']), {}).get('booth')))
            if it['tpl'] in ('S1-6', 'S1-4', 'S1-9', 'S3-9'):
                e['sub'] = {'A': ['洁净区人员入口', 'CLEANROOM STAFF ENTRY'], 'B': ['物料入口', 'MATERIAL ENTRY'], 'C': ['', ''], 'D': ['卷帘门', 'ROLLER DOOR']}[di[0]]
        out.append(e)
    txt = json.dumps(dict(date=DATE, items=out), ensure_ascii=False, indent=1)
    WEBJSON.write_text(txt, 'utf-8')
    return len(out)

# ============================================================== 主程序
def main():
    OUT.mkdir(parents=True, exist_ok=True)
    arts = {k: scr_header(k) for k in ['S1-6', 'S1-4', 'S1-9', 'S3-9']}
    arts['S2'] = scr_portrait()
    for k, fn in [('P1', p1), ('P3', p3), ('P4', p4), ('P5', p5), ('P6', p6), ('P7', p7), ('P8', p8), ('F1', f1)]: arts[k] = fn()
    d_scr, d_pr, d_el = OUT / '02_屏幕画面模板_Screen artboards', OUT / '03_印刷画面模板_Print artboards', OUT / '01_门立面模板_Elevation templates'
    for k, a in arts.items():
        if TPL[k]['k'] == 'S':
            to_svg(a, d_scr / file_of(k, 'svg'), f'{k} {TPL[k]["en"]} · {TPL[k]["px"][0]}x{TPL[k]["px"][1]} px')
            to_png(a, d_scr / file_of(k, 'png'))
        else:
            to_svg(a, d_pr / file_of(k, 'svg'), f'{k} {TPL[k]["en"]} · trim {TPL[k]["trim"][0]}x{TPL[k]["trim"][1]} mm + bleed {TPL[k]["bleed"]} mm')
            to_pdf(a, d_pr / file_of(k, 'pdf'))
    for i, g in enumerate(GROUPS, 1):
        to_svg(elevation_svg(g), d_el / f'门立面_{i}_{g["key"]}_1比10.svg', g['en'])
    total = len(GROUPS) + 3
    pages = [overview(total)] + [group_sheet(g, i + 2, total) for i, g in enumerate(GROUPS)] + [thumbs_screens(total - 1, total, arts), thumbs_prints(total, total, arts)]
    pdfp = OUT / '00_车间门目视化总图_Door VM overview.pdf'
    with PdfPages(pdfp) as pdf:
        for cv in pages:
            fig = to_fig(cv, 25.4); pdf.savefig(fig); plt.close(fig)
    chk = Path(os.environ.get('RT_DOORVM_CHECK', OUT.parent / 'door_vm_check'))
    for i, cv in enumerate(pages, 1): to_png(cv, chk / f'page{i:02d}.png', upi=25.4, dpi=110)
    write_xlsx(OUT / '04_展示区清单_Display schedule.xlsx')
    n = write_web_json()
    nS = sum(1 for it in ALL_ITEMS if it['k'] == 'S'); nP = sum(1 for it in ALL_ITEMS if it['k'] == 'P')
    print(f'groups {len(GROUPS)}, items {len(ALL_ITEMS)} (screens {nS}, prints {nP}), web json {n}, pages {len(pages)} → {OUT}')

if __name__ == '__main__':
    main()
