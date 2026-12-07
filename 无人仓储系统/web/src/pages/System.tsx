import { Alert, Card, Col, Descriptions, InputNumber, Row, Space, Switch, Typography } from 'antd';
import { api } from '../lib/api';
import { useAuth } from '../lib/auth';
import { act, useApi } from '../lib/hooks';
import { ROLE } from '../lib/format';

export default function System() {
  const { user } = useAuth();
  const info = useApi<{ name: string; version: string; fleet: string; mode: string; sim: { speed: number; autoOrders: boolean } }>('/system/info');
  const admin = user?.role === 'admin';
  const setSim = (b: Record<string, unknown>) => act(() => api('/system/sim', { body: b }), '已保存').then(info.reload);
  return (
    <Row gutter={[12, 12]}>
      <Col xs={24} lg={12}>
        <Card size="small" title="系统信息">
          <Descriptions size="small" column={1} bordered items={[
            { label: '系统', children: `${info.data?.name ?? ''} ${info.data?.version ?? ''}` },
            { label: '设备调度', children: info.data?.fleet === 'sim' ? '内置仿真（还没有接入机器人厂家调度系统）' : info.data?.fleet },
            { label: '当前账号', children: `${user?.displayName}（${ROLE[user?.role ?? '']}）` },
          ]} />
          <Alert style={{ marginTop: 12 }} type="info" showIcon message="仿真模式下哪些是真的" description={
            <ul style={{ margin: 0, paddingInlineStart: 18 }}>
              <li>真的：库位、周转箱、库存、出库单、任务、工作站确认、操作记录、告警，全部写入数据库，可以照常查询和追溯。</li>
              <li>仿真的：机器人和 AMR 的移动、注塑机出模和装箱节拍、自动生成的仿真订单（在出库单里带「仿真」标记）。</li>
              <li>选定机器人厂家后，把设备调度切换到厂家调度系统，仓储管理部分不用改。</li>
            </ul>
          } />
        </Card>
      </Col>
      <Col xs={24} lg={12}>
        <Card size="small" title="仿真设置">
          {!admin && <Typography.Text type="secondary">只有管理员能修改。</Typography.Text>}
          <Space direction="vertical" size={16}>
            <Space>
              <span>仿真倍速</span>
              <InputNumber min={0} max={20} step={1} value={info.data?.sim.speed} disabled={!admin} onChange={(v) => v != null && setSim({ speed: v })} />
              <Typography.Text type="secondary" style={{ fontSize: 12 }}>1 = 实时；调快可以更快看到全天的流程。0 = 暂停仿真</Typography.Text>
            </Space>
            <Space>
              <span>自动生成仿真订单</span>
              <Switch checked={info.data?.sim.autoOrders} disabled={!admin} onChange={(v) => setSim({ autoOrders: v })} />
              <Typography.Text type="secondary" style={{ fontSize: 12 }}>按入库速度和库存高低自动下出库单，让库存保持稳定</Typography.Text>
            </Space>
          </Space>
        </Card>
      </Col>
    </Row>
  );
}
