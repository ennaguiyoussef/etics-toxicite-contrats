export function BrandMark({ compact = false, inverted = false }) {
  return <span className={`brand-mark inline-flex flex-col ${compact ? 'leading-none' : ''}`} aria-label="DayAI, Contract Intelligence">
    <span className={`brand-wordmark font-display ${compact ? 'text-sm' : 'text-lg'} font-extrabold tracking-[.12em]`} aria-hidden="true"><span className={`brand-wordmark-day ${inverted ? 'brand-wordmark-day-inverted' : ''}`}>Day</span><span className={`brand-wordmark-ai ${inverted ? 'brand-wordmark-ai-inverted' : ''}`}>AI</span></span>
    {!compact && <span className={`mt-1 text-[9px] font-medium tracking-[.16em] ${inverted ? 'text-white/55' : 'text-muted'}`}>CONTRACT INTELLIGENCE</span>}
  </span>;
}
