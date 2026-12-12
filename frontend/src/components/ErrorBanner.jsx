import { AlertCircle, CheckCircle2, Info, X } from 'lucide-react';

const variants = {
  error: { Icon: AlertCircle, style: 'border-[#CDA8C9] bg-[#F3E8F0] text-[#290044]' },
  warning: { Icon: AlertCircle, style: 'border-[#E8C88A] bg-[#FDF3E3] text-[#7A4B00]' },
  success: { Icon: CheckCircle2, style: 'border-[#A8C9B0] bg-[#EAF2EC] text-[#1E4D2B]' },
  info: { Icon: Info, style: 'border-[#D6C99A] bg-[#FFFDF4] text-[#695D70]' },
};

export function ErrorBanner({ message, onDismiss, variant = 'error', className = '' }) {
  if (!message) return null;
  const { Icon, style } = variants[variant] ?? variants.error;
  return <div role={variant === 'error' ? 'alert' : 'status'} className={`flex items-start gap-3 rounded-xl border px-4 py-3 text-sm ${style} ${className}`}>
    <Icon size={18} className="mt-0.5 shrink-0"/><p className="flex-1 leading-5">{message}</p>
    {onDismiss && <button onClick={onDismiss} aria-label="Fermer le message" className="opacity-60 transition hover:opacity-100"><X size={16}/></button>}
  </div>;
}
