import { useState } from 'react';
import { Form, Input, Modal } from 'antd';
import { useAuth } from '../lib/auth';
import { msg } from '../lib/notify';
import { PASSWORD_HINT, passwordRules } from '../lib/password';

/** 右上角用户菜单里的「修改密码」 */
export default function ChangePassword({ open, onClose }: { open: boolean; onClose: () => void }) {
  const { user, changePassword } = useAuth();
  const [form] = Form.useForm();
  const [busy, setBusy] = useState(false);
  const close = () => { form.resetFields(); onClose(); };
  const submit = async () => {
    const v = await form.validateFields();
    setBusy(true);
    try {
      await changePassword(v.oldPassword, v.newPassword);
      msg.success('密码已修改；在其他电脑或浏览器上的登录需要重新登录');
      close();
    } catch (e: any) { msg.error(e.message); } finally { setBusy(false); }
  };
  return (
    <Modal open={open} title="修改密码" onCancel={close} onOk={submit} okText="修改" confirmLoading={busy} width={420}>
      <Form form={form} layout="vertical" requiredMark={false} onFinish={submit}>
        {/* 给浏览器的密码管理器对应账号用，不显示 */}
        <input type="text" name="username" autoComplete="username" value={user?.username ?? ''} readOnly hidden />
        <Form.Item name="oldPassword" label="旧密码" rules={[{ required: true, message: '请输入旧密码' }]}>
          <Input.Password autoComplete="current-password" autoFocus />
        </Form.Item>
        <Form.Item name="newPassword" label="新密码" extra={PASSWORD_HINT} rules={passwordRules(() => user?.username ?? '')}>
          <Input.Password autoComplete="new-password" />
        </Form.Item>
        <Form.Item name="confirm" label="再输一次新密码" dependencies={['newPassword']} rules={[
          { required: true, message: '请再输一次新密码' },
          ({ getFieldValue }) => ({ validator: (_, v) => (!v || v === getFieldValue('newPassword') ? Promise.resolve() : Promise.reject(new Error('两次输入的新密码不一样'))) }),
        ]}>
          <Input.Password autoComplete="new-password" />
        </Form.Item>
        <button type="submit" hidden />
      </Form>
    </Modal>
  );
}
