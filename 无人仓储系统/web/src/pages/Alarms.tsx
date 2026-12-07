import { useState } from 'react';
import { Badge, Button, Card, Segmented, Table } from 'antd';
import { api } from '../lib/api';
import { act, useApi, useRtReload } from '../lib/hooks';
import { dt } from '../lib/format';

interface Alarm { id: number; at: string; level: string; source: string; message: string; acked: boolean; ackedBy: string | null; ackedAt: string | null }
const LV: Record<string, { s: any; t: string }> = { error: { s: 'error', t: '严重' }, warn: { s: 'warning', t: '警告' }, info: { s: 'default', t: '提示' } };

export default function Alarms() {
  const [q, setQ] = useState<Record<string, any>>({ acked: '0', page: 1, pageSize: 20 });
  const list = useApi<{ total: number; rows: Alarm[] }>('/alarms', q);
  useRtReload(['alarm'], list.reload);
  return (
    <Card size="small" title={<Segmented value={q.acked} onChange={(v) => setQ({ ...q, acked: v, page: 1 })} options={[{ value: '0', label: '未处理' }, { value: '1', label: '已确认' }, { value: '', label: '全部' }]} />}>
      <Table size="small" rowKey="id" loading={list.loading} dataSource={list.data?.rows}
        pagination={{ current: q.page, pageSize: q.pageSize, total: list.data?.total, onChange: (page, pageSize) => setQ({ ...q, page, pageSize }) }}
        columns={[
          { title: '时间', dataIndex: 'at', render: dt, width: 140 },
          { title: '级别', dataIndex: 'level', width: 80, render: (v: string) => <Badge status={LV[v]?.s} text={LV[v]?.t ?? v} /> },
          { title: '来源', dataIndex: 'source', width: 110 },
          { title: '内容', dataIndex: 'message' },
          { title: '处理', width: 200, render: (_: unknown, a: Alarm) => (a.acked ? `${a.ackedBy} · ${dt(a.ackedAt)}` : <Button size="small" onClick={() => act(() => api(`/alarms/${a.id}/ack`, { method: 'POST' }), '已确认').then(list.reload)}>确认</Button>) },
        ]} />
    </Card>
  );
}
