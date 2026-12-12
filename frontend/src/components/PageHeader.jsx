import { Sparkles } from 'lucide-react';

export function PageHeader({ eyebrow, title, description, children }) {
  return <header className="mb-7 flex flex-wrap items-end justify-between gap-4 sm:mb-9">
    <div className="min-w-0"><div className="mb-3 flex items-center gap-2 text-[10px] font-bold uppercase tracking-[.16em] text-primary"><Sparkles size={14}/>{eyebrow}</div><h1 className="font-display text-3xl font-bold tracking-[-.04em] text-brand sm:text-[38px]">{title}</h1><p className="mt-2 max-w-2xl text-sm leading-6 text-muted">{description}</p></div>{children}
  </header>;
}
