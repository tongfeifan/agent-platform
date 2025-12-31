import {
  Form,
  Input,
  Button,
  Space,
  Card,
  Switch,
  Tooltip,
} from 'antd';
import { PlusOutlined, DeleteOutlined } from '@ant-design/icons';
import type { FormInstance } from 'antd';
import type { AgentConfigInput } from '../../api/management/types';
import { ZoomMarkdownEditor } from '../common/ZoomMarkdownEditor';

interface AgentConfigFormProps {
  form: FormInstance;
  initialValues?: AgentConfigInput;
  onValuesChange?: (changedValues: unknown, allValues: unknown) => void;
}

export const AgentConfigForm = ({
  form,
  initialValues,
  onValuesChange,
}: AgentConfigFormProps) => {
  return (
    <Form
      form={form}
      layout="vertical"
      initialValues={initialValues}
      preserve={false}
      onValuesChange={onValuesChange}
    >
      <Form.Item
        name="name"
        label="智能体名称"
        rules={[
          { required: true, message: '请输入智能体名称' },
          { max: 255, message: '名称不能超过255个字符' },
        ]}
      >
        <Input placeholder="请输入智能体名称" />
      </Form.Item>

      <Form.Item
        name="description"
        label="智能体描述"
        rules={[
          { required: true, message: '请输入智能体描述' },
          { max: 1000, message: '描述不能超过1000个字符' },
        ]}
      >
        <Input.TextArea
          rows={3}
          placeholder="请输入智能体描述"
          showCount
          maxLength={1000}
        />
      </Form.Item>

      <Form.Item
        name="instructions"
        label="工作手册"
        rules={[
          { required: true, message: '请输入工作手册' },
          { max: 10000, message: '工作手册不能超过10000个字符' },
        ]}
      >
        <ZoomMarkdownEditor
          placeholder="请输入智能体的系统提示词/工作手册"
          maxLength={10000}
          height={280}
        />
      </Form.Item>

      <Form.List name="tools">
        {(fields, { add, remove }) => (
          <Card
            size="small"
            title="可用工具"
            extra={
              <Tooltip title="开发中">
                <Button
                  type="dashed"
                  icon={<PlusOutlined />}
                  onClick={() => add()}
                  size="small"
                  disabled
                >
                  添加工具
                </Button>
              </Tooltip>
            }
            style={{ marginBottom: 16 }}
          >
            {fields.length === 0 && (
              <div style={{ textAlign: 'center', padding: '16px', color: '#8c8c8c' }}>
                暂无工具，点击"添加工具"添加
              </div>
            )}
            {fields.map((field, index) => (
              <Card
                key={field.key}
                size="small"
                style={{ marginBottom: 12 }}
                title={`工具 ${index + 1}`}
                extra={
                  <Button
                    danger
                    type="text"
                    icon={<DeleteOutlined />}
                    onClick={() => remove(field.name)}
                    size="small"
                  />
                }
              >
                <Space direction="vertical" style={{ width: '100%' }} size="small">
                  <Form.Item
                    name={[field.name, 'name']}
                    label="工具名称"
                    rules={[{ required: true, message: '请输入工具名称' }]}
                  >
                    <Input placeholder="例如：search" />
                  </Form.Item>
                  <Form.Item
                    name={[field.name, 'type']}
                    label="工具类型"
                    rules={[{ required: true, message: '请输入工具类型' }]}
                  >
                    <Input placeholder="例如：api, function, file_system" />
                  </Form.Item>
                  <Form.Item
                    name={[field.name, 'description']}
                    label="描述（可选）"
                  >
                    <Input.TextArea
                      rows={2}
                      placeholder="工具描述"
                      maxLength={500}
                    />
                  </Form.Item>
                  <Form.Item
                    name={[field.name, 'enabled']}
                    label="启用"
                    valuePropName="checked"
                    initialValue={true}
                  >
                    <Switch />
                  </Form.Item>
                </Space>
              </Card>
            ))}
          </Card>
        )}
      </Form.List>

      <Form.List name="subagents">
        {(fields, { add, remove }) => (
          <Card
            size="small"
            title="协作智能体列表"
            extra={
              <Tooltip title="开发中">
                <Button
                  type="dashed"
                  icon={<PlusOutlined />}
                  onClick={() => add()}
                  size="small"
                  disabled
                >
                  添加协作智能体
                </Button>
              </Tooltip>
            }
            style={{ marginBottom: 16 }}
          >
            {fields.length === 0 && (
              <div style={{ textAlign: 'center', padding: '16px', color: '#8c8c8c' }}>
                暂无协作智能体，点击"添加协作智能体"添加
              </div>
            )}
            {fields.map((field, index) => (
              <Card
                key={field.key}
                size="small"
                style={{ marginBottom: 12 }}
                title={`协作智能体 ${index + 1}`}
                extra={
                  <Button
                    danger
                    type="text"
                    icon={<DeleteOutlined />}
                    onClick={() => remove(field.name)}
                    size="small"
                  />
                }
              >
                <Space direction="vertical" style={{ width: '100%' }} size="small">
                  <Form.Item
                    name={[field.name, 'name']}
                    label="名称"
                    rules={[{ required: true, message: '请输入协作智能体名称' }]}
                  >
                    <Input placeholder="例如：research_agent" />
                  </Form.Item>
                  <Form.Item
                    name={[field.name, 'description']}
                    label="描述"
                    rules={[{ required: true, message: '请输入描述' }]}
                  >
                    <Input.TextArea
                      rows={2}
                      placeholder="协作智能体描述"
                      maxLength={500}
                    />
                  </Form.Item>
                  <Form.Item
                    name={[field.name, 'instructions']}
                    label="工作手册"
                    rules={[{ required: true, message: '请输入工作手册' }]}
                  >
                    <ZoomMarkdownEditor
                      placeholder="协作智能体的系统提示词/工作手册"
                      maxLength={5000}
                      height={220}
                    />
                  </Form.Item>
                  <Form.Item
                    name={[field.name, 'tools']}
                    label="可用工具（可选）"
                  >
                    <Input
                      placeholder="工具名称，用逗号分隔，例如：search, calculator"
                      onChange={(e) => {
                        const value = e.target.value;
                        const tools = value
                          ? value.split(',').map((t) => t.trim()).filter(Boolean)
                          : [];
                        form.setFieldValue([field.name, 'tools'], tools);
                      }}
                    />
                  </Form.Item>
                </Space>
              </Card>
            ))}
          </Card>
        )}
      </Form.List>
    </Form>
  );
};
