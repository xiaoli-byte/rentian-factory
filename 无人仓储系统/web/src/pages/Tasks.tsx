import { useState } from 'react';
import { Badge, Button, Card, Descriptions, Drawer, Input, InputNumber, Popconfirm, Select, Space, Table, Timeline, Typography } from 'antd';
import { api } from '../lib/api';
import { useAuth } from '../lib/auth';
import { act, useApi, useRtReload } from '../lib/hooks';
import { TASK_STATUS, TASK_TYPE, dt, loc } from '../lib/format';

interface Task { id: number; code: string; type: string; status: string; priority: number; toteCode: string; from: string; to: string; robotId: string | null; orderId: number | null; note: string | null; error: string | null; createdAt: string; startedAt: string | null; finishedAt: string | null }

export default function Tasks() {
  const { can } = useAuth();
  const [q, setQ] = useState<Record<string, any>>({ page: 1, pageSize: 20 });
  const list = useApi<{ total: number; rows: Task[] }>('/tasks', q);
  useRtReload(['task'], list.reload, 2500);
  const [cur, setCur] = useState<string | null>(null);
  const detail = useApi<Task & { moves: Array<{ id: number; at: string; from: string; to: string }>; order: { code: string } | null }>(cur ? `/tasks/${cur}` : null);
  const [prio, setPrio] = useState<number>(5);

  const cols = [
    { title: '任务号', dataIndex: 'code', render: (v: string) => <a className="mono" onClick={() => setCur(v)}>{v}</a> },
    { title: '类型', dataIndex: 'type', render: (v: string) => TASK_TYPE[v] },
    { title: '状态', dataIndex: 'status', render: (v: string) => <Badge status={TASK_STATUS[v]?.color as any} text={TASK_STATUS[v]?.text} /> },
    { title: '周转箱', dataIndex: 'toteCode', render: (v: string) => <span className="mono">{v}</span> },
    { title: '从', dataIndex: 'from', render: loc },
    { title: '到', dataIndex: 'to', render: loc },
    { title: '设备', dataIndex: 'robotId', render: (v: string) => v || '—' },
    { title: '优先级', dataIndex: 'priority', width: 70 },
    { title: '创建', dataIndex: 'createdAt', render: dt },
    { title: '完成', dataIndex: 'finishedAt', render: dt },
  ];

  return (
    <Card size="small">
      <Space wrap style={{ marginBottom: 12 }}>
        <Input.Search placeholder="任务号 / 周转箱 / 箱位" allowClear style={{ width: 240 }} onSearch={(v) => setQ({ ...q, q: v, page: 1 })} />
        <Select placeholder="类型" allowClear style={{ width: 140 }} options={Object.entries(TASK_TYPE).map(([value, label]) => ({ value, label }))} onChange={(v) => setQ({ ...q, type: v, page: 1 })} />
        <Select placeholder="状态" allowClear mode="multiple" style={{ minWidth: 200 }} options={Object.entries(TASK_STATUS).map(([value, s]) => ({ value, label: s.text }))} onChange={(v) => setQ({ ...q, status: v.join(','), page: 1 })} />
        <Button onClick={list.reload}>刷新</Button>
      </Space>
      <Table rowKey="id" size="small" loading={list.loading} dataSource={list.data?.rows} columns={cols as any} scroll={{ x: 1100 }}
        pagination={{ current: q.page, pageSize: q.pageSize, total: list.data?.total, showSizeChanger: true, showTotal: (t) => `共 ${t} 条`, onChange: (page, pageSize) => setQ({ ...q, page, pageSize }) }} />
      <Drawer open={!!cur} onClose={() => setCur(null)} width={520} title={<span className="mono">{cur}</span>}>
        {detail.data && (
          <>
            <Descriptions column={1} size="small" bordered items={[
              { label: '类型', children: TASK_TYPE[detail.data.type] },
              { label: '状态', children: <Badge status={TASK_STATUS[detail.data.status]?.color as any} text={TASK_STATUS[detail.data.status]?.text} /> },
              { label: '周转箱', children: <span className="mono">{detail.data.toteCode}</span> },
              { label: '路线', children: `${loc(detail.data.from)} → ${loc(detail.data.to)}` },
              { label: '设备', children: detail.data.robotId || '—' },
              { label: '出库单', children: detail.data.order?.code || '—' },
              { label: '创建 / 开始 / 完成', children: `${dt(detail.data.createdAt)} / ${dt(detail.data.startedAt)} / ${dt(detail.data.finishedAt)}` },
              ...(detail.data.error ? [{ label: '失败原因', children: <Typography.Text type="danger">{detail.data.error}</Typography.Text> }] : []),
              ...(detail.data.note ? [{ label: '备注', children: detail.data.note }] : []),
            ]} />
            <Typography.Title level={5} style={{ marginTop: 16 }}>箱子移动记录</Typography.Title>
            <Timeline items={detail.data.moves.map((m) => ({ children: <span>{dt(m.at)}　{loc(m.from)} → {loc(m.to)}</span> }))} />
            {can('manager') && (
              <Space wrap>
                {detail.data.status === 'pending' && detail.data.type === 'RETRIEVE' && (
                  <Popconfirm title="取消这个出库取箱任务？对应的拣选会退回待分配" onConfirm={() => act(() => api(`/tasks/${cur}/cancel`, { method: 'POST' }), '已取消').then(() => { detail.reload(); list.reload(); })}>
                    <Button danger>取消任务</Button>
                  </Popconfirm>
                )}
                {detail.data.status === 'failed' && <Button onClick={() => act(() => api(`/tasks/${cur}/retry`, { method: 'POST' }), '已重新下发').then(() => { detail.reload(); list.reload(); })}>重试</Button>}
                {detail.data.status === 'pending' && (
                  <Space.Compact>
                    <InputNumber min={1} max={9} value={prio} onChange={(v) => setPrio(v ?? 5)} addonBefore="优先级" style={{ width: 140 }} />
                    <Button onClick={() => act(() => api(`/tasks/${cur}/priority`, { body: { priority: prio } }), '已调整').then(() => detail.reload())}>调整</Button>
                  </Space.Compact>
                )}
              </Space>
            )}
          </>
        )}
      </Drawer>
    </Card>
  );
}
