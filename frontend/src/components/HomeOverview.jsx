import { useEffect, useMemo, useState } from 'react';
import { useReducedMotion } from 'framer-motion';
import { ArrowRight, BarChart3, FileCheck2, FileSearch, FileUp, History, ShieldAlert, ShieldCheck, Sparkles } from 'lucide-react';
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { getAnalytics } from '../api/client.js';
import { Badge } from './Badge.jsx';
import { PageHeader } from './PageHeader.jsx';

export function HomeOverview({ cp, rapportId, onNavigate }) {
  const hasContract = Boolean(cp?.cp_id);
  const [analytics, setAnalytics] = useState(null);
  const [analyticsError, setAnalyticsError] = useState('');
  const [isLoading, setIsLoading] = useState(true);
  const reduceMotion = useReducedMotion();
  useEffect(() => {
    let active = true;
    getAnalytics().then(data => { if (active) { setAnalytics(data); setIsLoading(false); } }).catch(error => { if (active) { setAnalyticsError(error?.message || 'Indicateurs indisponibles.'); setIsLoading(false); } });
    return () => { active = false; };
  }, []);
  const overviewRows = useMemo(() => {
    const rows = Array.isArray(analytics?.clauses_par_assureur) ? analytics.clauses_par_assureur : [];
    const groups = new Map();
    rows.forEach(row => {
      const prioritaires = Number(row.prioritaires);
      const total = Number(row.total);
      if (!row.assureur || !Number.isFinite(prioritaires) || !Number.isFinite(total)) return;
      const current = groups.get(row.assureur) ?? { assureur: row.assureur, prioritaires: 0, total: 0 };
      current.prioritaires += prioritaires;
      current.total += total;
      groups.set(row.assureur, current);
    });
    return [...groups.values()].map(row => ({ ...row, taux: row.total ? Math.round(1000 * row.prioritaires / row.total) / 10 : 0 }));
  }, [analytics]);
  const demoMode = cp?.mode === 'demo' || analytics?.mode === 'demo';
  const metrics = [
    { label: 'Dossier dans cette session', value: hasContract ? '1' : '0', note: hasContract ? 'Contrat actif' : 'Aucun contrat importé', Icon: FileCheck2, tone: 'brand' },
    { label: 'Rapport disponible', value: rapportId ? 'Oui' : '—', note: rapportId ? rapportId : 'Après sélection des CG', Icon: ShieldCheck, tone: 'success' },
    { label: 'Historique', value: '—', note: 'Non fourni par l’API', Icon: History, tone: 'unknown' },
    { label: 'Risque consolidé', value: '—', note: 'Niveau global non agrégé', Icon: ShieldAlert, tone: 'unknown' },
  ];

  return <div className="fade mx-auto max-w-[1400px]">
    <PageHeader eyebrow="Contract intelligence · Espace de travail" title="Vos contrats, mieux compris." description="Analysez les documents disponibles et retrouvez les points d’attention avec une lecture claire des résultats." >
      <Badge tone={demoMode ? 'warning' : 'neutral'} className="mb-1 px-3 py-1.5"><Sparkles size={12}/>{demoMode ? 'Données de démonstration' : 'Espace de travail'}</Badge>
    </PageHeader>

    <section className="relative isolate mb-6 overflow-hidden rounded-3xl bg-brand px-6 py-7 text-white shadow-card sm:px-9 sm:py-9">
      <div aria-hidden="true" className="absolute -right-16 -top-24 -z-10 h-72 w-72 rounded-full border-[44px] border-white/[.055]"/><div aria-hidden="true" className="absolute -bottom-32 right-1/3 -z-10 h-64 w-64 rounded-full bg-primary/20 blur-3xl"/>
      <div className="grid items-center gap-8 lg:grid-cols-[1.2fr_.8fr]">
        <div><div className="mb-4 inline-flex items-center gap-2 rounded-full border border-white/15 bg-white/10 px-3 py-1.5 text-[10px] font-semibold text-white/85"><Sparkles size={13} className="text-gold"/>UNE LECTURE PLUS CLAIRE DES GARANTIES</div><h2 className="max-w-2xl font-display text-2xl font-bold leading-tight tracking-[-.035em] sm:text-4xl">Comprendre l’essentiel de votre contrat, sans perdre le fil.</h2><p className="mt-3 max-w-xl text-sm leading-6 text-white/65">Commencez par les Conditions Particulières. L’interface vous accompagne ensuite dans l’association des Conditions Générales et la lecture du rapport.</p><button type="button" onClick={() => onNavigate('upload')} className="mt-6 inline-flex items-center gap-2 rounded-xl bg-white px-4 py-3 text-xs font-bold text-brand transition hover:bg-gold-soft focus-visible:outline-white"><FileUp size={16}/>Déposer un contrat<ArrowRight size={15}/></button></div>
        <div className="grid grid-cols-3 gap-2 sm:gap-3">{[['01','Déposer le CP'],['02','Confirmer la CG'],['03','Lire le rapport']].map(([step,label],index)=><div key={step} className="min-h-28 rounded-2xl border border-white/10 bg-white/[.07] p-3 sm:p-4"><div className={`mb-5 grid h-7 w-7 place-items-center rounded-lg text-[10px] font-bold ${index === 0 ? 'bg-gold text-brand' : 'bg-white/10 text-white/65'}`}>{step}</div><div className="text-[10px] font-semibold leading-4 text-white/80 sm:text-xs">{label}</div></div>)}</div>
      </div>
    </section>

    <section aria-label="État du dossier" className="mb-7 grid gap-3 sm:grid-cols-2 xl:grid-cols-4">{metrics.map(({label,value,note,Icon,tone})=><article key={label} className="glass rounded-2xl p-4 sm:p-5"><div className="flex items-start justify-between gap-2"><div className="text-[11px] font-medium text-muted">{label}</div><span className={`grid h-9 w-9 place-items-center rounded-xl ${tone === 'success' ? 'bg-success-soft text-success' : tone === 'unknown' ? 'bg-unknown-soft text-unknown' : 'bg-brand-soft text-brand'}`}><Icon size={17}/></span></div><div className="mt-3 font-display text-2xl font-bold tracking-tight text-brand">{value}</div><div className="mt-1 truncate text-[10px] text-muted" title={note}>{note}</div></article>)}</section>

    <div className="grid items-start gap-5 xl:grid-cols-[1.15fr_.85fr]">
      <section className="glass min-w-0 rounded-2xl p-5 sm:p-6"><div className="mb-4 flex items-center justify-between gap-3"><div><div className="mb-1 flex items-center gap-2 text-[10px] font-bold uppercase tracking-[.14em] text-primary"><History size={13}/>Activité récente</div><h2 className="font-display text-lg font-bold text-brand">Votre espace de travail</h2></div><Badge>Session courante</Badge></div>
        {hasContract ? <div className="flex flex-wrap items-center justify-between gap-4 rounded-xl border border-line bg-surface-warm p-4"><div className="flex min-w-0 items-center gap-3"><span className="grid h-10 w-10 shrink-0 place-items-center rounded-xl bg-brand-soft text-brand"><FileCheck2 size={18}/></span><div className="min-w-0"><div className="truncate text-xs font-semibold text-ink">{cp.filename}</div><div className="mt-1 text-[10px] text-muted">{cp.metadonnees?.assureur ?? 'Assureur non renseigné'} · CP {cp.cp_id}</div></div></div><Badge tone={rapportId ? 'success' : 'warning'}>{rapportId ? 'Rapport prêt' : 'À poursuivre'}</Badge></div> : <div className="rounded-xl border border-dashed border-line bg-surface-warm px-5 py-8 text-center"><div className="mx-auto grid h-11 w-11 place-items-center rounded-2xl bg-brand-soft text-brand"><FileSearchIcon/></div><h3 className="mt-3 text-sm font-semibold text-ink">Aucun contrat dans cette session</h3><p className="mx-auto mt-1 max-w-sm text-xs leading-5 text-muted">L’historique des analyses n’est pas encore exposé par l’API. Vos dossiers apparaîtront ici lorsqu’ils seront ajoutés au parcours courant.</p><button type="button" onClick={() => onNavigate('upload')} className="mt-4 inline-flex items-center gap-2 text-xs font-bold text-primary hover:text-brand"><FileUp size={14}/>Importer un premier contrat<ArrowRight size={14}/></button></div>}
        <div className="mt-4 flex items-start gap-3 rounded-xl bg-gold-soft p-3.5"><span className="mt-0.5 text-warning"><Sparkles size={15}/></span><p className="text-[10px] leading-5 text-warning">Les réponses de démonstration sont clairement signalées. Elles ne constituent pas une analyse du contenu réel des contrats.</p></div>
      </section>

      <section className="glass min-w-0 rounded-2xl p-5 sm:p-6"><div className="mb-3 flex flex-wrap items-center justify-between gap-2"><div><div className="mb-1 flex items-center gap-2 text-[10px] font-bold uppercase tracking-[.14em] text-primary"><BarChart3 size={13}/>Pilotage</div><h2 className="font-display text-lg font-bold text-brand">Clauses prioritaires</h2></div><button type="button" onClick={() => onNavigate('dashboard')} className="inline-flex shrink-0 items-center gap-1.5 rounded-lg px-2.5 py-2 text-[10px] font-bold text-brand transition hover:bg-brand-soft">Ouvrir les analytics<ArrowRight size={13}/></button></div><div className="mb-3 flex items-center justify-between gap-2"><p className="text-[10px] text-muted">Part parmi les clauses évaluées</p>{analytics?.mode === 'demo' && <Badge tone="warning">Démo</Badge>}</div>{isLoading ? <div className="flex h-40 items-center justify-center gap-2 text-[10px] text-muted"><span className="h-4 w-4 animate-spin rounded-full border-2 border-primary/20 border-t-primary"/>Chargement des agrégats…</div> : analyticsError ? <p className="flex h-40 items-center justify-center text-center text-[10px] text-muted">{analyticsError}</p> : overviewRows.length ? <div className="h-44" role="img" aria-label="Part des clauses prioritaires par assureur"><ResponsiveContainer width="100%" height="100%"><BarChart data={overviewRows} margin={{top:8,right:8,left:-22,bottom:0}}><CartesianGrid stroke="#E9DFD7" vertical={false}/><XAxis dataKey="assureur" tick={{fill:'#766D7C',fontSize:9}} axisLine={false} tickLine={false}/><YAxis unit="%" tick={{fill:'#766D7C',fontSize:9}} axisLine={false} tickLine={false}/><Tooltip formatter={value=>[`${value}%`,'Prioritaires']} contentStyle={{background:'#fff',border:'1px solid #E9DFD7',borderRadius:10,fontSize:10}}/><Bar dataKey="taux" fill="#8C0DCE" radius={[5,5,0,0]} isAnimationActive={!reduceMotion}/></BarChart></ResponsiveContainer></div> : <p className="flex h-40 items-center justify-center text-[10px] text-muted">Aucun agrégat disponible.</p>}<p className="mt-2 text-[9px] leading-4 text-muted">{analytics?.mode === 'demo' ? 'Jeu statique de démonstration retourné par l’API; non calculé sur les contrats importés.' : 'Affichage construit à partir des valeurs retournées par l’API.'}</p></section>
    </div>
  </div>;
}

function FileSearchIcon() { return <FileSearch size={18}/>; }
