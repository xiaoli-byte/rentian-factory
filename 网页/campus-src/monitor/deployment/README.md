# 稔田厂区三维监控发布包

目标站点为 https://rentian-factory.kaiyanmedical.com.cn/ 。首页保留三维漫游、渲染图和设备图鉴，右上角可进入实时监控。直接访问 `/#live` 查看全部通道，`/#review` 仅显示待核对的点位，`/#D10` 打开指定通道。其他网站按语言跳转时，英文链到 `/en/`，中文链到 `/zh/`。

## 静态更新（变更 05 会审版 + 中英双语）

拉取 `main` 后，在仓库根目录执行 `python3 deploy/unpack.py` 即可还原并校验[仓库内的静态部署包](../../../../deploy/README.md)。已有站点保留原监控服务、点位、证书和访问策略。保留当前静态版本用于回滚，只将 `www/` 的内容切换到当前三维站的静态目录。若与其他站点内容共用根目录，先更新三维所用的资源文件，再切换首页。压缩包和校验文件留在站点目录外。刷新首页缓存，确认页面中存在 `20261221-05-review`，再检查“建筑细节”中的“车缝借光”和“注塑原顶”。

需要从源码重建时，须有项目三维素材包、对应的楼层元数据和通过回读的六层 GLB。这些资源及会审图单独保管。按[模型生成说明](../../../../模型/fitout/README.md)准备好 `.local/fitout` 后，在项目根目录运行以下命令。输出路径须是新目录和新文件。

```sh
node 网页/campus-src/buildTourV5.mts --site-monitor --revision-05 --fitout .local/fitout --split .local/www05
python3 网页/campus-src/monitor/deployment/package_site.py --static-only .local/www05 .local/website05.zip
```

`--revision-05` 校验会审版标记及窗号。楼层请求按实际 GLB 内容附带版本参数。`--static-only` 只封装静态资源和校验清单，核对六层资源版本、三樘固定窗以及注塑区无吊顶的模型，不读录像机配置或点位库。两种封装都会写入 `www/en/index.html` 和 `www/zh/index.html` 两个语言入口页，它们转到首页并带上 `#en` / `#zh`。完整服务包仍然使用原来的三个位置参数。

## 访问范围

按本次发布要求，访客无需登录即可观看，能访问域名的人均可查看实时画面和点位。公网接口只提供在线状态、点位快照和实时视频，不接受点位写入、设备控制或任意视频地址。本机调整位置后需重新导出点位快照并更新服务。

只让 Nginx 对外提供 `www/` 目录。程序、配置、日志、部署压缩包和数据库都放在网站根目录之外。服务由 Nginx 同源转发到回环地址，浏览器不直接访问录像机。相同通道、相同清晰度共享一路取流，不保存录像。域名若接了 CDN，需关闭 `/campus-live/` 的缓存与响应缓冲。

## 部署准备

1. 将压缩包解压到新的版本目录，例如 `/opt/rentian-live/releases/20261218`。在目录内运行 `sha256sum -c SHA256SUMS`。检查本机版本与服务器系统。随包配置适合 Nginx、systemd 和 Python 3.11 的 Linux 主机。
2. 记录原站点根目录、Nginx 配置、TLS 证书引用及原服务状态。先将站点配置和现有静态目录备份到站点外。保留其他站点及现有证书、重定向、访问策略。
3. 为服务创建无登录权限的低权限系统用户和组 `rentian-live`。将 `/opt/rentian-live/current` 指到新版本，确保服务可以读取 `service/`。创建独立环境 `python3.11 -m venv /opt/rentian-live/venv`，用其中的 Python 执行 `-m pip install -r requirements.txt`。
4. 从服务器验证它能访问指定录像机的状态和 RTSP 接口。通过已认证的私有管理通道单独配置 `/etc/rentian-live/nvr.json`，字段为 `host`、`httpPort`、`rtspPort`、`username` 和 `passwordFile`。最后一项是同一目录内的口令文件名。使用具有预览和读取状态权限的账号。这些配置不随发布包提供。配置目录建议 `root:rentian-live 0750`，文件 `root:rentian-live 0640`。
5. 检查端口 18797 是否可用。如需修改，同时调整服务单元和 Nginx 片段中的端口。将 `rentian-live.service` 安装到 `/etc/systemd/system/`，执行 `systemctl daemon-reload`，启动 `rentian-live.service`，在服务器本机检查 `http://127.0.0.1:18797/campus-live/status` 和 `/campus-live/points`。
6. 将 `rentian-live.nginx.conf` 放在 Nginx 配置目录的专用子目录内，只在目标域名的 HTTPS server 块里 include 一次。仅替换三维页的首页及模型资源路径，保留既有其他路径。若该域名专用于三维页，可直接将站点根目录指向新版本的 `www/`。先 `nginx -t`，成功后平滑重载。
7. 验收后启用监控服务随服务器启动。发布包的 `verify.py` 使用 Python 标准库，不写入站点，也不保存视频。

## 验收和回退

```sh
python3 verify.py https://rentian-factory.kaiyanmedical.com.cn/ --all
```

验证页面使用同源接口，D01 至 D40 均能连续取得多帧，另测 D01 高清。浏览器检查首页进入、楼层联动、俯视、切换通道和返回漫游。断流时应提示正在重连。若录像机状态未知，优先检查服务器到录像机的连接。

若验收失败，恢复原站点配置和根目录或原版本链接，运行 `nginx -t`，成功后重载 Nginx。恢复先前的监控服务版本及启动状态。如果本次首次安装监控服务，切回旧站点后再停止新服务。保留原站点备份和本次部署日志。
