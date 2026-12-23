# 三维网站静态部署包

2026-12-23 版：在变更 05 会审版 `20261221-05-review` 的基础上，补齐首页、实时监控和设备图鉴的中英双语，首次访问按所在地区显示中文或英文，并修复设备图鉴翻照片时的崩溃。六层模型与 12-21 的包相同，只有首页 `index.html` 有变化；线上如果还是 12-18 或更早的版本，`data/` 也要一起更新，不能只换首页。仓库已包含完整 ZIP 的 16 个连续分卷，合计 63,312,594 字节。普通 Git 拉取即可，无需 Git LFS、Blender、Node.js 或单独的素材包。

## 在部署机还原

在已检出的 `main` 分支、仓库根目录运行以下命令。

```sh
git pull --ff-only origin main
python3 deploy/unpack.py
```

Windows 可将第二条命令替换为 `py -3 deploy/unpack.py`。脚本仅使用 Python 3 标准库。默认输出到 `.local/rentian-site-20261223-2/`。已有同名目录时会停止，可在命令末尾指定新的输出目录。

脚本按序合并分卷，对照 [release.json](release.json) 核对 ZIP 的 SHA-256，再校验 76 个站点文件和首页版本。成功后目录中有完整的 `rentian-site-20261223-2.zip`、`SHA256SUMS` 和 `www/`。也可在 Linux 或 macOS 用下面的命令单独还原 ZIP，再核对 [release.json](release.json) 中的摘要。

```sh
cat deploy/rentian-site-20261223-2.zip.??? > rentian-site-20261223-2.zip
```

## 上线与回退

1. 保留旧版静态文件。只将 `.local/rentian-site-20261223-2/www/` 内的内容发布到三维网站，或将静态根目录切到新版本的 `www/`。共用站点目录时先更新 `data/`、`img/` 和 `layout2/`，最后切换 `index.html`。不要删掉其他站点路径。
2. 保留现有 `/campus-live/` 服务、点位、证书和代理配置。这个包只更新网页，不含监控后台、点位库或录像机凭据。ZIP、分卷和校验清单留在网站目录外。
3. 刷新首页缓存，保留静态资源的查询参数。检查首页源文件中同时有 `20261221-05-review` 和 `rt-lang-pick`（后者是双语版才有的）。首页右上角应有 EN / 中文 按钮，打开 `/#en` 应显示英文、`/#zh` 应显示中文，两种语言都进一次实时监控。打开 `/?shot=sewingLight#nodemo` 核对 26 栋二层三樘观察窗，打开 `/?shot=soffit#nodemo` 核对注塑一层原顶明梁。确认原监控入口可用。若有问题，切回旧静态版本。
