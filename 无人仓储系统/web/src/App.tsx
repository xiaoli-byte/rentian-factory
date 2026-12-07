import { useEffect, useState } from 'react';
import { App as AntApp, ConfigProvider, Spin } from 'antd';
import { setMessage } from './lib/notify';
import zhCN from 'antd/locale/zh_CN';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { AuthProvider, useAuth } from './lib/auth';
import { antTheme } from './lib/theme';
import AppLayout from './AppLayout';
import Login from './pages/Login';
import Overview from './pages/Overview';
import Tasks from './pages/Tasks';
import Inventory from './pages/Inventory';
import Slots from './pages/Slots';
import Orders from './pages/Orders';
import Stations from './pages/Stations';
import Devices from './pages/Devices';
import Alarms from './pages/Alarms';
import Audit from './pages/Audit';
import System from './pages/System';
import Users from './pages/Users';

function readDark() {
  try { const v = localStorage.getItem('wms.theme'); if (v) return v === 'dark'; } catch { /* 忽略 */ }
  return window.matchMedia?.('(prefers-color-scheme: dark)').matches ?? false;
}

function MessageBridge() { const { message } = AntApp.useApp(); setMessage(message); return null; }

function Routed({ dark, setDark }: { dark: boolean; setDark: (v: boolean) => void }) {
  const { user, loading } = useAuth();
  if (loading) return <div style={{ height: '100vh', display: 'grid', placeItems: 'center' }}><Spin /></div>;
  if (!user) return <Login />;
  return (
    <Routes>
      <Route element={<AppLayout dark={dark} setDark={setDark} />}>
        <Route index element={<Overview dark={dark} />} />
        <Route path="tasks" element={<Tasks />} />
        <Route path="inventory" element={<Inventory />} />
        <Route path="slots" element={<Slots />} />
        <Route path="orders" element={<Orders />} />
        <Route path="stations" element={<Stations />} />
        <Route path="devices" element={<Devices />} />
        <Route path="alarms" element={<Alarms />} />
        <Route path="audit" element={<Audit />} />
        <Route path="system" element={<System />} />
        {user.role === 'admin' && <Route path="system/users" element={<Users />} />}
        <Route path="*" element={<Navigate to="/" replace />} />
      </Route>
    </Routes>
  );
}

export default function App() {
  const [dark, setDarkState] = useState(readDark);
  const setDark = (v: boolean) => { setDarkState(v); try { localStorage.setItem('wms.theme', v ? 'dark' : 'light'); } catch { /* 忽略 */ } };
  useEffect(() => { document.documentElement.style.colorScheme = dark ? 'dark' : 'light'; }, [dark]);
  return (
    <ConfigProvider locale={zhCN} theme={antTheme(dark)}>
      <AntApp>
        <MessageBridge />
        <AuthProvider>
          <BrowserRouter future={{ v7_startTransition: true, v7_relativeSplatPath: true }}>
            <Routed dark={dark} setDark={setDark} />
          </BrowserRouter>
        </AuthProvider>
      </AntApp>
    </ConfigProvider>
  );
}
