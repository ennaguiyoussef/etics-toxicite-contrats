const tones = {
  neutral: 'border border-line bg-surface-warm text-muted',
  brand: 'border border-brand/10 bg-brand-soft text-brand',
  primary: 'border border-primary/15 bg-primary-soft text-primary',
  danger: 'border border-critical-line bg-critical-soft text-critical',
  warning: 'border border-warning-line bg-warning-soft text-warning',
  success: 'border border-success-line bg-success-soft text-success',
  unknown: 'border border-unknown-line bg-unknown-soft text-unknown',
  // Backward-compatible names for the legacy, currently unmounted mockups.
  violet: 'border border-brand/10 bg-brand text-white',
  mint: 'border border-success-line bg-success-soft text-success',
  amber: 'border border-warning-line bg-warning-soft text-warning',
};

export function Badge({ children, tone = 'neutral', className = '' }) {
  return <span className={`inline-flex items-center gap-1.5 rounded-full px-2.5 py-1 text-[10px] font-semibold ${tones[tone] ?? tones.neutral} ${className}`}>{children}</span>;
}
