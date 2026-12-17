/** 构建单文件离线预览。使用 web 的 esbuild、three，支持 Node 24。 */
import { readFileSync, writeFileSync, mkdirSync } from 'node:fs';
import { resolve, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';
import { patchWarehouse } from './src/twin/warehousePatch.mts';
const web=dirname(fileURLToPath(import.meta.url));
const output=resolve(web,'../纪录片版');
export const template=String.raw`<!doctype html>
<html lang="zh-CN">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>稔田厂区 · 无人仓储演示</title>
<style>
*{box-sizing:border-box}
:root{color-scheme:dark;--amber:#ffbb5d;--ink:#12212b;--sep:1px solid #ffffff36}
body{margin:0;background:var(--ink);color:white;font:14px/1.4 "Microsoft YaHei",system-ui,sans-serif;overflow:hidden}
#stage,#stage canvas{width:100%;height:100%;position:fixed;inset:0;display:block;touch-action:none}
button{border:0;border-radius:4px;padding:9px 14px;color:#fff;font:inherit;cursor:pointer;white-space:nowrap;background:transparent}
button:hover,button:focus-visible{background:#ffffff2b}
button:focus-visible{outline:2px solid var(--amber)}
button[aria-pressed=true]{color:#15252a;background:var(--amber);font-weight:650}
#loading{position:fixed;top:46%;width:100%;text-align:center;text-shadow:0 1px 5px #111;pointer-events:none}
#hud{position:fixed;inset:0;display:flex;flex-direction:column;justify-content:space-between;pointer-events:none;background:linear-gradient(#09161fd1,transparent 18%,transparent 70%,#0b171fe3)}
header,footer{padding:clamp(16px,2.4vw,44px);display:flex;gap:16px;align-items:center}
header{justify-content:space-between;align-items:flex-start}
#logo{border-left:4px solid var(--amber);padding-left:14px;letter-spacing:.11em;font-size:19px;font-weight:650}
small{display:block;letter-spacing:.2em;font-weight:400;font-size:10px;color:#e5edf3;margin-top:4px}
.stats{display:flex;gap:24px;text-align:right}
.stats span{font-size:11px;letter-spacing:.06em;color:#f1f3f3}
.stats b{display:block;color:white;letter-spacing:.02em;font:500 19px/1.5 Consolas,monospace}
footer{flex-direction:column;align-items:stretch;gap:16px}
.strap{display:flex;align-items:center;gap:12px;font-size:clamp(18px,2.1vw,30px);font-weight:550;text-shadow:0 1px 10px #0007}
#num{color:var(--amber);font:600 1em/1.1 Consolas,monospace;border-right:var(--sep);padding-right:13px}
.controls{display:flex;gap:10px;align-items:center;justify-content:space-between}
nav,.actions,#resume{display:flex;gap:3px;background:#0b1822e3;border:var(--sep);border-radius:7px;padding:5px;pointer-events:auto}
nav{overflow-x:auto;scrollbar-width:thin}
#speed{min-width:48px;font:600 15px Consolas,monospace;color:var(--amber)}
.hint{opacity:.81;align-self:flex-end;margin-left:auto;font-size:12px;font-weight:400}
#resume{display:none;position:fixed;bottom:18px;right:18px;padding:9px 14px;opacity:.08}
.clean #hud{display:none}
.clean #resume{display:block}
.clean #resume:hover,.clean #resume:focus-visible{opacity:1}
@media(max-width:1030px){
 .hint{display:none}
 .controls{flex-wrap:wrap;gap:8px}
 .actions{margin-left:auto}
 nav{width:100%}
 nav button{flex:1}
}
@media(max-width:760px){
 .stats{gap:14px}
 .stats b{font-size:16px}
 .stats span:nth-child(n+3){display:none}
 #logo{font-size:15px;padding-left:9px;letter-spacing:0}
 small{letter-spacing:.04em;font-size:10px}
 header,footer{padding:16px 12px}
 #hud{background:linear-gradient(#09161fd1,transparent 21%,transparent 56%,#0b171fde)}
 button{padding:7px 11px;font-size:13px}
 nav button{padding:8px 4px;font-size:12px}
 .strap{font-size:17px}
 footer{gap:9px}
}
</style>
<div id="stage"></div>
<p id="loading">正在加载仓储模型…</p>
<div id="hud">
<header>
  <div id="logo">稔田厂区 · 无人仓储<small>26 &amp; 28 栋　/　模拟运行</small></div>
  <div class="stats">
    <span>模拟时间<b id="clock">—</b></span>
    <span>在库箱数 / 有效箱位<b id="inv">—</b></span>
    <span>已入库<b id="in">—</b></span>
    <span>已出库<b id="out">—</b></span>
  </div>
</header>
<footer>
  <div class="strap"><span id="num"></span><span id="desc"></span><span class="hint">拖动旋转　滚轮缩放　← → 切换机位　H 隐藏界面</span></div>
  <div class="controls">
    <nav id="nav" aria-label="机位"></nav>
    <div class="actions">
      <button id="play">暂停</button>
      <button id="speed" title="模拟倍速">1×</button>
      <button id="reset">重置视角</button>
      <button id="clean">纯画面</button>
    </div>
  </div>
</footer>
</div>
<button id="resume" title="按 H 或 Esc 返回">显示界面</button>
<script>window.addEventListener('error',function(){var el=document.getElementById('loading');el.hidden=false;el.textContent='模型加载失败，请使用支持 WebGL 2 的浏览器并开启硬件加速。'})</script>
<script>/*BUNDLE*/</script>
</html>`;
if(process.argv[1] && resolve(process.argv[1])===fileURLToPath(import.meta.url)){
  const { build }=await import('esbuild');
  const result=await build({
    entryPoints:[resolve(web,'warehouseShow.tsx')],bundle:true,format:'iife',target:'es2020',charset:'utf8',
    minify:true,legalComments:'none',write:false,tsconfigRaw:'{}',nodePaths:[resolve(web,'node_modules')],
    plugins:[{name:'warehouse-show',setup(b){
      b.onResolve({filter:/^@nestjs\/common$/},()=>({path:'demo-logger',namespace:'offline'}));
      b.onLoad({filter:/.*/,namespace:'offline'},()=>({contents:'export class Logger { log(){} warn(){} error(){} }'}));
      b.onLoad({filter:/[/\\](scene|live)\.ts$/},({path})=>({contents:patchWarehouse(readFileSync(path,'utf8'),path),loader:'ts'}));
    }}],
  });
  const lic=readFileSync(resolve(web,'node_modules/three/LICENSE'),'utf8');
  const content=template.replace('/*BUNDLE*/',()=>('/*! three.js\n'+lic+'*/\n'+result.outputFiles[0].text).replace(/<\/script/gi,'<\\/script'));
  mkdirSync(output,{recursive:true});
  writeFileSync(resolve(output,'无人仓储演示.html'),content);
}
