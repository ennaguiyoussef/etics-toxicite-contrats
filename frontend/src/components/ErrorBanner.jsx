import { useEffect, useRef, useState } from 'react';
import { AlertCircle, CheckCircle2, Info, TriangleAlert, X } from 'lucide-react';

const variants = {
  error: { Icon: AlertCircle, style: 'border-critical-line bg-critical-soft text-critical', label: 'Erreur' },
  warning: { Icon: TriangleAlert, style: 'border-warning-line bg-warning-soft text-warning', label: 'À vérifier' },
  success: { Icon: CheckCircle2, style: 'border-success-line bg-success-soft text-success', label: 'Terminé' },
  info: { Icon: Info, style: 'border-line bg-white text-muted', label: 'Information' },
};

export function ErrorBanner({ message, onDismiss, variant = 'error', className = '', autoDismissMs }) {
  const [paused, setPaused] = useState(false);
  const [isVisible, setIsVisible] = useState(Boolean(message));
  const [isExiting, setIsExiting] = useState(false);
  const onDismissRef = useRef(onDismiss);
  const dismissAfter = autoDismissMs ?? 6000;

  useEffect(() => { onDismissRef.current = onDismiss; }, [onDismiss]);

  useEffect(() => {
    setIsVisible(Boolean(message));
    setIsExiting(false);
    setPaused(false);
  }, [message]);

  useEffect(() => {
    if (!message || !isVisible || !dismissAfter || paused) return undefined;
    const timeout = window.setTimeout(() => setIsExiting(true), dismissAfter);
    return () => window.clearTimeout(timeout);
  }, [message, isVisible, dismissAfter, paused]);

  useEffect(() => {
    if (!isExiting) return undefined;
    const timeout = window.setTimeout(() => {
      if (onDismissRef.current) onDismissRef.current();
      else setIsVisible(false);
      setIsExiting(false);
    }, 220);
    return () => window.clearTimeout(timeout);
  }, [isExiting]);

  if (!message || !isVisible) return null;
  const { Icon, style, label } = variants[variant] ?? variants.error;
  return <div role={variant === 'error' ? 'alert' : 'status'} aria-live={variant === 'error' ? 'assertive' : 'polite'} onMouseEnter={() => setPaused(true)} onMouseLeave={() => setPaused(false)} onFocus={() => setPaused(true)} onBlur={event => { if (!event.currentTarget.contains(event.relatedTarget)) setPaused(false); }} className={`${isExiting ? 'notification-exit' : 'notification-enter'} flex items-start gap-3 rounded-xl border px-4 py-3 text-xs ${style} ${className}`}>
    <Icon size={17} aria-hidden="true" className="mt-0.5 shrink-0"/><div className="min-w-0 flex-1"><span className="mr-1 font-bold">{label}.</span><span className="leading-5">{message}</span></div>
    <button type="button" onClick={() => { if (onDismiss) onDismiss(); else setIsVisible(false); }} aria-label="Fermer le message" className="shrink-0 rounded-md p-1 opacity-65 transition hover:bg-black/5 hover:opacity-100"><X size={15}/></button>
  </div>;
}
