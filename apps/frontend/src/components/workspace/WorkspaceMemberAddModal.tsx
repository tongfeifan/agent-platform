import { Modal, Form, Input, Select, AutoComplete, message } from 'antd';
import { useState } from 'react';
import { useWorkspaceMembers } from '../../hooks/useWorkspaceMembers';
import {
  getGetUserByUsernameApiManagementUsersByUsernameGetQueryKey,
  useGetUserByUsernameApiManagementUsersByUsernameGet,
} from '../../api/management/users/users';

interface WorkspaceMemberAddModalProps {
  open: boolean;
  workspaceId: number;
  onCancel: () => void;
  onSuccess?: () => void;
}

export const WorkspaceMemberAddModal = ({
  open,
  workspaceId,
  onCancel,
  onSuccess,
}: WorkspaceMemberAddModalProps) => {
  const [form] = Form.useForm();
  const { addMember, isAdding } = useWorkspaceMembers(workspaceId);
  const [username, setUsername] = useState('');
  const [userFound, setUserFound] = useState(false);
  const [userId, setUserId] = useState<number | null>(null);

  const {
    data: user,
    isLoading: isSearching,
    refetch: searchUser,
  } = useGetUserByUsernameApiManagementUsersByUsernameGet(
    { username },
    {
      query: {
        queryKey: getGetUserByUsernameApiManagementUsersByUsernameGetQueryKey({ username }),
        enabled: false,
      },
    }
  );

  const handleSearch = async (value: string) => {
    if (!value.trim()) {
      setUserFound(false);
      setUserId(null);
      form.setFieldsValue({ user_id: undefined });
      return;
    }

    setUsername(value);
    try {
      const result = await searchUser();
      if (result.data) {
        setUserFound(true);
        setUserId(result.data.id);
        form.setFieldsValue({ user_id: result.data.id });
      } else {
        setUserFound(false);
        setUserId(null);
        form.setFieldsValue({ user_id: undefined });
      }
    } catch (error) {
      setUserFound(false);
      setUserId(null);
      form.setFieldsValue({ user_id: undefined });
    }
  };

  const handleSubmit = async () => {
    try {
      const values = await form.validateFields();
      if (!userId) {
        message.error('请先搜索并选择用户');
        return;
      }

      await addMember({
        user_id: userId,
        role: values.role,
      });

      form.resetFields();
      setUsername('');
      setUserFound(false);
      setUserId(null);
      onSuccess?.();
      onCancel();
    } catch (error) {
      if (error && typeof error === 'object' && 'errorFields' in error) {
        return;
      }
      // Error handled by hook
    }
  };

  const handleCancel = () => {
    form.resetFields();
    setUsername('');
    setUserFound(false);
    setUserId(null);
    onCancel();
  };

  return (
    <Modal
      title="添加成员"
      open={open}
      onOk={handleSubmit}
      onCancel={handleCancel}
      confirmLoading={isAdding}
      okText="添加"
      cancelText="取消"
    >
      <Form form={form} layout="vertical">
        <Form.Item
          label="用户名"
          name="username"
          rules={[{ required: true, message: '请输入用户名' }]}
        >
          <AutoComplete
            placeholder="输入用户名搜索"
            onSearch={handleSearch}
            onSelect={(value) => {
              setUsername(value);
              handleSearch(value);
            }}
            notFoundContent={isSearching ? '搜索中...' : null}
            options={
              userFound && user
                ? [
                    {
                      value: user.username,
                      label: (
                        <div>
                          <div>{user.username}</div>
                          <div style={{ fontSize: '12px', color: '#8c8c8c' }}>
                            {user.email}
                          </div>
                        </div>
                      ),
                    },
                  ]
                : []
            }
          />
        </Form.Item>

        <Form.Item
          label="角色"
          name="role"
          rules={[{ required: true, message: '请选择角色' }]}
          initialValue="viewer"
        >
          <Select>
            <Select.Option value="viewer">VIEWER - 查看权限</Select.Option>
            <Select.Option value="developer">
              DEVELOPER - 编辑权限
            </Select.Option>
            <Select.Option value="owner">OWNER - 完全权限</Select.Option>
          </Select>
        </Form.Item>

        <Form.Item name="user_id" hidden>
          <Input />
        </Form.Item>
      </Form>
    </Modal>
  );
};

