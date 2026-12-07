import { useState } from 'react';
import { Badge, Button, Card, Form, Input, Modal, Popconfirm, Select, Space, Table, Tag, Tooltip, Typography } from 'antd';
import { CopyOutlined, PlusOutlined } from '@ant-design/icons';
import { api } from '../lib/api';
import { useAuth } from '../lib/auth';
import { act, useApi } from '../lib/hooks';
import { msg } from '../lib/notify';
import { PASSWORD_HINT, genPassword, passwordRules } from '../lib/password';
import { ROLE, d, dt } from '../lib/format';

type Role = 'admin' | 'manager' | 'operator';
interface UserRow { id: number; username: string; displayName: string; role: Role; active: boolean; lastLoginAt: string | null; passwordChangedAt: string | null; createdAt: string }

const ROLE_OPTIONS = (['operator', 'manager', 'admin'] as const).map((r) => ({ value: r, label: ROLE[r] }));
const ROLE_NOTE: Record<Role, string> = {
  operator: '查看，在工作站确认拣选',
  manager: '出库单、任务、箱位锁定、设备暂停、工作站模式、看操作记录',
  admin: '全部，包括用户管理、仿真设置、产线接口',
};

/** 密码输入框，带「随机生成」和「复制」；在 Form.Item 里用 */
function PasswordInput({ id, value, onChange }: { id?: string; value?: string; onChange?: (v: string) => void }) {
  const [visible, setVisible] = useState(false);
  const copy = () => { if (value) navigator.clipboard?.writeText(value).then(() => msg.success('已复制'), () => msg.error('复制失败，请手动选中复制')); };
  return (
    <Space.Compact style={{ width: '100%' }}>
      <Input.Password id={id} value={value} onChange={(e) => onChange?.(e.target.value)} autoComplete="new-password" visibilityToggle={{ visible, onVisibleChange: setVisible }} />
      <Button onClick={() => { onChange?.(genPassword()); setVisible(true); }}>随机生成</Button>
      <Tooltip title="复制"><Button icon={<CopyOutlined />} disabled={!value} onClick={copy} /></Tooltip>
    </Space.Compact>
  );
}

export default function Users() {
  const { user } = useAuth();
  const list = useApi<UserRow[]>('/users');
  const [kw, setKw] = useState('');
  const [role, setRole] = useState<Role | ''>('');
  const [status, setStatus] = useState<'' | 'active' | 'disabled'>('');
  const [editing, setEditing] = useState<UserRow | 'new' | null>(null);
  const [resetting, setResetting] = useState<UserRow | null>(null);
  const [form] = Form.useForm();
  const [pwForm] = Form.useForm();

  const rows = (list.data ?? []).filter((u) =>
    (!kw || u.username.includes(kw.toLowerCase()) || u.displayName.includes(kw)) && (!role || u.role === role) && (!status || u.active === (status === 'active')));

  const openEdit = (u: UserRow | 'new') => {
    setEditing(u);
    form.setFieldsValue(u === 'new' ? { username: '', displayName: '', role: 'operator', password: '' } : { username: u.username, displayName: u.displayName, role: u.role });
  };
  const saveUser = async () => {
    const v = await form.validateFields();
    const ok = editing === 'new'
      ? await act(() => api('/users', { body: v }), `已新建 ${v.username.toLowerCase()}，请把初始密码告诉本人，首次登录后在右上角「修改密码」`)
      : await act(() => api(`/users/${(editing as UserRow).id}`, { body: { displayName: v.displayName, role: v.role } }), '已保存');
    if (ok) { setEditing(null); list.reload(); }
  };
  const openReset = (u: UserRow) => { setResetting(u); pwForm.setFieldsValue({ password: '' }); };
  const savePassword = async () => {
    const v = await pwForm.validateFields();
    const ok = await act(() => api(`/users/${resetting!.id}/reset-password`, { body: { password: v.password } }), '密码已重置，请把新密码告诉本人');
    if (ok) { setResetting(null); list.reload(); }
  };
  const setActive = (u: UserRow, active: boolean) =>
    act(() => api(`/users/${u.id}/${active ? 'enable' : 'disable'}`, { method: 'POST' }), active ? '已启用' : '已停用').then(list.reload);

  const editRow = editing && editing !== 'new' ? editing : null;
  const self = (u: UserRow) => u.id === user?.sub;

  return (
    <Card size="small" title={
      <Space wrap>
        <Input.Search placeholder="账号或姓名" allowClear style={{ width: 180 }} onSearch={setKw} onChange={(e) => !e.target.value && setKw('')} />
        <Select style={{ width: 140 }} value={role} onChange={setRole} options={[{ value: '', label: '全部角色' }, ...ROLE_OPTIONS]} />
        <Select style={{ width: 110 }} value={status} onChange={setStatus} options={[{ value: '', label: '全部状态' }, { value: 'active', label: '正常' }, { value: 'disabled', label: '已停用' }]} />
        <Typography.Text type="secondary" style={{ fontSize: 12, fontWeight: 400 }}>账号不能删除，不用的账号停用即可，操作记录仍能对上人</Typography.Text>
      </Space>
    } extra={<Button type="primary" icon={<PlusOutlined />} onClick={() => openEdit('new')}>新建用户</Button>}>
      <Table size="small" rowKey="id" loading={list.loading} dataSource={rows} pagination={false}
        columns={[
          { title: '账号', dataIndex: 'username', render: (v: string, u: UserRow) => <><span className="mono">{v}</span>{self(u) && <Tag style={{ marginInlineStart: 6 }}>我</Tag>}</> },
          { title: '姓名', dataIndex: 'displayName' },
          { title: '角色', dataIndex: 'role', render: (v: Role) => <Tooltip title={ROLE_NOTE[v]}>{ROLE[v]}</Tooltip> },
          { title: '状态', dataIndex: 'active', render: (v: boolean) => <Badge status={v ? 'success' : 'default'} text={v ? '正常' : '已停用'} /> },
          {
            title: '密码', dataIndex: 'passwordChangedAt',
            render: (v: string | null) => v
              ? <span>本人已修改 <Typography.Text type="secondary">{dt(v)}</Typography.Text></span>
              : <Tooltip title="还在用初始密码或管理员重置的密码"><Typography.Text type="warning">本人未修改</Typography.Text></Tooltip>,
          },
          { title: '最近登录', dataIndex: 'lastLoginAt', render: dt },
          { title: '新建时间', dataIndex: 'createdAt', render: d },
          {
            title: '操作', width: 210, render: (_: unknown, u: UserRow) => (
              <Space size={4}>
                <Button size="small" type="link" onClick={() => openEdit(u)}>编辑</Button>
                <Tooltip title={self(u) ? '改自己的密码请用右上角的「修改密码」' : ''}>
                  <Button size="small" type="link" disabled={self(u)} onClick={() => openReset(u)}>重置密码</Button>
                </Tooltip>
                {u.active
                  ? (
                    <Tooltip title={self(u) ? '不能停用自己的账号' : ''}>
                      <Popconfirm title={`停用 ${u.displayName}（${u.username}）？`} description="停用后不能登录，已登录的页面马上退出" okText="停用" okButtonProps={{ danger: true }} disabled={self(u)} onConfirm={() => setActive(u, false)}>
                        <Button size="small" type="link" danger disabled={self(u)}>停用</Button>
                      </Popconfirm>
                    </Tooltip>
                  )
                  : <Button size="small" type="link" onClick={() => setActive(u, true)}>启用</Button>}
              </Space>
            ),
          },
        ]} />

      <Modal open={!!editing} title={editRow ? `编辑用户 ${editRow.username}` : '新建用户'} onCancel={() => setEditing(null)} onOk={saveUser} okText={editRow ? '保存' : '新建'} width={460} forceRender>
        <Form form={form} name="user" layout="vertical" requiredMark={false}>
          <Form.Item name="username" label="账号" hidden={!!editRow} extra="登录用，2–32 位小写字母、数字或 . _ -，建好后不能改"
            rules={editRow ? [] : [{ required: true, message: '请输入账号' }, { pattern: /^[A-Za-z0-9][A-Za-z0-9_.-]{1,31}$/, message: '2–32 位字母、数字或 . _ -，以字母或数字开头' }]}>
            <Input autoComplete="off" />
          </Form.Item>
          <Form.Item name="displayName" label="姓名" rules={[{ required: true, whitespace: true, message: '请输入姓名' }, { max: 32, message: '最多 32 个字' }]}>
            <Input autoComplete="off" />
          </Form.Item>
          <Form.Item name="role" label="角色" extra={editRow && self(editRow) ? '不能修改自己的角色' : editRow ? '改角色后对方要重新登录' : undefined}>
            <Select options={ROLE_OPTIONS.map((o) => ({ ...o, label: <span>{o.label}<Typography.Text type="secondary" style={{ fontSize: 12, marginInlineStart: 8 }}>{ROLE_NOTE[o.value]}</Typography.Text></span> }))}
              labelRender={(o) => ROLE[o.value as Role]} disabled={!!editRow && self(editRow)} />
          </Form.Item>
          {!editRow && (
            <Form.Item name="password" label="初始密码" extra={PASSWORD_HINT} dependencies={['username']} rules={passwordRules((f) => f.getFieldValue('username') ?? '')}>
              <PasswordInput />
            </Form.Item>
          )}
        </Form>
      </Modal>

      <Modal open={!!resetting} title={`重置密码：${resetting?.displayName ?? ''}（${resetting?.username ?? ''}）`} onCancel={() => setResetting(null)} onOk={savePassword} okText="重置" width={460} forceRender>
        <Typography.Paragraph type="secondary" style={{ fontSize: 13 }}>重置后对方已登录的页面马上退出。请把新密码当面或私下告诉本人，登录后让其在右上角「修改密码」改成自己的。</Typography.Paragraph>
        <Form form={pwForm} name="reset" layout="vertical" requiredMark={false}>
          <Form.Item name="password" label="新密码" extra={PASSWORD_HINT} rules={passwordRules(() => resetting?.username ?? '')}>
            <PasswordInput />
          </Form.Item>
        </Form>
      </Modal>
    </Card>
  );
}
