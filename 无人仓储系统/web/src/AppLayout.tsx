import { useEffect, useState, type ReactNode } from 'react';
import { Badge, Button, Dropdown, Layout, Menu, Space, Tag, Tooltip, Typography, theme, type MenuProps } from 'antd';
import {
  AlertOutlined, AppstoreOutlined, AuditOutlined, BellOutlined, DashboardOutlined, DatabaseOutlined, ExportOutlined, KeyOutlined,
  LogoutOutlined, MoonOutlined, RobotOutlined, SettingOutlined, SunOutlined, UnorderedListOutlined, UserOutlined, InboxOutlined,
} from '@ant-design/icons';
import { Outlet, useLocation, useNavigate } from 'react-router-dom';
import ChangePassword from './components/ChangePassword';
import { api, rt } from './lib/api';
import { useAuth } from './lib/auth';
import { ROLE } from './lib/format';

const { Sider, Header, Content } = Layout;

interface NavItem { key: string; icon?: ReactNode; label: string; children?: NavItem[] }

export default function AppLayout({ dark, setDark }: { dark: boolean; setDark: (v: boolean) => void }) {
  const { user, logout, can } = useAuth();
  const nav = useNavigate();
  const loc = useLocation();
  const { token } = theme.useToken();
  const [collapsed, setCollapsed] = useState(false);
  const [alarms, setAlarms] = useState(0);
  const [info, setInfo] = useState<{ mode: string; sim: { speed: number } } | null>(null);
  const [online, setOnline] = useState(true);
  const [pwOpen, setPwOpen] = useState(false);

  useEffect(() => {
    api('/system/info').then(setInfo).catch(() => undefined);
    const s = rt();
    const k = (d: any) => setAlarms(d.overview?.alarms ?? 0);
    const on = () => setOnline(true), off = () => setOnline(false);
    s.on('kpi', k); s.on('connect', on); s.on('disconnect', off);
    return () => { s.off('kpi', k); s.off('connect', on); s.off('disconnect', off); };
  }, []);

  const items: NavItem[] = [
    { key: '/', icon: <DashboardOutlined />, label: '运行总览' },
    { key: '/tasks', icon: <UnorderedListOutlined />, label: '任务' },
    { key: '/orders', icon: <ExportOutlined />, label: '出库单' },
    { key: '/stations', icon: <InboxOutlined />, label: '工作站' },
    { key: '/inventory', icon: <DatabaseOutlined />, label: '库存与追溯' },
    { key: '/slots', icon: <AppstoreOutlined />, label: '库位' },
    { key: '/devices', icon: <RobotOutlined />, label: '设备与产线' },
    { key: '/alarms', icon: <AlertOutlined />, label: '告警' },
    ...(can('manager') ? [{ key: '/audit', icon: <AuditOutlined />, label: '操作记录' }] : []),
    user?.role === 'admin'
      ? { key: 'sys', icon: <SettingOutlined />, label: '系统', children: [{ key: '/system', label: '系统设置' }, { key: '/system/users', label: '用户' }] }
      : { key: '/system', icon: <SettingOutlined />, label: '系统' },
  ];
  // 当前页：按最长的路径前缀匹配，/system/users 不会误选 /system
  const leaves = items.flatMap((i) => i.children ?? [i]);
  const current = [...leaves].sort((a, b) => b.key.length - a.key.length).find((i) => i.key === '/' ? loc.pathname === '/' : loc.pathname.startsWith(i.key));

  return (
    <Layout style={{ minHeight: '100vh' }}>
      <Sider collapsible collapsed={collapsed} onCollapse={setCollapsed} width={196} breakpoint="lg">
        <div className="brand">
          <img src="/favicon.svg" width={26} height={26} alt="" />
          {!collapsed && <div><b>稔田无人仓储</b><small>凯颜集团 · 28栋仓库 / 26栋注塑</small></div>}
        </div>
        <Menu theme="dark" mode="inline" selectedKeys={[current?.key ?? '/']} defaultOpenKeys={loc.pathname.startsWith('/system') ? ['sys'] : []} items={items as MenuProps['items']} onClick={(e) => nav(e.key)} />
      </Sider>
      <Layout>
        <Header style={{ display: 'flex', alignItems: 'center', gap: 12, borderBottom: `1px solid ${token.colorBorderSecondary}` }}>
          <Typography.Text strong style={{ fontSize: 15 }}>{current?.label ?? ''}</Typography.Text>
          {info && (
            <Tooltip title={info.mode === '仿真' ? '还没有接入真实机器人，设备由内置仿真驱动；库存、任务、操作记录都是真实写库的' : '已接入机器人厂家调度系统'}>
              <Tag color={info.mode === '仿真' ? 'gold' : 'green'} style={{ marginInlineStart: 4 }}>{info.mode}模式{info.mode === '仿真' && info.sim.speed !== 1 ? ` · ${info.sim.speed} 倍速` : ''}</Tag>
            </Tooltip>
          )}
          {!online && <Tag color="error">实时连接已断开，正在重连</Tag>}
          <div style={{ flex: 1 }} />
          <Space size={4}>
            <Tooltip title="告警">
              <Badge count={alarms} size="small" offset={[-4, 4]}>
                <Button type="text" icon={<BellOutlined />} onClick={() => nav('/alarms')} />
              </Badge>
            </Tooltip>
            <Tooltip title={dark ? '浅色' : '深色'}><Button type="text" icon={dark ? <SunOutlined /> : <MoonOutlined />} onClick={() => setDark(!dark)} /></Tooltip>
            <Dropdown menu={{ items: [
              { key: 'pw', icon: <KeyOutlined />, label: '修改密码', onClick: () => setPwOpen(true) },
              { type: 'divider' },
              { key: 'out', icon: <LogoutOutlined />, label: '退出登录', onClick: logout },
            ] }}>
              <Button type="text" icon={<UserOutlined />}>{user?.displayName}<Typography.Text type="secondary" style={{ fontSize: 12 }}>（{ROLE[user?.role ?? '']}）</Typography.Text></Button>
            </Dropdown>
          </Space>
        </Header>
        <Content style={{ padding: 12, minWidth: 0 }}>
          <Outlet />
        </Content>
        <ChangePassword open={pwOpen} onClose={() => setPwOpen(false)} />
      </Layout>
    </Layout>
  );
}
