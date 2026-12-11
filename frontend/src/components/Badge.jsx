export function Badge({ children, tone = 'neutral', className = '' }) {
  const tones = {
    neutral: 'border border-[#D6C99A] bg-[#FFFDF4] text-[#695D70]',
    violet: 'bg-[#290044] text-white',
    mint: 'border border-[#A8C9B0] bg-[#EAF2EC] text-[#1E4D2B]',
    danger: 'border border-[#CDA8C9] bg-[#F3E8F0] text-[#290044]',
    amber: 'border border-[#E8C88A] bg-[#FDF3E3] text-[#7A4B00]',
  };
  return <span className={`inline-flex items-center rounded-full px-2.5 py-1 text-[10px] font-semibold ${tones[tone]} ${className}`}>{children}</span>;
}
