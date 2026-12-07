/**
 * 临时检查页：不登录也能试总览页三维孪生的漫游。只在 vite dev 下用（http://localhost:5173/walk-check.html），
 * 应用里不链接，vite build 只打包 index.html，不会进生产构建。用完连同 walk-check.html、walkCheck.layout.json 一起删掉。
 * 布局用 walkCheck.layout.json（server/src/layout/layout.ts 的 layoutJson() 快照），不请求后端、不接实时推送；
 * 机器人是几台静止的示例车，用来试漫游时的点击选中。
 */
import React, { useEffect, useState } from 'react';
import ReactDOM from 'react-dom/client';
import { ConfigProvider, Input, Segmented, Typography, theme } from 'antd';
import zhCN from 'antd/locale/zh_CN';
import Twin3D, { type Offline, type Snap } from './twin/Twin3D';
import type { Layout } from './twin/scene';
import { antTheme } from './lib/theme';
import layoutJson from './walkCheck.layout.json';
import './styles.css';

const L = layoutJson as unknown as Layout;
const W28 = (lx: number, ly: number) => ({ x: lx + L.WH.ox, y: ly + L.WH.oy });
const PI = Math.PI;
const tote = (code: string) => ({ code, fill: 1 });
const visitX = (() => { const r = L.ZONES26.find((z) => z.kind === 'visit')!.rect; return (r[0] + r[2]) / 2; })();
const robot = (id: string, kind: 'AMR' | 'ACR', p: { x: number; y: number }, yaw: number, loads: Array<{ code: string; fill: number } | null>) =>
  ({ id, kind, x: p.x, y: p.y, yaw, ch: 0.4, status: 'idle', battery: 0.8, waiting: false, loads, car: null });
const snap: Snap = {
  t: 0, speed: 1, cells: [], conv: [], stand: [], ws: [], doors: [1, 1],
  robots: [
    robot('AMR-1', 'AMR', { x: visitX, y: -8 }, PI / 2, [tote('T0001'), null]),
    robot('AMR-2', 'AMR', { x: 13.3, y: 24.7 }, PI, [null, null]),
    robot('AMR-3', 'AMR', L.AMR_QUEUE[0], PI, [null, null]),
    robot('ACR-1', 'ACR', W28(L.AX[3], 16), PI / 2, [tote('T0002'), null, null]),
    robot('ACR-2', 'ACR', W28(L.WORKSTATIONS[1].x, L.WORKSTATIONS[1].dockLy), L.WORKSTATIONS[1].face, [null, tote('T0003'), null]),
    robot('ACR-3', 'ACR', W28(L.IDLE[0].x, L.IDLE[0].ly), L.IDLE[0].face ?? PI / 2, [null, null, null]),
  ],
};
// 箱位：固定的伪随机六成有箱
const bits = Array.from({ length: L.SLOT_COUNT }, (_, i) => (((i * 2654435761) >>> 0) % 10 < 6 ? '1' : '0')).join('');
const offline: Offline = { layout: L, bits, snap };

function Page({ dark, setDark }: { dark: boolean; setDark: (v: boolean) => void }) {
  const { token } = theme.useToken();
  const [sel, setSel] = useState<string | null>(null);
  return (
    <div style={{ height: '100vh', display: 'flex', flexDirection: 'column', gap: 8, padding: 8, boxSizing: 'border-box', background: token.colorBgLayout, color: token.colorText }}>
      <div style={{ display: 'flex', flexWrap: 'wrap', alignItems: 'center', gap: 10 }}>
        <b>漫游检查（临时页面）</b>
        <Segmented size="small" value={dark ? 'dark' : 'light'} onChange={(v) => setDark(v === 'dark')} options={[{ label: '浅色', value: 'light' }, { label: '深色', value: 'dark' }]} />
        <Typography.Text type="secondary">选中：{sel ?? '无'}</Typography.Text>
        <Input size="small" style={{ width: 280 }} placeholder="在这里打 W/A/S/D、方向键，画面不应跟着走" />
      </div>
      <div style={{ flex: 1, minHeight: 0, borderRadius: 6, overflow: 'hidden', background: token.colorBgContainer }}>
        <Twin3D dark={dark} selected={sel} onSelect={setSel} offline={offline} />
      </div>
    </div>
  );
}

function App() {
  const [dark, setDark] = useState(() => window.matchMedia?.('(prefers-color-scheme: dark)').matches ?? false);
  useEffect(() => { document.documentElement.style.colorScheme = dark ? 'dark' : 'light'; }, [dark]);
  return (
    <ConfigProvider locale={zhCN} theme={antTheme(dark)}>
      <Page dark={dark} setDark={setDark} />
    </ConfigProvider>
  );
}

ReactDOM.createRoot(document.getElementById('root')!).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>,
);
