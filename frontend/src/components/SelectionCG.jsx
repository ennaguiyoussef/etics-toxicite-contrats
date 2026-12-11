import { useMemo, useState } from 'react';
import { Check, ChevronDown, ChevronRight, FileCheck2, FileSearch, FileText, Search, Sparkles } from 'lucide-react';
import { PageHeader } from './PageHeader.jsx';
import { Badge } from './Badge.jsx';

const catalogue = [
  { id: '2025-v2', name: 'Conditions Générales Habitation 2025 — V2', pages: 42, revision: '12 février 2025', ref: 'CG-HAB-AXA-25', match: 98 },
  { id: '2024-v4', name: 'Conditions Générales Habitation 2024 — V4', pages: 40, revision: '04 octobre 2024', ref: 'CG-HAB-AXA-24', match: 74 },
  { id: '2023-v3', name: 'Conditions Générales Habitation 2023 — V3', pages: 38, revision: '18 mars 2023', ref: 'CG-HAB-AXA-23', match: 62 },
];

export function SelectionCG({ file, onAnalyze }) {
  const [selected, setSelected] = useState(catalogue[0].id);
  const [query, setQuery] = useState('');
  const [manualOpen, setManualOpen] = useState(false);
  const selectedDocument = catalogue.find(document => document.id === selected);
  const filteredDocuments = useMemo(() => catalogue.filter(document => document.name.toLowerCase().includes(query.toLowerCase()) || document.ref.toLowerCase().includes(query.toLowerCase())), [query]);
  return <div className="fade mx-auto max-w-5xl"><div className="mb-6 flex items-center gap-2 text-xs text-[#695D70]"><FileCheck2 size={14}/><span>Import CP</span><ChevronRight size={14}/><span className="text-[#290044]">Appariement des CG</span><div className="ml-auto flex gap-1.5"><i className="h-1.5 w-7 rounded-full bg-violet"/><i className="h-1.5 w-7 rounded-full bg-violet"/><i className="h-1.5 w-7 rounded-full bg-[#FFFDF4]"/></div></div>
    <PageHeader eyebrow="Étape 02 · Appariement" title="Les bonnes conditions, retrouvées." description="Nous avons comparé votre contrat avec le catalogue pour identifier la version qui lui correspond."/>
    <div className="glass mb-6 flex flex-wrap items-center justify-between gap-4 rounded-2xl p-4"><div className="flex min-w-0 items-center gap-3"><div className="rounded-xl bg-[#F3E8F0] p-3 text-[#290044]"><FileText size={19}/></div><div className="min-w-0"><div className="truncate text-xs font-semibold">{file?.name ?? 'Conditions_particulieres_Martin.pdf'}</div><div className="mt-1 text-xs text-[#695D70]">AXA · Habitation · Confort Plus · importé à l’instant</div></div></div><Badge tone="mint">CP vérifiées</Badge></div>
    <div className="mb-4 flex items-center gap-2 text-sm font-semibold"><Sparkles size={16} className="text-[#290044]"/>Meilleure correspondance</div>
    <div className="space-y-3">{catalogue.slice(0, 1).map(document => <DocumentCard key={document.id} document={document} selected={selected === document.id} recommended onClick={() => setSelected(document.id)}/>)}</div>
    <section className="glass mt-5 rounded-2xl p-5"><button onClick={() => setManualOpen(value => !value)} className="flex w-full items-center justify-between text-left"><div><h2 className="text-sm font-semibold">Une autre version en tête ?</h2><p className="mt-1 text-xs text-[#695D70]">Recherchez manuellement dans le catalogue.</p></div><ChevronDown size={17} className={`text-[#695D70] transition ${manualOpen ? 'rotate-180' : ''}`}/></button>{manualOpen && <div className="mt-4 space-y-3"><div className="flex items-center gap-2 rounded-xl border border-[#D6C99A] bg-[#FFFDF4] px-3 py-2.5"><Search size={15} className="text-[#695D70]"/><input value={query} onChange={event => setQuery(event.target.value)} placeholder="Rechercher une version ou une référence…" className="w-full bg-transparent text-xs outline-none placeholder:text-[#695D70]"/></div><div className="space-y-2">{filteredDocuments.map(document => <DocumentCard key={document.id} document={document} selected={selected === document.id} onClick={() => setSelected(document.id)}/>)}</div></div>}</section>
    <div className="mt-5 flex flex-wrap items-center justify-between gap-4"><p className="text-xs text-[#695D70]"><span className="font-semibold text-[#695D70]">Sélection :</span> {selectedDocument?.ref}</p><button onClick={() => onAnalyze(selectedDocument)} className="btn-primary flex items-center gap-2 rounded-xl px-5 py-3 text-sm font-semibold transition hover:-translate-y-0.5">Lancer l’analyse de toxicité<Sparkles size={16}/></button></div>
  </div>;
}

function DocumentCard({ document, selected, recommended = false, onClick }) {
  return <button type="button" onClick={onClick} className={`glass flex w-full items-center gap-4 rounded-2xl p-5 text-left transition hover:border-[#CDA8C9] ${selected ? 'border-[#CDA8C9] ring-1 ring-[#CDA8C9]' : ''}`}><div className={`grid h-11 w-11 shrink-0 place-items-center rounded-xl ${selected ? 'bg-[#F3E8F0] text-[#290044]' : 'bg-[#FFFDF4] text-[#695D70]'}`}><FileText size={20}/></div><div className="min-w-0 flex-1"><div className="flex flex-wrap items-center gap-2"><span className="text-sm font-semibold">{document.name}</span>{recommended && <Badge tone="mint">Recommandée</Badge>}</div><div className="mt-2 flex flex-wrap gap-x-4 gap-y-1 text-xs text-[#695D70]"><span>{document.pages} pages</span><span>Révisé le {document.revision}</span><span>Réf. {document.ref}</span></div>{recommended && <div className="mt-3 h-1 max-w-[250px] overflow-hidden rounded-full bg-[#FFFDF4]"><div className="h-full rounded-full bg-[#290044]  " style={{ width: `${document.match}%` }}/></div>}</div><div className="text-right">{recommended ? <div className="font-display text-2xl font-bold text-[#1E4D2B]">{document.match}%</div> : <div className="font-display text-xl font-bold text-[#695D70]">{document.match}%</div>}<div className="text-[10px] text-[#695D70]">confiance</div></div><div className={`ml-2 grid h-5 w-5 shrink-0 place-items-center rounded-full border ${selected ? 'border-[#CDA8C9] bg-[#290044] text-white' : 'border-[#D6C99A]'}`}>{selected && <Check size={13}/>}</div></button>;
}
