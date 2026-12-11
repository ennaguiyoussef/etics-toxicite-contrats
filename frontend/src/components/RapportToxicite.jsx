import { useMemo, useState } from 'react';
import { AlertTriangle, ArrowRight, Download, FileText, Filter, Info, Sparkles } from 'lucide-react';
import { PageHeader } from './PageHeader.jsx';
import { Badge } from './Badge.jsx';
import { clauses, criteria } from '../data.js';

export function RapportToxicite({ selectedCG, onOpenDashboard }) {
  const [activeCriterion, setActiveCriterion] = useState('Tous');
  const [search, setSearch] = useState('');
  const filteredClauses = useMemo(() => clauses.filter(clause => (activeCriterion === 'Tous' || clause.criterion === activeCriterion) && `${clause.quote} ${clause.article} ${clause.explanation}`.toLowerCase().includes(search.toLowerCase())), [activeCriterion, search]);
  return <div className="fade mx-auto max-w-6xl">
    <PageHeader eyebrow="Étape 03 · Résultats" title="Votre rapport de toxicité" description={`AXA Habitation · Confort Plus · ${selectedCG?.name ?? 'Conditions Générales 2025'} · Analyse terminée à l’instant`}><div className="flex gap-2"><button className="flex items-center gap-2 rounded-xl border border-[#D6C99A] bg-[#FFFDF4] px-4 py-2.5 text-xs font-semibold hover:bg-[#FFFDF4]"><Download size={15}/>Exporter le rapport</button><button onClick={onOpenDashboard} className="flex items-center gap-2 rounded-xl border border-[#D6C99A] bg-[#FFFDF4] px-4 py-2.5 text-xs font-semibold hover:bg-[#FFFDF4]">Vue décisionnelle<ArrowRight size={15}/></button></div></PageHeader>
    <div className="mb-5 grid gap-4 sm:grid-cols-3"><div className="glass flex items-center gap-4 rounded-2xl p-5"><div className="score-ring relative grid h-[74px] w-[74px] shrink-0 place-items-center rounded-full"><div className="text-center font-display text-2xl font-extrabold">69</div><div className="absolute bottom-[-1px] text-[9px] text-[#695D70]">/ 100</div></div><div><div className="text-xs text-[#695D70]">Indice global</div><div className="mt-1 text-lg font-bold text-[#290044]">Risque élevé</div><div className="mt-1 text-[11px] text-[#695D70]">3 points à examiner</div></div></div><StatCard label="Clauses analysées" value="38" sub="+ 12 références" Icon={FileText}/><StatCard label="Clauses à risque" value="4" sub="2 prioritaires" Icon={AlertTriangle}/></div>
    <div className="mb-4 flex flex-wrap items-center gap-2"><div className="mr-1 flex items-center gap-2 text-xs text-[#695D70]"><Filter size={14}/>Filtrer</div>{['Tous', ...criteria.map(item => item.id)].map(item => <button key={item} onClick={() => setActiveCriterion(item)} className={`rounded-full px-3.5 py-2 text-xs font-semibold transition ${activeCriterion === item ? 'bg-[#F3E8F0] text-[#290044] ring-1 ring-[#CDA8C9]' : 'bg-[#FFFDF4] text-[#695D70] hover:bg-[#FFFDF4]'}`}>{item === 'Tous' ? 'Tous les critères' : `${item} · ${criteria.find(c => c.id === item)?.label}`}</button>)}<input value={search} onChange={event => setSearch(event.target.value)} placeholder="Rechercher une clause…" className="ml-auto min-w-[170px] rounded-full border border-[#D6C99A] bg-[#FFFDF4] px-4 py-2 text-xs outline-none placeholder:text-[#695D70] focus:border-[#CDA8C9]"/></div>
    <div className="mb-3 flex items-center justify-between"><h2 className="text-sm font-semibold">Clauses prioritaires <span className="ml-1 text-xs font-normal text-[#695D70]">({filteredClauses.length})</span></h2><button className="text-xs text-[#290044] hover:text-[#290044]">Trier : priorité</button></div>
    <div className="space-y-3">{filteredClauses.length ? filteredClauses.map(clause => <ClauseCard key={clause.id} clause={clause}/>) : <div className="glass rounded-2xl p-8 text-center text-sm text-[#695D70]">Aucune clause ne correspond à ce filtre.</div>}</div>
    <div className="glass mt-5 flex gap-3 rounded-2xl p-4"><Info size={17} className="shrink-0 text-amber"/><p className="text-xs leading-5 text-[#695D70]"><strong className="text-[#290044]">Information importante. </strong>Cette analyse automatisée est une aide à la lecture et ne remplace pas un conseil juridique. Les signalements sont des points d’attention à vérifier avec un professionnel.</p></div>
  </div>;
}

function StatCard({ label, value, sub, Icon }) { return <div className="glass flex items-center gap-4 rounded-2xl p-5"><div className="rounded-xl bg-[#F3E8F0] p-3 text-[#290044]"><Icon size={20}/></div><div><div className="text-xs text-[#695D70]">{label}</div><div className="mt-1 font-display text-2xl font-bold">{value}</div><div className="mt-1 text-[11px] text-[#695D70]">{sub}</div></div></div>; }

function ClauseCard({ clause }) {
  const criterion = criteria.find(item => item.id === clause.criterion);
  const tone = clause.level === 'Élevé' ? 'danger' : clause.level === 'Modéré' ? 'amber' : 'mint';
  const riskStyle = clause.level === 'Élevé'
    ? 'border border-[#CDA8C9] bg-[#F3E8F0] text-[#290044]'
    : clause.level === 'Modéré'
      ? 'bg-[#FDF3E3] text-[#7A4B00]'
      : 'bg-[#EAF2EC] text-[#1E4D2B]';
  return <article className="glass rounded-2xl p-5"><div className="flex flex-wrap items-center gap-2"><span className={`rounded-lg px-2.5 py-1.5 text-[11px] font-bold ${riskStyle}`}>{criterion.id} · {criterion.label}</span><Badge tone={tone}>{clause.level}</Badge><div className="ml-auto flex items-center gap-2 text-[11px] text-[#695D70]"><FileText size={13}/>{clause.source} · {clause.article} · p. {clause.page}</div></div><blockquote className="mt-4 border-l-2 pl-4 text-sm leading-6 text-[#290044]" style={{ borderColor: clause.level === 'Élevé' ? '#290044' : criterion.color }}>{clause.quote}</blockquote><div className="mt-4 flex items-start gap-2.5 rounded-xl bg-[#FFFDF4] p-3"><Sparkles size={15} className="mt-0.5 shrink-0 text-[#290044]"/><p className="text-xs leading-5 text-[#695D70]"><strong className="text-[#290044]">Pourquoi c’est signalé </strong>{clause.explanation}</p></div></article>;
}
