import { useState } from 'react';
import { Badge, Button, Card, Descriptions, Drawer, Form, Input, InputNumber, Modal, Popconfirm, Progress, Select, Space, Switch, Table, Tag } from 'antd';
import { MinusCircleOutlined, PlusOutlined } from '@ant-design/icons';
import { api } from '../lib/api';
import { useAuth } from '../lib/auth';
import { act, useApi, useRtReload } from '../lib/hooks';
import { ORDER_STATUS, dt } from '../lib/format';

interface Line { id: number; skuCode: string; qty: number; allocatedQty: number; pickedQty: number; picks?: Array<{ id: number; toteCode: string; qty: number; pickedQty: number; status: string; stationId: number | null; taskCode: string | null }> }
interface Order { id: number; code: string; customer: string; status: string; createdBy: string; simulated: boolean; createdAt: string; finishedAt: string | null; lines: Line[] }

const PICK: Record<string, string> = { planned: '已分配，待取箱', at_station: '在工作站', done: '已拣', cancelled: '已取消' };

export default function Orders() {
  const { can } = useAuth();
  const [q, setQ] = useState<Record<string, any>>({ page: 1, pageSize: 20, simulated: '0' });
  const list = useApi<{ total: number; rows: Order[] }>('/orders', q);
  useRtReload(['order', 'task'], list.reload, 3000);
  const skus = useApi<Array<{ code: string; name: string; unitsPerTote: number }>>('/skus');
  const [cur, setCur] = useState<number | null>(null);
  const detail = useApi<Order>(cur ? `/orders/${cur}` : null);
  const [open, setOpen] = useState(false);
  const [form] = Form.useForm();
  const skuName = (c: string) => skus.data?.find((s) => s.code === c)?.name ?? c;

  const progress = (o: Order) => { const need = o.lines.reduce((a, l) => a + l.qty, 0), done = o.lines.reduce((a, l) => a + l.pickedQty, 0); return need ? Math.round((done / need) * 100) : 0; };
  const cols = [
    { title: '出库单号', dataIndex: 'code', render: (v: string, o: Order) => <a className="mono" onClick={() => setCur(o.id)}>{v}</a> },
    { title: '客户', dataIndex: 'customer', render: (v: string, o: Order) => <>{v || '—'}{o.simulated && <Tag style={{ marginInlineStart: 6 }}>仿真</Tag>}</> },
    { title: '物料', render: (_: unknown, o: Order) => o.lines.map((l) => `${skuName(l.skuCode)} × ${l.qty}`).join('；') },
    { title: '状态', dataIndex: 'status', render: (v: string) => <Badge status={ORDER_STATUS[v]?.color as any} text={ORDER_STATUS[v]?.text} /> },
    { title: '拣选进度', width: 140, render: (_: unknown, o: Order) => <Progress percent={progress(o)} size="small" /> },
    { title: '创建人', dataIndex: 'createdBy' },
    { title: '创建时间', dataIndex: 'createdAt', render: dt },
  ];

  const submit = async () => {
    const v = await form.validateFields();
    const ok = await act(() => api('/orders', { body: { customer: v.customer, lines: v.lines } }), '出库单已创建，系统已按先进先出分配箱子');
    if (ok) { setOpen(false); form.resetFields(); list.reload(); }
  };

  return (
    <Card size="small">
      <Space wrap style={{ marginBottom: 12 }}>
        {can('manager') && <Button type="primary" icon={<PlusOutlined />} onClick={() => setOpen(true)}>新建出库单</Button>}
        <Input.Search placeholder="单号 / 客户" allowClear style={{ width: 200 }} onSearch={(v) => setQ({ ...q, q: v, page: 1 })} />
        <Select placeholder="状态" allowClear style={{ width: 120 }} options={Object.entries(ORDER_STATUS).map(([value, s]) => ({ value, label: s.text }))} onChange={(v) => setQ({ ...q, status: v, page: 1 })} />
        <span>显示仿真订单 <Switch size="small" checked={q.simulated !== '0'} onChange={(c) => setQ({ ...q, simulated: c ? undefined : '0', page: 1 })} /></span>
      </Space>
      <Table rowKey="id" size="small" loading={list.loading} dataSource={list.data?.rows} columns={cols as any}
        pagination={{ current: q.page, pageSize: q.pageSize, total: list.data?.total, showTotal: (t) => `共 ${t} 张`, onChange: (page, pageSize) => setQ({ ...q, page, pageSize }) }} />

      <Modal open={open} title="新建出库单" onCancel={() => setOpen(false)} onOk={submit} okText="创建并分配" width={560}>
        <Form form={form} layout="vertical" initialValues={{ lines: [{}] }}>
          <Form.Item name="customer" label="客户 / 用途"><Input placeholder="例如：某客户订单号、生产领料" /></Form.Item>
          <Form.List name="lines">
            {(fields, { add, remove }) => (
              <>
                {fields.map((f) => (
                  <Space key={f.key} align="baseline">
                    <Form.Item name={[f.name, 'skuCode']} rules={[{ required: true, message: '选物料' }]}>
                      <Select showSearch placeholder="物料" style={{ width: 260 }} optionFilterProp="label" options={(skus.data ?? []).map((s) => ({ value: s.code, label: `${s.code} ${s.name}（每箱 ${s.unitsPerTote}）` }))} />
                    </Form.Item>
                    <Form.Item name={[f.name, 'qty']} rules={[{ required: true, message: '填数量' }]}><InputNumber min={1} placeholder="数量（件）" style={{ width: 140 }} /></Form.Item>
                    {fields.length > 1 && <MinusCircleOutlined onClick={() => remove(f.name)} />}
                  </Space>
                ))}
                <Button type="dashed" onClick={() => add()} icon={<PlusOutlined />}>加一行</Button>
              </>
            )}
          </Form.List>
        </Form>
      </Modal>

      <Drawer open={!!cur} onClose={() => setCur(null)} width={640} title={detail.data?.code}>
        {detail.data && (
          <>
            <Descriptions size="small" column={2} bordered items={[
              { label: '客户', children: detail.data.customer || '—' }, { label: '状态', children: ORDER_STATUS[detail.data.status]?.text },
              { label: '创建', children: `${detail.data.createdBy} · ${dt(detail.data.createdAt)}` }, { label: '完成', children: dt(detail.data.finishedAt) },
            ]} />
            {detail.data.lines.map((l) => (
              <Card key={l.id} size="small" style={{ marginTop: 12 }} title={`${skuName(l.skuCode)}（${l.skuCode}）`} extra={`需 ${l.qty} · 已分配 ${l.allocatedQty} · 已拣 ${l.pickedQty}`}>
                <Table size="small" rowKey="id" pagination={false} dataSource={l.picks} columns={[
                  { title: '周转箱', dataIndex: 'toteCode', render: (v: string) => <span className="mono">{v}</span> },
                  { title: '计划', dataIndex: 'qty' }, { title: '已拣', dataIndex: 'pickedQty' },
                  { title: '状态', dataIndex: 'status', render: (v: string) => PICK[v] ?? v },
                  { title: '工作站', dataIndex: 'stationId', render: (v: number) => (v ? `工作站 ${v}` : '—') },
                  { title: '任务', dataIndex: 'taskCode', render: (v: string) => <span className="mono">{v}</span> },
                ]} />
              </Card>
            ))}
            {can('manager') && !['done', 'cancelled'].includes(detail.data.status) && (
              <Popconfirm title="取消这张出库单？还没出发的取箱任务会取消，已在路上的箱子到工作站后回库" onConfirm={() => act(() => api(`/orders/${cur}/cancel`, { method: 'POST' }), '已取消').then(() => { detail.reload(); list.reload(); })}>
                <Button danger style={{ marginTop: 16 }}>取消出库单</Button>
              </Popconfirm>
            )}
          </>
        )}
      </Drawer>
    </Card>
  );
}
