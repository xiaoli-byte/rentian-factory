import { Badge, Button, Card, Popconfirm, Progress, Select, Space, Table, Tabs, Tag } from 'antd';
import { api } from '../lib/api';
import { useAuth } from '../lib/auth';
import { act, useApi } from '../lib/hooks';
import { ROBOT_STATUS, dur, n } from '../lib/format';
import { C } from '../lib/theme';
import { useEffect } from 'react';

interface Robot { id: string; kind: string; model: string; enabled: boolean; status: string; label: string; battery: number; todayDist: number; odometer: number; runSeconds: number; taskCodes: string[]; waiting: boolean }
interface Cell { id: string; kind: string; row: string; size: string; moved: boolean; skuCode: string | null; sku: { name: string } | null; today: { inspected: number; ng: number; totes: number } }

export default function Devices() {
  const { can } = useAuth();
  const robots = useApi<Robot[]>('/robots');
  const cells = useApi<Cell[]>('/cells');
  const skus = useApi<Array<{ code: string; name: string }>>('/skus');
  useEffect(() => { const t = setInterval(robots.reload, 3000); return () => clearInterval(t); }, [robots.reload]);
  return (
    <Card size="small">
      <Tabs items={[
        {
          key: 'r', label: '机器人', children: (
            <Table size="small" rowKey="id" dataSource={robots.data ?? []} pagination={false} columns={[
              { title: '编号', dataIndex: 'id', render: (v: string) => <b className="mono">{v}</b> },
              { title: '类型', dataIndex: 'kind', render: (v: string) => (v === 'AMR' ? '搬运 AMR' : v === 'AGV' ? '潜伏顶升 AGV（整托）' : '箱式仓储机器人') },
              { title: '型号', dataIndex: 'model' },
              { title: '状态', render: (_: unknown, r: Robot) => <Space><Badge color={ROBOT_STATUS[r.status]?.color} text={r.label || ROBOT_STATUS[r.status]?.text} />{!r.enabled && <Tag color="purple">已暂停</Tag>}{r.waiting && <Tag color="warning">等待通行</Tag>}</Space> },
              { title: '电量', width: 140, render: (_: unknown, r: Robot) => <Progress percent={Math.round(r.battery * 100)} size="small" strokeColor={r.battery < 0.25 ? C.error : r.battery < 0.4 ? C.warning : C.success} /> },
              { title: '当前任务', dataIndex: 'taskCodes', render: (v: string[]) => (v?.length ? <span className="mono">{v.join('、')}</span> : '—') },
              { title: '今日里程', dataIndex: 'todayDist', render: (v: number) => `${n(v)} m` },
              { title: '累计里程', dataIndex: 'odometer', render: (v: number) => `${(v / 1000).toFixed(1)} km` },
              { title: '本次运行', dataIndex: 'runSeconds', render: (v: number) => dur(v || 0) },
              {
                title: '', render: (_: unknown, r: Robot) => can('manager') && (r.enabled
                  ? <Popconfirm title="暂停后，这台设备做完当前这趟作业就停下" onConfirm={() => act(() => api(`/robots/${r.id}/pause`, { method: 'POST' }), '已暂停').then(robots.reload)}><Button size="small">暂停</Button></Popconfirm>
                  : <Button size="small" type="primary" onClick={() => act(() => api(`/robots/${r.id}/resume`, { method: 'POST' }), '已恢复').then(robots.reload)}>恢复</Button>),
              },
            ]} />
          ),
        },
        {
          key: 'c', label: '注塑机（26栋）', children: (
            <Table size="small" rowKey="id" dataSource={cells.data ?? []} pagination={false} columns={[
              { title: '机台', dataIndex: 'id', render: (v: string) => <b className="mono">{v}</b> },
              { title: '机型', dataIndex: 'kind' },
              { title: '位置', dataIndex: 'row', render: (v: string, c: Cell) => <>{v}{c.moved && <Tag style={{ marginInlineStart: 6 }}>从上排移来</Tag>}</> },
              { title: '占地', dataIndex: 'size' },
              {
                title: '生产物料', dataIndex: 'skuCode', render: (v: string, c: Cell) => can('manager')
                  ? <Select size="small" value={v} style={{ width: 220 }} options={(skus.data ?? []).map((s) => ({ value: s.code, label: `${s.code} ${s.name}` }))} onChange={(code) => act(() => api(`/cells/${c.id}/sku`, { body: { skuCode: code } }), '已设置，下一箱起生效').then(cells.reload)} />
                  : c.sku?.name ?? v,
              },
              { title: '今日检测', render: (_: unknown, c: Cell) => n(c.today.inspected) },
              { title: '不良', render: (_: unknown, c: Cell) => n(c.today.ng) },
              { title: '合格率', render: (_: unknown, c: Cell) => (c.today.inspected ? `${((1 - c.today.ng / c.today.inspected) * 100).toFixed(1)}%` : '—') },
              { title: '下线满箱', render: (_: unknown, c: Cell) => n(c.today.totes) },
            ]} />
          ),
        },
      ]} />
    </Card>
  );
}
