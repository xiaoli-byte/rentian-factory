import { useState } from 'react';
import { Alert, Button, Card, Col, Descriptions, Empty, InputNumber, Row, Segmented, Space, Tag, Typography } from 'antd';
import { api } from '../lib/api';
import { useAuth } from '../lib/auth';
import { act, useApi, useRtReload } from '../lib/hooks';
import { d, TOTE_STATE } from '../lib/format';

interface Shelf { pos: number; leaving: boolean; tote: { code: string; qty: number; state: string; batch: string | null; machine: string | null; producedAt: string | null }; sku: { code: string; name: string; unitsPerTote: number } | null; picks: Array<{ id: number; qty: number; orderCode: string; customer: string }> }
interface Station { id: number; name: string; mode: string; open: boolean; incoming: number; shelf: Array<Shelf | null> }

function ShelfCard({ st, s, onDone }: { st: Station; s: Shelf; onDone: () => void }) {
  const { can } = useAuth();
  const plan = s.picks.reduce((a, p) => a + p.qty, 0);
  const [qty, setQty] = useState<number | null>(null);
  const manual = st.mode === 'manual';
  return (
    <Card size="small" type="inner" title={<span>货架位 {s.pos + 1} · <span className="mono">{s.tote.code}</span></span>} extra={s.leaving ? <Tag color="processing">已确认，等机器人取走</Tag> : <Tag color="warning">待拣选</Tag>}>
      <Descriptions size="small" column={1} items={[
        { label: '物料', children: s.sku ? `${s.sku.name}（${s.sku.code}）` : '空箱' },
        { label: '箱内数量', children: `${s.tote.qty} 件（${TOTE_STATE[s.tote.state] ?? s.tote.state}）` },
        { label: '批次 / 机台 / 生产日期', children: `${s.tote.batch ?? '—'} / ${s.tote.machine ?? '—'} / ${d(s.tote.producedAt)}` },
      ]} />
      {s.picks.length > 0 ? (
        <Alert style={{ margin: '8px 0' }} type="info" showIcon message={<span>拣 <b style={{ fontSize: 18 }}>{plan}</b> 件，装进 {s.picks.map((p) => `${p.orderCode}（${p.customer || '—'}）`).join('、')}，{s.tote.qty - plan > 0 ? `剩余 ${s.tote.qty - plan} 件回库` : '拣完是空箱，送回空箱回流架'}</span>} />
      ) : !s.leaving && <Alert style={{ margin: '8px 0' }} type="warning" showIcon message="这个箱子没有拣选任务，确认后直接回库" />}
      {!s.leaving && manual && can('operator', 'manager') && (
        <Space>
          <InputNumber min={0} max={s.tote.qty} placeholder={`实拣数量（默认 ${plan}）`} value={qty} onChange={setQty} style={{ width: 180 }} />
          <Button type="primary" onClick={() => act(() => api(`/stations/${st.id}/confirm`, { body: { toteCode: s.tote.code, qty: qty ?? undefined } }), '已确认，箱子回库').then(onDone)}>确认拣选完成</Button>
        </Space>
      )}
      {!s.leaving && !manual && <Typography.Text type="secondary">自动模式：仿真操作员 8 秒后确认。切换到人工模式后可以在这里确认。</Typography.Text>}
    </Card>
  );
}

export default function Stations() {
  const { can } = useAuth();
  const list = useApi<Station[]>('/stations');
  useRtReload(['station', 'task'], list.reload, 1500);
  return (
    <Row gutter={[12, 12]}>
      {(list.data ?? []).map((st) => (
        <Col key={st.id} xs={24} xl={8}>
          <Card size="small" title={st.name} extra={
            <Space>
              <Typography.Text type="secondary" style={{ fontSize: 12 }}>在途 {st.incoming} 箱</Typography.Text>
              <Segmented size="small" value={st.mode} disabled={!can('manager')} options={[{ value: 'auto', label: '自动（仿真）' }, { value: 'manual', label: '人工' }]}
                onChange={(m) => act(() => api(`/stations/${st.id}/mode`, { body: { mode: m } }), '已切换').then(list.reload)} />
            </Space>
          }>
            <Space direction="vertical" style={{ width: '100%' }}>
              {st.shelf.every((x) => !x) && <Empty image={Empty.PRESENTED_IMAGE_SIMPLE} description="工作站上没有箱子" />}
              {st.shelf.map((s) => s && <ShelfCard key={s.tote.code} st={st} s={s} onDone={list.reload} />)}
            </Space>
          </Card>
        </Col>
      ))}
    </Row>
  );
}
