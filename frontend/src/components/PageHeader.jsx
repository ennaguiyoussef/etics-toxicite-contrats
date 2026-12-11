import { Sparkles } from 'lucide-react';

export function PageHeader({ eyebrow, title, description, children }) {
  return <div className="mb-8"><div className="mb-3 flex items-center gap-2 text-[11px] font-bold uppercase tracking-[.17em] text-[#290044]"><Sparkles size={14}/>{eyebrow}</div><div className="flex flex-wrap items-end justify-between gap-4"><div><h1 className="font-display text-3xl font-bold tracking-tight sm:text-[38px]">{title}</h1><p className="mt-2 max-w-2xl text-sm leading-6 text-[#695D70]">{description}</p></div>{children}</div></div>;
}
