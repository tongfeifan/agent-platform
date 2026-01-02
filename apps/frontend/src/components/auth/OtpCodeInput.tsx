import { useEffect, useMemo, useRef } from 'react';
import type { ChangeEvent } from 'react';
import { Input } from 'antd';
import type { InputRef } from 'antd';
import './otpCodeInput.css';

export type OtpCodeInputProps = {
  value?: string;
  onChange?: (value: string) => void;
  length?: number;
  disabled?: boolean;
  autoFocus?: boolean;
};

const onlyDigits = (value: string) => value.replace(/\D/g, '');

export const OtpCodeInput = ({
  value,
  onChange,
  length = 6,
  disabled,
  autoFocus,
}: OtpCodeInputProps) => {
  const inputRef = useRef<InputRef>(null);
  const digits = useMemo(() => onlyDigits(value ?? '').slice(0, length), [length, value]);

  useEffect(() => {
    if (!autoFocus) return;
    // Let surrounding modal/layout settle.
    const id = window.setTimeout(() => inputRef.current?.focus(), 0);
    return () => window.clearTimeout(id);
  }, [autoFocus]);

  const focus = () => inputRef.current?.focus();

  const setToEndSelection = () => {
    const el = inputRef.current?.input;
    if (!el) return;
    const pos = el.value.length;
    try {
      el.setSelectionRange(pos, pos);
    } catch {
      // ignore
    }
  };

  const handleChange = (e: ChangeEvent<HTMLInputElement>) => {
    const next = onlyDigits(e.target.value).slice(0, length);
    onChange?.(next);
  };

  return (
    <div className="otp6-root" onMouseDown={focus} onTouchStart={focus} role="group" aria-label="OTP">
      <Input
        ref={inputRef}
        value={digits}
        onChange={handleChange}
        onFocus={setToEndSelection}
        onClick={setToEndSelection}
        inputMode="numeric"
        autoComplete="one-time-code"
        autoCorrect="off"
        autoCapitalize="off"
        spellCheck={false}
        disabled={disabled}
        className="otp6-hidden-input"
      />
      <div className="otp6-cells" aria-hidden="true">
        {Array.from({ length }).map((_, index) => {
          const ch = digits[index] ?? '';
          const isActive = !disabled && (digits.length === index || (digits.length === length && index === length - 1));
          const isFilled = Boolean(ch);
          return (
            <div
              // eslint-disable-next-line react/no-array-index-key
              key={index}
              className={[
                'otp6-cell',
                isFilled ? 'otp6-cell--filled' : '',
                isActive ? 'otp6-cell--active' : '',
              ]
                .filter(Boolean)
                .join(' ')}
            >
              {ch}
            </div>
          );
        })}
      </div>
    </div>
  );
};
