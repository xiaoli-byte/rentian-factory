# -*- coding: utf-8 -*-
"""1F 平面图（26栋、28栋）的标签有没有互相压住：按 make_layout_plans.main() 同样的算法算出每个标签的框，列出相交的。
只读，不出图。在 factory_layout_v2（写 布局参数v2.json）之后、make_plans_pdf 之前跑一遍；PDF 用的是并列版（bi）。
运行：python -X utf8 模型/check_plan_labels.py
（2026-11-10：重排后「工作站 ×3」标签盖住了「成品托盘货架 … 托位」，「退货区」盖住了「出货通道 · 宽 3.2 m」，看缩略图发现不了。）
"""
import os
import sys

from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_layout_plans_v2 as V  # noqa: E402

M = V.M
PAD = 2                                                  # 相交不到 2 px 的不算


def boxes(key, lang):
    """一张图上每个标签的框 [(中文, x0, y0, x1, y1)]，像素坐标；算法和 make_layout_plans.main() 画标签那段一致，改那边要同步改这里。"""
    meta = M.LAY["plans"][key]
    W, H = Image.open(os.path.join(M.DIR, "平面_%s_raw.png" % key)).size
    ppm = max(W, H) / meta["scale"]
    k = W / 2000.0
    X = lambda x: W / 2 + (x - meta["cx"]) * ppm
    Y = lambda y: H / 2 - (y - meta["cy"]) * ppm
    d = ImageDraw.Draw(Image.new("RGBA", (8, 8)))
    res = []
    for l in [l for l in M.LAY["labels"] if l["plan"] == key]:
        zh, en = l["text"], M.EN["label"](l["text"])
        f = M.F(int((34 if l["size"] == 2 else 27 if l["size"] == 1 else 22) * k), l["size"] >= 1)
        maxw = W * 0.42

        def zh_lines(t):
            if d.textlength(t, font=f) <= maxw:
                return [t]
            if "：" in t:
                i = t.index("：") + 1
                return [t[:i], t[i:]]
            return [t[:len(t) // 2], t[len(t) // 2:]]

        if lang == "bi":
            fe = M.F(int(f.size * 0.82), False)
            lines = [(s, f) for s in zh_lines(zh)] + [(s, fe) for s in M.wrap_words(d, en, fe, maxw)]
        elif lang == "en":
            lines = [(s, f) for s in M.wrap_words(d, en, f, maxw)]
        else:
            lines = [(s, f) for s in zh_lines(zh)]
        bw = max(d.textlength(s, font=ft) for s, ft in lines) + 18 * k
        bh = sum(ft.size * 1.3 for _, ft in lines) + 8 * k
        cx, cy = X(l["x"]), Y(l["y"])
        cx = min(max(cx, bw / 2 + 6), W - bw / 2 - 6)
        res.append((zh, cx - bw / 2, cy - bh / 2, cx + bw / 2, cy + bh / 2))
    return res


def main():
    for key in ("26栋", "28栋"):                          # 总图（site）只画楼栋、大门、连廊几个标签，不查
        for lang in ("zh", "en", "bi"):
            bs = boxes(key, lang)
            hits = []
            for i in range(len(bs)):
                for j in range(i + 1, len(bs)):
                    a, b = bs[i], bs[j]
                    ox, oy = min(a[3], b[3]) - max(a[1], b[1]), min(a[4], b[4]) - max(a[2], b[2])
                    if ox > PAD and oy > PAD:
                        hits.append("    「%s」×「%s」重叠 %d × %d px" % (a[0], b[0], ox, oy))
            print("%s %s：%d 个标签，%d 处相压" % (key, {"zh": "中文版", "en": "英文版", "bi": "并列版"}[lang], len(bs), len(hits)))
            if hits:
                print("\n".join(hits))
    print("框的四周各有约 9 px 留白：重叠 10 px 以内只是框边挨着，字没被盖住。")


if __name__ == "__main__":
    main()
