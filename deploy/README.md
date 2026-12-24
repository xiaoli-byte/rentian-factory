# 三维网站静态部署包

2026-12-24 版：新增 `/en/`、`/zh/` 两个语言入口，供其他网站按语言跳转。英文站链到 `/en/`，中文站链到 `/zh/`，打开后转到首页并显示对应语言。首页、模型和图片与线上现行版本逐字节相同（12-23 晚发布：变更 05 会审版 `20261221-05-review`，中英双语，实时监控先连视频、后下模型），这一版只多了 `en/index.html` 和 `zh/index.html` 两个文件；线上已是该版本的，只把 `www/en/` 和 `www/zh/` 两个目录放上去即可。线上如果还是 12-18 或更早的版本，`data/` 也要一起更新，不能只换首页。仓库已包含完整 ZIP 的 16 个连续分卷，合计 63,313,788 字节。普通 Git 拉取即可，无需 Git LFS、Blender、Node.js 或单独的素材包。

## 在部署机还原

在已检出的 `main` 分支、仓库根目录运行以下命令。

```sh
git pull --ff-only origin main
python3 deploy/unpack.py
```

Windows 可将第二条命令替换为 `py -3 deploy/unpack.py`。脚本仅使用 Python 3 标准库。默认输出到 `.local/rentian-site-20261224-1/`。已有同名目录时会停止，可在命令末尾指定新的输出目录。

脚本按序合并分卷，对照 [release.json](release.json) 核对 ZIP 的 SHA-256，再校验 78 个站点文件和首页版本。成功后目录中有完整的 `rentian-site-20261224-1.zip`、`SHA256SUMS` 和 `www/`。也可在 Linux 或 macOS 用下面的命令单独还原 ZIP，再核对 [release.json](release.json) 中的摘要。

```sh
cat deploy/rentian-site-20261224-1.zip.??? > rentian-site-20261224-1.zip
```

## 上线与回退

1. 保留旧版静态文件。只将 `.local/rentian-site-20261224-1/www/` 内的内容发布到三维网站，或将静态根目录切到新版本的 `www/`。共用站点目录时先更新 `data/`、`img/` 和 `layout2/`，再切换 `index.html`，最后放 `en/` 和 `zh/`（这两个入口要靠首页认 `#en` / `#zh`）。不要删掉其他站点路径。
2. 保留现有 `/campus-live/` 服务、点位、证书和代理配置。这个包只更新网页，不含监控后台、点位库或录像机凭据。ZIP、分卷和校验清单留在网站目录外。
3. 刷新首页缓存，保留静态资源的查询参数。检查首页源文件中同时有 `20261221-05-review` 和 `rt-lang-pick`（后者是双语版才有的）。首页右上角应有 EN / 中文 按钮，打开 `/#en` 应显示英文、`/#zh` 应显示中文，两种语言都进一次实时监控。打开 `/en/` 应转到英文首页（地址变成 `/#en`），`/zh/` 应转到中文首页；不带末尾斜杠的 `/en`、`/zh` 由 Nginx 补上斜杠，也应能打开。打开 `/?shot=sewingLight#nodemo` 核对 26 栋二层三樘观察窗，打开 `/?shot=soffit#nodemo` 核对注塑一层原顶明梁。确认原监控入口可用。若有问题，切回旧静态版本。
