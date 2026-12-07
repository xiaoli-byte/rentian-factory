import { useMemo, useState } from 'react';
import { Badge, Card, Empty, Progress, Space, Tag, Tooltip, Typography, theme } from 'antd';
import { useNavigate } from 'react-router-dom';
import EChart from '../components/EChart';
import { useApi, useRt } from '../lib/hooks';
import { ROBOT_STATUS, TASK_STATUS, TASK_TYPE, dur, loc, n, pct } from '../lib/format';
import { C, MONO } from '../lib/theme';
import Twin3D from '../twin/Twin3D';

interface Kpi {
  overview: {
    mode: string; tasks: { created: number; done: number; failed: number; running: number; pending: number; rate: number };
    flow: { inbound: number; outbound: number; picks: number }; slots: { total: number; occupied: number; reserved: number; empty: number; locked: number };
    production: { inspected: number; ng: number; totes: number }; robots: { total: number; dist: Record<string, number> }; alarms: number;
  };
  running: Array<{ code: string; type: string; status: string; robotId: string | null; from: string; to: string; ageSec: number; runSec: number }>;
  robots: Array<{ id: string; kind: string; model: string; status: string; label: string; battery: number; todayDist: number; odometer: number; runSeconds: number; taskCodes: string[]; waiting: boolean; enabled: boolean }>;
}

export default function Overview({ dark }: { dark: boolean }) {
  const { token } = theme.useToken();
  const nav = useNavigate();
  const [kpi, setKpi] = useState<Kpi | null>(null);
  const [sel, setSel] = useState<string | null>(null);
  const daily = useApi<Array<{ day: string; done: number; failed: number; byType: Record<string, number> }>>('/stats/daily', { days: 7 });
  const alarms = useApi<{ rows: Array<{ id: number; at: string; level: string; source: string; message: string }> }>('/alarms', { acked: 0, pageSize: 5 });
  useRt<Kpi>('kpi', setKpi);
  useRt('alarm', () => alarms.reload());
  const o = kpi?.overview;
  const tile = { background: token.colorFillQuaternary };

  const dayOpt = useMemo(() => {
    const rows = daily.data ?? [];
    const types = ['PUTAWAY', 'RETRIEVE', 'TRANSPORT', 'RETURN', 'EMPTY_RETURN', 'EMPTY_SUPPLY'];
    const colors = [C.primary, C.brand, '#7fa6b5', '#c9a06c', C.idle, '#a3b8a0'];
    return {
      tooltip: { trigger: 'axis' },
      legend: { bottom: 0, itemWidth: 10, itemHeight: 8, textStyle: { fontSize: 11, color: token.colorTextSecondary } },
      grid: { left: 34, right: 6, top: 10, bottom: 40 },
      xAxis: { type: 'category', data: rows.map((r) => r.day.slice(5)), axisLabel: { color: token.colorTextSecondary, fontSize: 11 }, axisLine: { lineStyle: { color: token.colorBorder } } },
      yAxis: { type: 'value', axisLabel: { color: token.colorTextSecondary, fontSize: 11 }, splitLine: { lineStyle: { color: token.colorBorderSecondary } } },
      series: types.map((t, i) => ({ name: TASK_TYPE[t], type: 'bar', stack: 'a', barWidth: 14, itemStyle: { color: colors[i] }, data: rows.map((r) => r.byType[t] || 0) })),
    };
  }, [daily.data, token]);

  const passRate = o && o.production.inspected ? 1 - o.production.ng / o.production.inspected : null;

  return (
    <div className="ov">
      {/* 左：任务和流量 */}
      <div className="ov-col">
        <Card size="small" title="今日任务">
          <div style={{ display: 'flex', alignItems: 'center', gap: 14 }}>
            <Progress type="circle" size={96} percent={Math.round((o?.tasks.rate ?? 0) * 100)} strokeColor={C.primary} format={(p) => <span className="mono" style={{ fontSize: 20 }}>{p}%</span>} />
            <div style={{ display: 'grid', gap: 2 }}>
              <Typography.Text type="secondary" style={{ fontSize: 12 }}>完成率（今天创建的任务）</Typography.Text>
              <span><b className="mono" style={{ fontSize: 22 }}>{n(o?.tasks.done ?? 0)}</b> <Typography.Text type="secondary">/ {n(o?.tasks.created ?? 0)} 已完成</Typography.Text></span>
              <Space size={6} wrap>
                <Tag color="processing">执行中 {o?.tasks.running ?? 0}</Tag>
                <Tag>待执行 {o?.tasks.pending ?? 0}</Tag>
                {!!o?.tasks.failed && <Tag color="error">失败 {o.tasks.failed}</Tag>}
              </Space>
            </div>
          </div>
          <div className="kpi-row" style={{ marginTop: 12 }}>
            <div style={tile}><span>入库上架</span><b className="mono">{n(o?.flow.inbound ?? 0)}</b></div>
            <div style={tile}><span>出库取箱</span><b className="mono">{n(o?.flow.outbound ?? 0)}</b></div>
            <div style={tile}><span>拣选完成</span><b className="mono">{n(o?.flow.picks ?? 0)}</b></div>
          </div>
        </Card>
        <Card size="small" title="近 7 天完成任务">
          {daily.data ? <EChart option={dayOpt} height={190} dark={dark} /> : <Empty />}
        </Card>
        <Card size="small" title="库位与产线">
          <div style={{ display: 'grid', gap: 8 }}>
            <div>
              <Typography.Text type="secondary" style={{ fontSize: 12 }}>货架占用 {o ? pct(o.slots.occupied / o.slots.total) : '—'}</Typography.Text>
              <Progress percent={o ? Math.round((o.slots.occupied / o.slots.total) * 100) : 0} showInfo={false} strokeColor={C.primary} size="small" />
              <Typography.Text style={{ fontSize: 12 }} className="mono">有箱 {n(o?.slots.occupied ?? 0)} · 空 {n(o?.slots.empty ?? 0)} · 预留 {n(o?.slots.reserved ?? 0)} · 锁定 {n(o?.slots.locked ?? 0)}</Typography.Text>
            </div>
            <div className="kpi-row">
              <div style={tile}><span>今日检测</span><b className="mono">{n(o?.production.inspected ?? 0)}</b></div>
              <div style={tile}><span>合格率</span><b className="mono">{passRate == null ? '—' : `${(passRate * 100).toFixed(1)}%`}</b></div>
              <div style={tile}><span>下线满箱</span><b className="mono">{n(o?.production.totes ?? 0)}</b></div>
            </div>
          </div>
        </Card>
      </div>

      {/* 中：数字孪生 + 进行中任务 */}
      <div className="ov-col center">
        <Card size="small" className="grow" styles={{ body: { padding: 0 } }}>
          <Twin3D dark={dark} selected={sel} onSelect={setSel} />
        </Card>
        <Card size="small" title="进行中的任务" extra={<a onClick={() => nav('/tasks')}>全部任务</a>} styles={{ body: { padding: '4px 12px', maxHeight: 190, overflow: 'auto' } }}>
          {(kpi?.running ?? []).length === 0 ? <Empty image={Empty.PRESENTED_IMAGE_SIMPLE} description="没有进行中的任务" /> : (
            <table style={{ width: '100%', fontSize: 12, borderCollapse: 'collapse' }}>
              <thead><tr style={{ color: token.colorTextSecondary, textAlign: 'left' }}><th>任务</th><th>类型</th><th>路线</th><th>设备</th><th>状态</th><th style={{ textAlign: 'right' }}>持续</th></tr></thead>
              <tbody>
                {kpi!.running.map((t) => (
                  <tr key={t.code} style={{ borderTop: `1px solid ${token.colorBorderSecondary}` }}>
                    <td className="mono">{t.code}</td><td>{TASK_TYPE[t.type]}</td><td>{loc(t.from)} → {loc(t.to)}</td>
                    <td>{t.robotId ? <a onClick={() => setSel(t.robotId)}>{t.robotId}</a> : '—'}</td>
                    <td><Badge status={TASK_STATUS[t.status]?.color as any} text={TASK_STATUS[t.status]?.text} /></td>
                    <td className="mono" style={{ textAlign: 'right', color: t.ageSec > 900 ? C.error : undefined }}>{dur(t.status === 'pending' ? t.ageSec : t.runSec)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </Card>
      </div>

      {/* 右：设备 */}
      <div className="ov-col">
        <Card size="small" title="设备状态">
          <div className="dist">
            {['busy', 'idle', 'charging', 'paused', 'fault', 'offline'].map((k) => (
              <div key={k} style={tile}>
                <b className="mono" style={{ color: (o?.robots.dist[k] ?? 0) > 0 ? ROBOT_STATUS[k].color : undefined }}>{o?.robots.dist[k] ?? 0}</b>
                <span>{ROBOT_STATUS[k].text}</span>
              </div>
            ))}
          </div>
        </Card>
        <Card size="small" title="设备列表" className="grow" extra={<a onClick={() => nav('/devices')}>详情</a>}>
          {(kpi?.robots ?? []).map((r) => (
            <div key={r.id} className={'robot-row' + (sel === r.id ? ' sel' : '')} onClick={() => setSel(sel === r.id ? null : r.id)}>
              <div>
                <b style={{ fontFamily: MONO }}>{r.id}</b>
                <div style={{ fontSize: 11, color: token.colorTextSecondary }}>{r.kind === 'AMR' ? '搬运' : r.kind === 'AGV' ? '整托' : '仓储'}</div>
              </div>
              <div style={{ minWidth: 0 }}>
                <div><Badge color={ROBOT_STATUS[r.status]?.color} text={<span style={{ fontSize: 13 }}>{r.label || ROBOT_STATUS[r.status]?.text}</span>} />{r.waiting && <Tag color="warning" style={{ marginInlineStart: 6, fontSize: 11 }}>等待通行</Tag>}</div>
                <div className="meta">今日 {n(r.todayDist)} m · 累计 {n(Math.round(r.odometer / 1000))} km{r.taskCodes?.length ? ` · ${r.taskCodes.join('、')}` : ''}</div>
              </div>
              <Tooltip title={`电量 ${Math.round(r.battery * 100)}%`}>
                <Progress percent={Math.round(r.battery * 100)} size="small" showInfo={false} strokeColor={r.battery < 0.25 ? C.error : r.battery < 0.4 ? C.warning : C.success} />
                <div className="mono" style={{ fontSize: 11, textAlign: 'right' }}>{Math.round(r.battery * 100)}%</div>
              </Tooltip>
            </div>
          ))}
        </Card>
        <Card size="small" title="未处理告警" extra={<a onClick={() => nav('/alarms')}>全部</a>} styles={{ body: { padding: '4px 12px' } }}>
          {(alarms.data?.rows ?? []).length === 0 ? <Typography.Text type="secondary" style={{ fontSize: 12 }}>没有未处理的告警</Typography.Text> :
            alarms.data!.rows.map((a) => (
              <div key={a.id} style={{ fontSize: 12, padding: '4px 0', borderBottom: `1px solid ${token.colorBorderSecondary}` }}>
                <Badge status={a.level === 'error' ? 'error' : a.level === 'warn' ? 'warning' : 'default'} /> {a.message}
              </div>
            ))}
        </Card>
      </div>
    </div>
  );
}
