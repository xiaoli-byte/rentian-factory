export default `
/* Live mode uses the same header and stage as the original model. */
body:not(.cam-on) :is(.cam-ui,#cam-exit), .cam-on :is(#opts,#side,#sideBtn,#legend,#help,#mTools,#goLive){display:none!important}
.cam-on #app{grid-template-columns:clamp(368px,33vw,530px) minmax(0,1fr)}
.cam-on header.top{min-height:62px;gap:16px;padding-inline:20px}
.cam-ui{font-size:14px;--pine:#146749;--mint:#2ba171;--ash:#64756e;--border:#dce5e0;--night:#122a23;--soft:#edf4f1;color:var(--night)}
.cam-ui :is(select,input,button),#goLive,#cam-exit{font:inherit;color:inherit;border-radius:7px;background:none;border:1px solid transparent;min-width:0;padding:7px 10px}
.cam-ui :is(button,select),#goLive,#cam-exit{cursor:pointer}
.cam-ui button,#goLive,#cam-exit{white-space:nowrap;display:inline-flex;justify-content:center;align-items:center;gap:6px;line-height:1.35;font-weight:500}
.cam-ui :is(button,input,select):focus-visible,#goLive:focus-visible,#cam-exit:focus-visible{outline:3px solid #4ebf90;outline-offset:1px}
.cam-ui :is(input,select){border-color:var(--border);background:#fff}
.cam-ui button:hover,#cam-exit:hover{background:var(--soft);color:var(--pine)}
.cam-ui button:disabled,#goLive:disabled,#cam-exit:disabled{opacity:.46;cursor:default}
#goLive,.cam-ui button.cam-primary,.cam-ui button[aria-pressed=true]:not(.cam-quality){background:var(--pine,#146749);color:#fff;border-color:transparent}
#goLive:hover,.cam-ui button.cam-primary:hover{background:#0b5038}
#cam-end{display:flex;gap:6px;margin-left:auto}
#cam-end button{border-color:var(--line)}
#cam-nav,#cam-sites,#cam-views{display:flex;align-items:center;gap:3px}
#cam-nav{gap:14px;min-width:0;overflow:auto;scrollbar-width:thin}
#cam-sites,#cam-views{background:var(--soft);border-radius:9px;padding:3px}
#cam-nav button{padding:6px 10px;font-size:13px}
#cam-fit,#cam-labels[aria-pressed=false]{color:var(--ink)}
#cam-panel{color-scheme:light;background:#fff;min-height:0;overflow:auto;scrollbar-width:thin;overscroll-behavior:contain;border-right:1px solid var(--border);padding:0 18px 14px;grid-area:2/1}
.cam-on #stage{grid-area:2/2}
.cam-head,.cam-head b,#cam-location,.cam-listhead,#cam-editor>div{display:flex;align-items:center;justify-content:space-between;gap:8px}
.cam-head{padding:16px 0 13px}
.cam-head b{font-size:17px;letter-spacing:.02em}
.cam-head b svg{stroke:var(--pine);width:21px;height:21px}
#cam-online{display:flex;align-items:center;gap:6px;color:var(--pine);font-size:13px;font-weight:600;font-variant-numeric:tabular-nums}
#cam-online:before,.cam-state:before,#cam-grid button:before{content:"";display:inline-block;border-radius:50%;width:7px;height:7px;background:var(--mint)}
#cam-online.warn{color:#91582b}#cam-online.warn:before{background:#d38638}
#cam-video{width:100%;aspect-ratio:16/9;border-radius:10px;overflow:hidden;position:relative;background:#0d1c18;color:white;isolation:isolate}
#cam-video.maximized,#cam-video:fullscreen{background:#080c0a;position:fixed;inset:0;z-index:100;width:100%;height:100%;border-radius:0}
#cam-video canvas{width:100%;height:100%;object-fit:contain;display:block}
.cam-message{position:absolute;inset:0;display:grid;place-items:center;color:#d7e9e1;font-size:13px;text-align:center;padding:10px}
.cam-caption,.cam-controls{position:absolute;display:flex;align-items:center;gap:6px}
.cam-caption{left:10px;top:10px;background:#0a1715cf;border-radius:5px;padding:4px 8px;font:600 14px var(--f-mono)}
.cam-state{display:flex;align-items:center;gap:5px;padding-left:8px;border-left:1px solid #ffffff55;font:500 12px var(--f-body)}
.cam-state:before{background:#dea458}
[data-state=live] .cam-state:before{background:#4fe5a2}
[data-state=error] .cam-state:before,#cam-grid button[data-online=false]:before{background:#ec705a}
.cam-controls{inset:auto 0 0;gap:4px;padding:23px 9px 6px;background:linear-gradient(transparent,#000a)}
.cam-controls button{font-size:13px;padding:5px 6px;color:#fff;min-height:31px}
.cam-controls button:hover{background:#ffffff33;color:white}
.cam-quality{margin-left:auto}
#cam-location{padding:14px 0 16px;border-bottom:1px solid var(--border)}
#cam-location>div{min-width:0}
#cam-place,#cam-desc{display:block;overflow:hidden;white-space:nowrap;text-overflow:ellipsis}
#cam-place{font-size:16px}
#cam-desc{font-size:12px;color:var(--ash);margin-top:3px}
#cam-edit{flex:none;padding:8px 14px}
#cam-editor{padding:9px 0 12px;border-bottom:1px solid var(--border);display:grid;gap:7px}
#cam-name{width:100%}
#cam-editor label,#cam-cancel{color:var(--ash)}
#cam-axes{position:absolute;inset:0;width:100%;height:100%;pointer-events:none;display:none}
#cam-nav [hidden],#cam-north[hidden],#cam-panel [hidden],#cam-pins [hidden],#cam-tip[hidden]{display:none!important}
#cam-editor .cam-fields{justify-content:flex-start;gap:6px}
#cam-editor .cam-fields label{display:flex;gap:5px;align-items:center;white-space:nowrap;font-size:12px}
#cam-editor .cam-fields input{max-width:72px;padding:6px 4px;font:14px var(--f-mono);color:var(--night)}
#cam-bearings{font-size:11px;color:var(--ash)}
#cam-editor #cam-remove{margin-left:auto;padding-inline:3px;font-size:12px}
#cam-evidence{display:flex;align-items:center;gap:8px;background:#f2f7f5;padding:8px 10px;border-radius:7px;color:#45665c;font-size:12px;line-height:1.65;margin-top:9px}
#cam-evidence b{margin-right:8px;color:#136545}
#cam-evidence.pending{background:#fff4e2;color:#754411}
#cam-evidence.pending b{color:#974a0c}
#cam-confirm{background:#914806;color:white;padding:6px 10px;margin-left:auto}
#cam-confirm:hover{background:#703705}
#cam-editor button{padding-block:6px}
#cam-remove{color:#ab372b}
#cam-save{border-color:var(--border)}
#cam-editor>div:last-child button{flex:auto}
#cam-alert{padding:8px 10px;background:#fff4e4;color:#8e4818;font-size:13px;margin-top:8px;border-radius:5px}
.cam-listhead{padding:12px 0}
.cam-listhead b{font-size:15px}
#cam-count{font-size:12px;font-weight:400;color:var(--ash);margin-left:6px}
#cam-filter{font-size:13px;padding:5px 7px}
#cam-grid{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:6px}
#cam-grid button{border:1px solid var(--border);background:#f8faf9;padding:0 4px;font:600 14px var(--f-mono);height:clamp(28px,calc((100vh - min(18.56vw,298px) - 388px) / 8),46px);position:relative}
#cam-grid button:before{width:6px;height:6px;flex-shrink:0}
#cam-grid button[data-online=undefined]:before{background:#9da9a3}
#cam-grid button.placed:after{content:"";border:4px solid transparent;border-top-color:currentColor;border-right-color:currentColor;position:absolute;top:1px;right:1px;border-top-right-radius:4px}
#cam-grid button.placed:not(.pending):after{display:none}
#cam-grid button.pending:after{border-width:5px;border-top-color:#db852c;border-right-color:#db852c}
#cam-grid button.pending:not([aria-pressed=true]){background:#fff7eb;border-color:#eed1ac;color:#844200}
#cam-grid button:hover{background:#d9eee4;border-color:#80b9a3}
#cam-grid button[aria-pressed=true]{background:var(--pine);color:white}
#cam-grid button[aria-pressed=true][data-online=true]:before{background:#79efb7}
#cam-empty{padding:20px;text-align:center;color:var(--ash)}
#cam-progress{height:3px;background:linear-gradient(to right,var(--mint) var(--done),var(--soft) var(--done));margin-top:14px}
#cam-pins{position:absolute;inset:0;pointer-events:none}
#stage.cam-editing canvas{cursor:crosshair}
#cam-tip{position:absolute;bottom:18px;left:50%;transform:translateX(-50%);padding:9px 16px;border-radius:8px;max-width:90%;width:max-content;background:#112f27eb;color:white;pointer-events:none;font-size:13px;box-shadow:0 3px 14px #0b332327}
#cam-pins :is(.cam-anchor,.cam-pin){--tone:#175645;position:absolute;top:0;left:0}
#cam-pins .pending{--tone:#a5570d}
#cam-pins .selected{--tone:#05794f}
#cam-pins .pending.selected{--tone:#bb5400}
#cam-pins .draft{--tone:#174db3}
#cam-pins .cam-pin{pointer-events:auto;background:var(--tone);color:#fff;border:1.5px solid white;box-shadow:0 2px 8px #001c1c44;padding:4px 6px;font:600 13px var(--f-mono);gap:4px;border-radius:7px;opacity:1;z-index:2;width:61px;height:26px}
#cam-pins .cam-pin svg{width:15px;height:15px}
#cam-pins .cam-pin.selected,#cam-pins .cam-pin:hover{background:var(--tone);z-index:3;box-shadow:0 0 0 2px var(--tone),0 3px 9px #001c1c4d}
#cam-pins .cam-anchor{width:0;height:0;pointer-events:none;filter:drop-shadow(0 1px 2px #071a1a44)}
#cam-pins .cam-anchor.selected{z-index:1}
#cam-pins .cam-anchor:after{position:absolute;content:"";width:10px;height:10px;top:-5px;left:-5px;border-radius:50%;background:var(--tone);border:2px solid white;box-sizing:border-box}
#cam-pins .cam-anchor.selected:after{box-shadow:0 0 0 2px var(--tone),0 0 0 6px #ffffff9c}
#cam-pins .cam-anchor span,#cam-pins .cam-anchor i{position:absolute;top:-1px;left:0;height:2px;background:var(--tone);transform-origin:left center;box-shadow:0 0 0 1px #fffc}
#cam-pins .cam-anchor i{top:-2px;height:4px;width:26px;background:var(--tone);box-shadow:0 0 0 1.5px white}
#cam-pins .cam-anchor i:after,#cam-pins .cam-anchor i:before{content:"";display:block;position:absolute;top:50%;right:-10px;transform:translateY(-50%);border-left:12px solid var(--tone);border-block:7px solid transparent}
#cam-pins .cam-anchor i:before{right:-13px;border-left:16px solid white;border-block-width:9px}
#cam-pins .cam-anchor.selected i{width:38px}
#cam-pins.compact .cam-anchor i{width:13px}
#cam-pins.compact .cam-anchor.selected i{width:17px}
.cam-editing #cam-pins .cam-pin{pointer-events:none}
#cam-north{position:absolute;right:18px;top:16px;border:1px solid #dce5e0;background:#fffffff2;box-shadow:0 2px 9px #1e413422;width:42px;height:42px;border-radius:50%;display:grid;place-items:center;pointer-events:none}
#cam-north i{position:absolute;inset:2px;transform:rotate(var(--north,0rad))}
#cam-north i:before{content:"";display:block;margin:auto;width:0;border-bottom:10px solid #ad4929;border-inline:5px solid transparent}
#cam-north b{font-size:12px}
@media(min-width:721px){
  #cam-progress{display:none}
  #cam-panel{padding-bottom:8px}
  #cam-evidence{padding-block:6px;line-height:1.5}
}
@media(max-width:1220px){
  .cam-on header.top{gap:8px;padding-inline:12px}
  #cam-nav button{padding-inline:6px}
  #cam-nav{gap:4px}
  .cam-on .brand>div:last-child>span{display:none}
}
@media(max-width:1090px){
  .cam-on header.top{flex-wrap:wrap}
  #cam-nav{order:3;width:100%}
  .cam-on #app{grid-template-columns:340px minmax(0,1fr)}
  #cam-panel{padding-inline:12px}
}
@media(max-width:720px){
  .cam-on #app{grid-template-columns:minmax(0,1fr);grid-template-rows:auto minmax(220px,49%) 1fr;overflow:auto}
  .cam-on #stage{grid-area:3/1;min-height:210px}
  #cam-panel{grid-area:2/1;padding-inline:14px;border-bottom:1px solid var(--border)}
  .cam-on header.top{min-height:0;gap:5px}
  #cam-nav{flex-wrap:wrap;overflow:visible;gap:4px}
  #cam-sites{width:100%;overflow-x:auto;scrollbar-width:thin;gap:1px}
  #cam-nav button{font-size:12px;padding:4px 6px}
  #cam-sites button{flex:1 0 auto}
  #cam-nav #cam-sites button{font-size:11px;padding:5px 3px}
  #cam-fit{margin-left:auto}
  #cam-views{padding:1px}
  #cam-views button{min-width:54px}
  .cam-on #app{grid-template-rows:auto minmax(230px,47%) minmax(215px,1fr)}
  #cam-tip{bottom:8px;font-size:12px;padding:6px 8px;max-width:76%;text-align:center}
  .cam-head{padding:6px 0}
  .cam-head b{font-size:15px}
  #cam-video{max-height:22vh}
  #cam-video:fullscreen,#cam-video.maximized{max-height:none}
  #cam-location{padding:8px 0}
  .cam-listhead{padding:8px 0}
  #cam-desc{font-size:11px}
}
@media(max-height:780px) and (min-width:721px){
  .cam-head{padding:9px 0}
  #cam-location,.cam-listhead{padding:9px 0}
  #cam-grid{gap:5px}
  #cam-grid button{height:clamp(26px,calc((100vh - min(18.56vw,298px) - 321px) / 8),33px)}
  #cam-evidence{margin-top:6px;padding-block:4px}
}
@media(max-width:1090px) and (min-width:721px) and (max-height:820px){
  #cam-grid button{height:27px}
  .cam-head,.cam-listhead,#cam-location{padding-block:7px}
}
`;
