import { useState } from 'react';
import { Card, Descriptions, Drawer, Input, Select, Space, Table, Tabs, Tag, Timeline, Typography } from 'antd';
import { useApi } from '../lib/hooks';
import { TASK_TYPE, TOTE_STATE, d, dt, loc, n, toteLoc } from '../lib/format';

interface Tote { code: string; state: string; skuCode: string | null; qty: number; batch: string | null; machine: string | null; producedAt: string | null; locType: string; locRef: string | null; updatedAt: string }

function ToteDrawer({ code, onClose }: { code: string | null; onClose: () => void }) {
  const t = useApi<Tote & { moves: Array<{ id: number; at: string; from: string; to: string; taskCode: string | null }>; tasks: Array<{ code: string; type: string; status: string; createdAt: string }> }>(code ? `/totes/${code}` : null);
  return (
    <Drawer open={!!code} onClose={onClose} width={560} title={<span>周转箱 <span className="mono">{code}</span></span>}>
      {t.data && (
        <>
          <Descriptions size="small" column={1} bordered items={[
            { label: '状态', children: TOTE_STATE[t.data.state] ?? t.data.state },
            { label: '当前位置', children: toteLoc(t.data) },
            { label: '物料 / 数量', children: t.data.skuCode ? `${t.data.skuCode} · ${t.data.qty} 件` : '—' },
            { label: '批次', children: t.data.batch || '—' },
            { label: '生产机台', children: t.data.machine || '—' },
            { label: '生产时间', children: dt(t.data.producedAt) },
          ]} />
          <Typography.Title level={5} style={{ marginTop: 16 }}>移动记录（追溯）</Typography.Title>
          <Timeline items={t.data.moves.map((m) => ({ children: <span>{dt(m.at)}　{loc(m.from)} → {loc(m.to)}{m.taskCode && <Typography.Text type="secondary" className="mono">　{m.taskCode}</Typography.Text>}</span> }))} />
          <Typography.Title level={5}>相关任务</Typography.Title>
          {t.data.tasks.map((x) => <div key={x.code} className="mono" style={{ fontSize: 12 }}>{x.code}　{TASK_TYPE[x.type]}　{x.status}　{dt(x.createdAt)}</div>)}
        </>
      )}
    </Drawer>
  );
}

export default function Inventory() {
  const sum = useApi<Array<{ code: string; name: string; spec: string; unitsPerTote: number; isExample: boolean; totes: number; partialTotes: number; qty: number; oldest: string | null }>>('/inventory/summary');
  const [q, setQ] = useState<Record<string, any>>({ page: 1, pageSize: 20, locType: 'slot' });
  const totes = useApi<{ total: number; rows: Tote[] }>('/totes', q);
  const [cur, setCur] = useState<string | null>(null);
  return (
    <Card size="small">
      <Tabs items={[
        {
          key: 'sku', label: '按物料汇总', children: (
            <Table size="small" rowKey="code" loading={sum.loading} dataSource={sum.data ?? []} pagination={false} columns={[
              { title: '物料编码', dataIndex: 'code', render: (v: string, r) => <><span className="mono">{v}</span>{r.isExample && <Tag style={{ marginInlineStart: 6 }}>示例</Tag>}</> },
              { title: '名称', dataIndex: 'name' }, { title: '规格', dataIndex: 'spec' },
              { title: '每箱件数', dataIndex: 'unitsPerTote' },
              { title: '在库箱数', dataIndex: 'totes', render: n, sorter: (a, b) => a.totes - b.totes },
              { title: '其中余箱', dataIndex: 'partialTotes', render: n },
              { title: '在库件数', dataIndex: 'qty', render: n, sorter: (a, b) => a.qty - b.qty },
              { title: '最早生产日期', dataIndex: 'oldest', render: d },
              { title: '', render: (_: unknown, r) => <a onClick={() => setQ({ ...q, sku: r.code, page: 1 })}>看箱子</a> },
            ]} />
          ),
        },
        {
          key: 'tote', label: '周转箱查询与追溯', children: (
            <>
              <Space wrap style={{ marginBottom: 12 }}>
                <Input.Search placeholder="箱号" allowClear style={{ width: 160 }} onSearch={(v) => setQ({ ...q, q: v, page: 1 })} />
                <Input.Search placeholder="批次（如 W01-20261020）" allowClear style={{ width: 220 }} onSearch={(v) => setQ({ ...q, batch: v, page: 1 })} />
                <Select placeholder="物料" allowClear value={q.sku} style={{ width: 200 }} options={(sum.data ?? []).map((s) => ({ value: s.code, label: `${s.code} ${s.name}` }))} onChange={(v) => setQ({ ...q, sku: v, page: 1 })} />
                <Select placeholder="位置" allowClear value={q.locType} style={{ width: 140 }} onChange={(v) => setQ({ ...q, locType: v, page: 1 })}
                  options={[['slot', '货架'], ['cell', '注塑单元'], ['amr', 'AMR'], ['acr', '仓储机器人'], ['conveyor', '入库输送线'], ['station', '工作站'], ['stand', '空箱回流架']].map(([value, label]) => ({ value, label }))} />
                <Select placeholder="状态" allowClear style={{ width: 120 }} options={Object.entries(TOTE_STATE).map(([value, label]) => ({ value, label }))} onChange={(v) => setQ({ ...q, state: v, page: 1 })} />
              </Space>
              <Table size="small" rowKey="code" loading={totes.loading} dataSource={totes.data?.rows} scroll={{ x: 900 }}
                pagination={{ current: q.page, pageSize: q.pageSize, total: totes.data?.total, showTotal: (t) => `共 ${n(t)} 个`, onChange: (page, pageSize) => setQ({ ...q, page, pageSize }) }}
                columns={[
                  { title: '箱号', dataIndex: 'code', render: (v: string) => <a className="mono" onClick={() => setCur(v)}>{v}</a> },
                  { title: '状态', dataIndex: 'state', render: (v: string) => TOTE_STATE[v] ?? v },
                  { title: '物料', dataIndex: 'skuCode', render: (v: string) => v || '—' },
                  { title: '数量', dataIndex: 'qty' },
                  { title: '批次', dataIndex: 'batch', render: (v: string) => v || '—' },
                  { title: '生产日期', dataIndex: 'producedAt', render: d },
                  { title: '位置', render: (_: unknown, r: Tote) => toteLoc(r) },
                ]} />
            </>
          ),
        },
      ]} />
      <ToteDrawer code={cur} onClose={() => setCur(null)} />
    </Card>
  );
}
