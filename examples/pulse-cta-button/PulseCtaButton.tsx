import React, { useState } from 'react';
import './PulseCtaButton.css';

export interface PulseCtaTheme {
  surface?: string;
  glassTint?: string;
  border?: string;
  textPrimary?: string;
  textMuted?: string;
  accent?: string;
  success?: string;
  error?: string;
}

export interface PulseCtaButtonProps {
  id?: string;
  label?: string;
  theme?: PulseCtaTheme;
  onAction?: () => void;
}

export const PulseCtaButton: React.FC<PulseCtaButtonProps> = ({
  id = 'EX-001',
  label = 'Launch Motion',
  theme = {},
  onAction,
}) => {
  const [done, setDone] = useState(false);

  const cssVars = {
    '--mv-surface': theme.surface ?? '#0b0e14',
    '--mv-glass-tint': theme.glassTint ?? '#141926',
    '--mv-border': theme.border ?? '#ffffff28',
    '--mv-text-primary': theme.textPrimary ?? '#f8fafc',
    '--mv-text-muted': theme.textMuted ?? '#94a3b8',
    '--mv-accent': theme.accent ?? '#ff7400',
    '--mv-success': theme.success ?? '#22c55e',
    '--mv-error': theme.error ?? '#ef4444',
  } as React.CSSProperties;

  return (
    <div className="mv-pulse-stage" style={cssVars} data-motion-id={id}>
      <button
        type="button"
        className={`mv-pulse-btn ${done ? 'is-done' : ''}`}
        onClick={() => {
          setDone((v) => !v);
          onAction?.();
        }}
      >
        {done ? '✓ Motion Triggered' : label}
      </button>
      <p className="mv-pulse-note">Synthetic starter example · 8 swappable --mv-* color tokens</p>
    </div>
  );
};

export default PulseCtaButton;
