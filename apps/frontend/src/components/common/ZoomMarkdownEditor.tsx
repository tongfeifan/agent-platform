import { Suspense, lazy, useEffect, useMemo, useRef, useState } from 'react';
import { Button, Input, Modal, Segmented, Space, Spin, Tooltip, Typography } from 'antd';
import { ExpandOutlined } from '@ant-design/icons';

import type { MarkdownEditorInstance } from '@ant-design/md-editor/dist/MarkdownEditor/types';

const { Text } = Typography;

const LazyMarkdownEditor = lazy(async () => {
  const mod = await import('@ant-design/md-editor');
  return { default: mod.MarkdownEditor };
});

export interface ZoomMarkdownEditorProps {
  value?: string;
  onChange?: (value: string) => void;
  placeholder?: string;
  disabled?: boolean;
  maxLength?: number;
  height?: number;
  modalTitle?: string;
  stripMdEditorMetaComments?: boolean;
  hideMdEditorBottomSpacer?: boolean;
}

export const ZoomMarkdownEditor = ({
  value,
  onChange,
  placeholder,
  disabled,
  maxLength,
  height = 240,
  modalTitle = '编辑工作手册（Markdown）',
  stripMdEditorMetaComments = true,
  hideMdEditorBottomSpacer = true,
}: ZoomMarkdownEditorProps) => {
  const [open, setOpen] = useState(false);
  const [mode, setMode] = useState<'visual' | 'source'>('source');
  const currentValue = value ?? '';
  const lastEmittedValueRef = useRef(currentValue);
  const inlineEditorRef = useRef<MarkdownEditorInstance | null>(null);
  const modalEditorRef = useRef<MarkdownEditorInstance | null>(null);
  const prevOpenRef = useRef(open);

  const countText = useMemo(() => {
    if (typeof maxLength === 'number') {
      return `${currentValue.length}/${maxLength}`;
    }
    return `${currentValue.length}`;
  }, [currentValue.length, maxLength]);

  useEffect(() => {
    // @ant-design/md-editor 的 initValue 只在 mount 时生效；
    // 当 Form 外部刷新字段值（比如 setFieldsValue/切换 agent）时，通过实例方法写入新内容，
    // 避免频繁 remount 触发底层 Ace 异步 mode load 的竞态。
    if (currentValue !== lastEmittedValueRef.current) {
      lastEmittedValueRef.current = currentValue;
      const targets = [inlineEditorRef.current, modalEditorRef.current].filter(Boolean) as MarkdownEditorInstance[];
      for (const inst of targets) {
        try {
          inst.store.cancelSetMDContent();
          const maybePromise = inst.store.setMDContent(currentValue);
          if (maybePromise && typeof (maybePromise as PromiseLike<unknown>).then === 'function') {
            void (maybePromise as Promise<void>);
          }
        } catch {
          // ignore
        }
      }
    }
  }, [currentValue]);

  useEffect(() => {
    // Modal 里编辑时 inline 编辑器不会同步（md-editor 为非受控），关闭后手动同步以展示最新内容。
    if (prevOpenRef.current && !open) {
      const inst = inlineEditorRef.current;
      if (inst) {
        try {
          inst.store.cancelSetMDContent();
          const maybePromise = inst.store.setMDContent(currentValue);
          if (maybePromise && typeof (maybePromise as PromiseLike<unknown>).then === 'function') {
            void (maybePromise as Promise<void>);
          }
        } catch {
          // ignore
        }
      }
    }
    prevOpenRef.current = open;
  }, [currentValue, open]);

  const sanitizeMarkdown = (input: string) => {
    if (!stripMdEditorMetaComments) return String(input ?? '');
    // @ant-design/md-editor 会在 code block 周围序列化一些元数据到 HTML 注释里，例如：
    // <!--{"data-block":"true","data-state":"loading"}-->
    // 这些注释对“工作手册/系统提示词”场景是噪音，且会在可视化 <-> 源码切换时暴露出来。
    // 这里只移除包含 code 元数据（data-block/data-state/data-language）的注释，保留其它注释（如对齐等）。
    return String(input ?? '').replace(/<!--\s*\{[\s\S]*?\}\s*-->/g, (comment) => {
      try {
        const jsonText = comment.replace(/^<!--/, '').replace(/-->$/, '').trim();
        const parsed = JSON.parse(jsonText) as unknown;
        if (parsed && typeof parsed === 'object' && !Array.isArray(parsed)) {
          const maybeRecord = parsed as Record<string, unknown>;
          const hasCodeMeta =
            'data-block' in maybeRecord || 'data-state' in maybeRecord || 'data-language' in maybeRecord;
          if (hasCodeMeta) return '';
        }
      } catch {
        // ignore
      }
      return comment;
    });
  };

  const handleChange = (next: string) => {
    const raw = sanitizeMarkdown(String(next ?? ''));
    const capped = typeof maxLength === 'number' ? raw.slice(0, maxLength) : raw;
    lastEmittedValueRef.current = capped;
    onChange?.(capped);
    // 超出 maxLength 时，强制把截断后的值写回编辑器，避免出现“显示值”和“表单值”不一致
    if (typeof maxLength === 'number' && raw.length > maxLength) {
      const targets = [inlineEditorRef.current, modalEditorRef.current].filter(Boolean) as MarkdownEditorInstance[];
      for (const inst of targets) {
        try {
          inst.store.cancelSetMDContent();
          const maybePromise = inst.store.setMDContent(capped);
          if (maybePromise && typeof (maybePromise as PromiseLike<unknown>).then === 'function') {
            void (maybePromise as Promise<void>);
          }
        } catch {
          // ignore
        }
      }
    }
  };

  const renderModeToggle = () => (
    <Segmented
      size="small"
      value={mode}
      options={[
        { label: '可视', value: 'visual' },
        { label: '源码', value: 'source' },
      ]}
      onChange={(next) => {
        setMode(next as 'visual' | 'source');
      }}
    />
  );

  return (
    <div style={{ border: '1px solid #e5e7eb', borderRadius: 8, overflow: 'hidden' }}>
      <div
        style={{
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          padding: '8px 10px',
          borderBottom: '1px solid #f0f0f0',
          background: '#fafafa',
        }}
      >
        <Space size={8}>
          <Text type="secondary">Markdown</Text>
          <Text type="secondary">{countText}</Text>
          {renderModeToggle()}
        </Space>
        <Tooltip title="放大编辑">
          <Button
            size="small"
            icon={<ExpandOutlined />}
            onClick={() => setOpen(true)}
            disabled={disabled}
          />
        </Tooltip>
      </div>

      <div style={{ height }}>
        {mode === 'source' ? (
          <Input.TextArea
            value={currentValue}
            onChange={(e) => handleChange(e.target.value)}
            placeholder={placeholder}
            disabled={disabled}
            maxLength={maxLength}
            showCount={typeof maxLength === 'number'}
            style={{ height: '100%', border: 0, resize: 'none' }}
          />
        ) : (
          <Suspense
            fallback={
              <div style={{ height: '100%', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
                <Spin />
              </div>
            }
          >
            <LazyMarkdownEditor
              initValue={currentValue}
              editorRef={inlineEditorRef}
              onChange={(next) => handleChange(next)}
              readonly={disabled}
              textAreaProps={hideMdEditorBottomSpacer ? { enable: true } : undefined}
              height="100%"
            />
          </Suspense>
        )}
      </div>

      <Modal
        title={
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 12 }}>
            <span>{modalTitle}</span>
            {renderModeToggle()}
          </div>
        }
        open={open}
        onCancel={() => setOpen(false)}
        footer={null}
        width="92vw"
        style={{ top: 24 }}
        destroyOnClose
      >
        <div style={{ height: '72vh' }}>
          {mode === 'source' ? (
            <Input.TextArea
              value={currentValue}
              onChange={(e) => handleChange(e.target.value)}
              placeholder={placeholder}
              disabled={disabled}
              maxLength={maxLength}
              showCount={typeof maxLength === 'number'}
              style={{ height: '100%', resize: 'none' }}
            />
          ) : (
            <Suspense
              fallback={
                <div style={{ height: '100%', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
                  <Spin />
                </div>
              }
            >
              <LazyMarkdownEditor
                initValue={currentValue}
                editorRef={modalEditorRef}
                onChange={(next) => handleChange(next)}
                readonly={disabled}
                textAreaProps={hideMdEditorBottomSpacer ? { enable: true } : undefined}
                height="100%"
              />
            </Suspense>
          )}
        </div>
      </Modal>
    </div>
  );
};
