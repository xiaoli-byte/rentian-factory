import { useMemo, useState } from 'react';
import { Button, Card, Descriptions, Drawer, Input, Popconfirm, Segmented, Select, Space, Tag, Timeline, Tooltip, Typography, theme } from 'antd';
import { ArrowLeftOutlined, LeftOutlined, RightOutlined } from '@ant-design/icons';
import { api } from '../lib/api';
import { useAuth } from '../lib/auth';
import { act, useApi, useRtReload } from '../lib/hooks';
import { SLOT_STATUS, TOTE_STATE, d, dt, loc } from '../lib/format';
import { isDarkBg, slotPalette } from '../lib/theme';
import Rack3D, { FACES, faceName, type Face } from '../twin/Rack3D';
import type { Layout } from '../twin/scene';

interface Slot { code: string; rack: number; side: string; col: number; level: number; status: string; locked: boolean; lockReason: string | null; toteCode: string | null; tote: { code: string; skuCode: string | null; qty: number; state: string; producedAt: string | null } | null }

const readView = (): '3d' | '2d' => { try { return localStorage.getItem('wms.slots.view') === '2d' ? '2d' : '3d'; } catch { return '3d'; } };

export default function Slots() {
  const { can } = useAuth();
  const { token } = theme.useToken();
  const dark = isDarkBg(token.colorBgContainer);
  const pal = slotPalette(dark);
  const [view, setViewState] = useState(readView);
  const setView = (v: '3d' | '2d') => { setViewState(v); try { localStorage.setItem('wms.slots.view', v); } catch { /* 忽略 */ } };
  const [rack, setRackState] = useState(1);
  const [face, setFace] = useState<Face | null>(null);
  const pickFace = (f: Face | null) => { setFace(f); if (f) setRackState(f.rack); };
  const setRack = (r: number) => { setRackState(r); if (face) setFace(FACES.find((f) => f.rack === r && f.side === face.side) ?? FACES.find((f) => f.rack === r) ?? null); };
  const fi = face ? FACES.findIndex((f) => f.rack === face.rack && f.side === face.side) : -1;

  const data = useApi<Slot[]>(`/slots/rack/${rack}`);
  const lay = useApi<Layout>('/layout');
  const nRack = lay.data?.RACK_CX.length ?? 8, nLev = lay.data?.LEV.length ?? 8, perSeg = lay.data?.COLS_PER_SEG ?? 25, nSeg = lay.data?.SEGY.length ?? 1;
  const nCol = perSeg * nSeg;
  useRtReload(['task'], () => { if (view === '2d' || face) data.reload(); }, 4000);
  const [cur, setCur] = useState<string | null>(null);
  const detail = useApi<Slot & { tote: any; moves: Array<{ id: number; at: string; from: string; to: string }> }>(cur ? `/slots/${cur}` : null);
  const [reason, setReason] = useState('');

  // 柱子占掉的列：这一排两面都空出来，网格里画成灰格（只一面不用的列、货架南头没装的列，网格里显示「无箱位」）
  const skipCols = useMemo(() => new Set((lay.data?.SLOT_SKIP ?? []).filter(([r, , sd]) => r === rack && !sd).map(([, c]) => c)), [lay.data, rack]);
  const rackSides = lay.data?.RACK_SIDES?.[rack - 1] ?? 'WE';
  const perFace = (nCol - skipCols.size) * nLev;
  const faces = useMemo(() => {
    const rows = data.data ?? [];
    return (['W', 'E'] as const).filter((side) => rackSides.includes(side)).map((side) => {
      const grid: Array<Array<Slot | null>> = [];
      for (let lv = nLev; lv >= 1; lv--) {
        const at = new Map(rows.filter((s) => s.side === side && s.level === lv).map((s) => [s.col, s]));
        grid.push(Array.from({ length: nCol }, (_, i) => at.get(i + 1) ?? null));
      }
      return { side, grid, used: rows.filter((s) => s.side === side && s.status !== 'empty').length };
    });
  }, [data.data, nLev, nCol, rackSides]);

  const color = (s: Slot) => s.status === 'reserved_in' ? pal.reservedIn : s.status === 'reserved_out' ? pal.reservedOut : s.status === 'empty' ? token.colorFillSecondary
    : s.tote?.state === 'partial' ? pal.partial : s.tote?.state === 'empty' ? pal.emptyTote : pal.full;
  const legend: Array<[string, string, boolean?]> = [
    ['空', token.colorFillSecondary], ['满箱', pal.full], ['余箱', pal.partial], ['存放的空箱', pal.emptyTote],
    ['预留入库', pal.reservedIn], ['预留出库', pal.reservedOut], ['锁定', pal.locked, true],
  ];
  const faceUsed = face && data.data?.[0]?.rack === face.rack ? faces.find((f) => f.side === face.side)?.used : undefined;

  return (
    <Card size="small" styles={{ body: view === '3d' ? { padding: 8 } : undefined }} title={
      <Space wrap>
        <Segmented value={view} onChange={(v) => setView(v as '3d' | '2d')} options={[{ value: '3d', label: '3D 立体' }, { value: '2d', label: '平面图' }]} />
        {view === '2d' ? (
          <Segmented value={rack} onChange={(v) => setRack(v as number)} options={Array.from({ length: nRack }, (_, i) => i + 1).map((r) => ({ value: r, label: `R${r}` }))} />
        ) : (
          <>
            {face && <Button size="small" icon={<ArrowLeftOutlined />} onClick={() => pickFace(null)}>全库</Button>}
            {face && <Button size="small" icon={<LeftOutlined />} disabled={fi <= 0} onClick={() => pickFace(FACES[fi - 1])} title="西边一面" />}
            <Select size="small" style={{ width: 118 }} placeholder="选一面查看" value={face ? fi : undefined} onChange={(i: number) => pickFace(FACES[i])}
              options={FACES.map((f, i) => ({ value: i, label: faceName(f) }))} />
            {face && <Button size="small" icon={<RightOutlined />} disabled={fi >= FACES.length - 1} onClick={() => pickFace(FACES[fi + 1])} title="东边一面" />}
            {face && faceUsed != null && <Typography.Text type="secondary" style={{ fontSize: 12, fontWeight: 400 }}>占用 {faceUsed} / {perFace}</Typography.Text>}
          </>
        )}
      </Space>
    } extra={
      <Space size={12} wrap style={{ fontSize: 12 }}>
        {legend.map(([t, c, ring]) => (
          <span key={t}><i style={{ display: 'inline-block', width: 10, height: 10, borderRadius: 2, marginRight: 4, verticalAlign: -1, ...(ring ? { border: `2px solid ${c}` } : { background: c }) }} />{t}</span>
        ))}
      </Space>
    }>
      {view === '3d' ? (
        // 正视图：一面约 13 m 长、3.3 m 高，画布按这个比例收矮，不留大片空白
        <div style={{ height: face ? 'clamp(300px, calc((100vw - 260px) / 3), 600px)' : 'clamp(460px, calc(100vh - 190px), 860px)' }}>
          <Rack3D dark={dark} face={face} onFace={pickFace} selected={cur} onSlot={setCur} />
        </div>
      ) : faces.map((f) => (
        <div key={f.side} style={{ marginBottom: 18 }}>
          <Typography.Text strong>R{rack} {f.side === 'W' ? '西面' : '东面'}</Typography.Text>
          <Typography.Text type="secondary" style={{ marginInlineStart: 8, fontSize: 12 }}>{nLev} 层 × {nCol} 列，占用 {f.used} / {perFace}（左边是南端{nSeg > 1 ? `，每 ${perSeg} 列之间是横向通道` : ''}）</Typography.Text>
          <div style={{ overflowX: 'auto', marginTop: 6 }}>
            <div className="rack-grid" style={{ gridTemplateColumns: `28px ${Array.from({ length: nSeg }, () => `repeat(${perSeg}, 16px)`).join(' 10px ')}`, minWidth: 28 + nCol * 17 + (nSeg - 1) * 10 }}>
              {f.grid.map((row, ri) => [
                <span key={`l${ri}`} style={{ fontSize: 11, color: token.colorTextSecondary, lineHeight: '14px' }}>{nLev - ri} 层</span>,
                ...row.flatMap((s, ci) => {
                  const cell = !s ? (
                    <Tooltip key={`c${ri}-${ci}`} title={skipCols.has(ci + 1) ? `第 ${ci + 1} 列：厂房柱子，不放箱` : '无箱位'}>
                      <div className="rack-cell" style={{ background: token.colorBorder, opacity: 0.6 }} />
                    </Tooltip>
                  ) : (
                    <Tooltip key={s.code} title={<span>{s.code}<br />{SLOT_STATUS[s.status]}{s.tote ? ` · ${s.tote.skuCode ?? ''} ${s.tote.qty} 件（${TOTE_STATE[s.tote.state] ?? s.tote.state}）` : ''}{s.locked ? ` · 锁定：${s.lockReason}` : ''}</span>}>
                      <div className="rack-cell" onClick={() => setCur(s.code)} style={{ background: color(s), boxShadow: s.locked ? `inset 0 0 0 2px ${pal.locked}` : undefined }} />
                    </Tooltip>
                  );
                  return ci > 0 && ci % perSeg === 0 ? [<span key={`g${ri}-${ci}`} />, cell] : [cell];
                }),
              ])}
            </div>
          </div>
        </div>
      ))}
      <Drawer open={!!cur} onClose={() => setCur(null)} width={460} title={<span className="mono">{cur}</span>}>
        {detail.data && (
          <>
            <Descriptions size="small" column={1} bordered items={[
              { label: '状态', children: <>{SLOT_STATUS[detail.data.status]}{detail.data.locked && <Tag color="warning" style={{ marginInlineStart: 6 }}>锁定：{detail.data.lockReason}</Tag>}</> },
              { label: '周转箱', children: detail.data.tote ? <span className="mono">{detail.data.tote.code}</span> : '—' },
              { label: '物料 / 数量', children: detail.data.tote?.skuCode ? `${detail.data.tote.skuCode} · ${detail.data.tote.qty} 件（${TOTE_STATE[detail.data.tote.state]}）` : detail.data.tote ? '空箱' : '—' },
              { label: '生产日期', children: d(detail.data.tote?.producedAt) },
            ]} />
            <Typography.Title level={5} style={{ marginTop: 16 }}>最近进出</Typography.Title>
            <Timeline items={detail.data.moves.map((m) => ({ children: `${dt(m.at)}　${loc(m.from)} → ${loc(m.to)}` }))} />
            {can('manager') && (detail.data.locked ? (
              <Button onClick={() => act(() => api(`/slots/${cur}/unlock`, { method: 'POST' }), '已解锁').then(() => { detail.reload(); data.reload(); })}>解锁</Button>
            ) : (
              <Space.Compact style={{ width: '100%' }}>
                <Input placeholder="锁定原因，例如：货架维修" value={reason} onChange={(e) => setReason(e.target.value)} />
                <Popconfirm title="锁定后不再往这个箱位放箱，也不从这里取箱出库" onConfirm={() => act(() => api(`/slots/${cur}/lock`, { body: { reason } }), '已锁定').then(() => { detail.reload(); data.reload(); })}>
                  <Button>锁定箱位</Button>
                </Popconfirm>
              </Space.Compact>
            ))}
          </>
        )}
      </Drawer>
    </Card>
  );
}
