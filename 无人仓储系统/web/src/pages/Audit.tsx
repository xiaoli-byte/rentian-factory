import { useState } from 'react';
import { Card, Input, Space, Table, Typography } from 'antd';
import { useApi } from '../lib/hooks';
import { dt } from '../lib/format';

export default function Audit() {
  const [q, setQ] = useState<Record<string, any>>({ page: 1, pageSize: 30 });
  const list = useApi<{ total: number; rows: Array<{ id: number; at: string; user: string; action: string; target: string; detail: string }> }>('/audit', q);
  return (
    <Card size="small" title={
      <Space wrap>
        <Input.Search placeholder="操作人" allowClear style={{ width: 160 }} onSearch={(v) => setQ({ ...q, user: v, page: 1 })} />
        <Input.Search placeholder="操作" allowClear style={{ width: 160 }} onSearch={(v) => setQ({ ...q, action: v, page: 1 })} />
        <Typography.Text type="secondary" style={{ fontSize: 12, fontWeight: 400 }}>操作记录只能追加，数据库层面禁止修改和删除</Typography.Text>
      </Space>
    }>
      <Table size="small" rowKey="id" loading={list.loading} dataSource={list.data?.rows}
        pagination={{ current: q.page, pageSize: q.pageSize, total: list.data?.total, showTotal: (t) => `共 ${t} 条`, onChange: (page, pageSize) => setQ({ ...q, page, pageSize }) }}
        columns={[
          { title: '时间', dataIndex: 'at', render: dt, width: 140 },
          { title: '操作人', dataIndex: 'user', width: 130 },
          { title: '操作', dataIndex: 'action', width: 140 },
          { title: '对象', dataIndex: 'target', width: 160, render: (v: string) => <span className="mono">{v}</span> },
          { title: '详情', dataIndex: 'detail', ellipsis: true },
        ]} />
    </Card>
  );
}
