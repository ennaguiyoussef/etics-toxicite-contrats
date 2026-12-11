import { useEffect, useState } from 'react';
import { motion } from 'framer-motion';
import { AlertTriangle, ArrowLeft, Download, FileText, RefreshCw, ShieldCheck, Sparkles } from 'lucide-react';
import { getReport } from '../api/client.js';
import { demoReport as localDemoReport } from '../demoData.js';
import { DashboardBI } from './DashboardBI.jsx';
import { ChatPanel } from './ChatPanel.jsx';
import { ErrorBanner } from './ErrorBanner.jsx';

const legalNotice = 'Ce rapport est généré automatiquement et ne constitue pas un avis juridique.';
const riskStyle = {
  FAIBLE: 'border border-[#A8C9B0] bg-[#EAF2EC] text-[#1E4D2B]',
  MODERE: 'border border-[#E8C88A] bg-[#FDF3E3] text-[#7A4B00]',
  ELEVE: 'border border-[#CDA8C9] bg-[#F3E8F0] text-[#290044]',
};

export function Step3Rapport({ rapportId, cpId = rapportId, onBack }) {
  const [report, setReport] = useState(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState('');
  const [loadCount, setLoadCount] = useState(0);
  const [isFallback, setIsFallback] = useState(false);

  useEffect(() => {
    let active = true;
    setIsLoading(true);
    setError('');
    getReport(rapportId).then(result => {
      if (!active) return;
      setReport(result);
      setIsFallback(result?.mode === 'demo');
      setIsLoading(false);
    }).catch(reason => {
      if (!active) return;
      setReport(localDemoReport);
      setIsFallback(true);
      setError('API indisponible : rapport local de démonstration affiché.');
      setIsLoading(false);
    });
    return () => { active = false; };
  }, [rapportId, loadCount]);

  if (isLoading) return <div className="mx-auto max-w-5xl"><div className="mb-8"><div className="mb-3 text-[11px] font-bold uppercase tracking-[.17em] text-[#290044]">Étape 03 · Restitution</div><h1 className="font-display text-3xl font-bold text-[#290044]">Préparation du rapport…</h1></div><div className="glass flex min-h-48 items-center justify-center gap-3 rounded-2xl"><div className="h-6 w-6 animate-spin rounded-full border-2 border-[#D6C99A] border-t-[#290044]"/><span className="text-sm text-[#695D70]">Récupération et mise en forme des résultats…</span></div></div>;
  if (error) return <div className="mx-auto max-w-5xl"><ErrorBanner message={error}/><div className="mt-4 flex gap-3"><button onClick={() => setLoadCount(value => value + 1)} className="flex items-center gap-2 rounded-xl bg-[#290044] px-4 py-2.5 text-sm font-semibold text-white"><RefreshCw size={15}/>Réessayer</button><button onClick={onBack} className="rounded-xl border border-[#D6C99A] bg-white px-4 py-2.5 text-sm font-semibold text-[#695D70]">Retour</button></div></div>;
  if (!report || typeof report !== 'object') return <div className="mx-auto max-w-5xl"><ErrorBanner message="L’API n’a retourné aucun rapport."/><button onClick={onBack} className="mt-4 rounded-xl border border-[#D6C99A] bg-white px-4 py-2.5 text-sm font-semibold text-[#695D70]">Retour</button></div>;

  const level = typeof report.niveau_risque_global === 'string' ? report.niveau_risque_global.toUpperCase() : null;
  const levelClass = level ? riskStyle[level] : null;
  const clauses = Array.isArray(report.top_clauses) ? report.top_clauses : [];
  const limitations = Array.isArray(report.limites) ? report.limites : [];
  return <div className="report-print fade mx-auto max-w-6xl">
    <header className="print-only print-cover">
      <div className="print-brand"><span className="print-mark">E</span><span>ETICS <small>CONTRACT INTELLIGENCE SUITE</small></span><span className="print-document-type">RAPPORT D’ANALYSE</span></div>
      <h1>Analyse de toxicité contractuelle</h1>
      <p className="print-subtitle">Synthèse des clauses prioritaires et des points à examiner dans le contrat.</p>
      <div className="print-meta"><div><span>Référence du rapport</span><strong>{rapportId}</strong></div><div><span>Référence du contrat</span><strong>{cpId || 'Non renseignée'}</strong></div><div><span>Niveau de risque</span><strong>{level || 'Non déterminé'}</strong></div></div>
    </header>
    <div className="mb-6 flex flex-wrap items-end justify-between gap-4 print-hidden"><div><div className="mb-2 flex items-center gap-2 text-[11px] font-bold uppercase tracking-[.17em] text-[#290044]">Étape 03 · Résultats{isFallback && <span className="rounded-full bg-[#290044] px-2 py-0.5 text-[9px] text-white">Mode démo</span>}</div><h1 className="font-display text-3xl font-bold tracking-tight text-[#290044]">Rapport d’analyse</h1><p className="mt-2 text-sm text-[#695D70]">Synthèse des clauses prioritaires des Conditions Générales associées.</p></div><div className="flex gap-2"><button onClick={onBack} className="flex items-center gap-2 rounded-xl border border-[#D6C99A] bg-white px-4 py-2.5 text-xs font-semibold text-[#695D70] hover:bg-[#FFFDF4]"><ArrowLeft size={15}/>Retour</button><button onClick={() => window.print()} className="flex items-center gap-2 rounded-xl bg-[#290044] px-4 py-2.5 text-xs font-semibold text-white hover:bg-[#500071]"><Download size={15}/>Imprimer / PDF</button></div></div>
    {error && <div className="print-hidden"><ErrorBanner message={error} className="mb-4"/></div>}
    <h2 className="print-only print-section-title">Synthèse exécutive</h2>
    <div className="report-summary mb-5 grid gap-4 sm:grid-cols-3"><div className="glass flex items-center gap-4 rounded-2xl p-5"><ScoreGauge value={report.score_moyen_clauses}/><div><div className="text-xs text-[#695D70]">Score moyen · sur 6</div>{levelClass ? <span className={`mt-1 inline-flex rounded-full border px-2.5 py-1 text-xs font-bold ${levelClass}`}>{level}</span> : <span className="mt-1 block text-xs text-[#695D70]">Niveau non retourné</span>}</div></div><Metric title="Clauses analysées" value={report.nb_clauses_totales ?? '—'} Icon={FileText}/><Metric title="Clauses prioritaires" value={report.nb_clauses_prioritaires ?? '—'} Icon={AlertTriangle}/></div>
    <div className="mb-3 flex items-center justify-between"><h2 className="text-sm font-semibold text-[#290044]">Clauses prioritaires</h2><span className="text-xs text-[#695D70]">{clauses.length} résultat(s)</span></div>
    <div className="report-clauses space-y-3">{clauses.length ? clauses.map((clause, index) => <motion.article key={clause.id_clause ?? `${clause.page}-${index}`} whileHover={{ scale: 1.008, borderColor: 'rgba(138,42,120,.45)' }} transition={{ duration: .18 }} className="report-clause glass rounded-2xl p-5"><div className="flex flex-wrap items-center gap-2"><span className={`rounded-lg border px-2.5 py-1.5 text-[11px] font-bold ${index === 0 ? 'border-[#CDA8C9] bg-[#F3E8F0] text-[#290044]' : 'border-[#D6C99A] bg-white text-[#695D70]'}`}>{clause.categorie ?? 'Clause'}</span><span className="rounded-full border border-[#D6C99A] bg-white px-2.5 py-1 text-[10px] text-[#695D70]">Score {clause.score ?? '—'}/6</span><span className="ml-auto flex items-center gap-1.5 text-[11px] text-[#695D70]"><FileText size={13}/>CG · page {clause.page ?? '—'} · {clause.id_clause ?? 'Référence non fournie'}</span></div><blockquote className="report-excerpt mt-4 border-l-2 border-[#CDA8C9] pl-4 text-sm leading-6 text-[#695D70]"><span className="print-caption">EXTRAIT DU CONTRAT</span>{clause.extrait ?? 'Extrait non fourni par l’API.'}</blockquote><div className="report-explanation mt-4 flex items-start gap-2.5 rounded-xl border border-[#D6C99A] bg-white p-3"><Sparkles size={15} className="mt-0.5 shrink-0 text-[#500071]"/><p className="text-xs leading-5 text-[#695D70]"><strong className="text-[#290044]">Justification </strong>{clause.explication ?? 'Justification non fournie par l’API.'}</p></div></motion.article>) : <div className="glass rounded-2xl p-8 text-center"><ShieldCheck size={25} className="mx-auto mb-3 text-[#695D70]"/><p className="text-sm font-semibold text-[#290044]">L’API n’a retourné aucune clause prioritaire.</p></div>}</div>
    <section className="screen-only mt-8"><div className="mb-4"><div className="text-[11px] font-bold uppercase tracking-[.16em] text-[#290044]">Données & accompagnement</div><h2 className="mt-1 font-display text-xl font-bold text-[#290044]">Vue BI et assistant contractuel</h2><p className="mt-1 text-xs text-[#695D70]">Explorez les tendances de toxicité et posez une question sur votre contrat.</p></div><div className="grid items-start gap-5 2xl:grid-cols-[1.15fr_.85fr]"><DashboardBI cpId={cpId}/><ChatPanel cpId={cpId}/></div></section>
    <section className="report-limitations mt-5 rounded-2xl border border-[#D6C99A] bg-[#FFFDF4] p-5"><div className="mb-3 flex items-center gap-2 text-sm font-semibold text-[#290044]"><AlertTriangle size={17} className="text-[#8A2A78]"/>Limites & avertissements</div>{limitations.length ? <ul className="space-y-2">{limitations.map((item, index) => <li key={`${index}-${item}`} className="flex gap-2 text-xs leading-5 text-[#695D70]"><span className="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full bg-[#8A2A78]"/>{item}</li>)}</ul> : <p className="text-xs text-[#695D70]">L’API n’a fourni aucune limite pour ce rapport.</p>}<p className="mt-4 border-t border-[#D6C99A] pt-4 text-xs font-semibold text-[#290044]">{legalNotice}</p></section>
  </div>;
}

function ScoreGauge({ value }) { const radius = 22; const circumference = 2 * Math.PI * radius; const score = Math.max(0, Math.min(6, Number(value) || 0)); return <div className="relative grid h-16 w-16 shrink-0 place-items-center"><svg className="absolute inset-0 -rotate-90" viewBox="0 0 56 56"><circle cx="28" cy="28" r={radius} fill="none" stroke="rgba(80,0,113,.16)" strokeWidth="4"/><motion.circle cx="28" cy="28" r={radius} fill="none" stroke="url(#scoreGradient)" strokeWidth="4" strokeLinecap="round" strokeDasharray={circumference} initial={{ strokeDashoffset: circumference }} animate={{ strokeDashoffset: circumference * (1 - score / 6) }} transition={{ duration: 1, ease: 'easeOut' }}/><defs><linearGradient id="scoreGradient"><stop stopColor="#500071"/><stop offset="1" stopColor="#8A2A78"/></linearGradient></defs></svg><span className="font-display text-sm font-extrabold text-[#290044]">{Number.isFinite(Number(value)) ? value : '—'}</span></div>; }
function Metric({ title, value, Icon }) { return <div className="glass flex items-center gap-4 rounded-2xl p-5"><div className="rounded-xl border border-[#CDA8C9] bg-[#F3E8F0] p-3 text-[#290044]"><Icon size={20}/></div><div><div className="text-xs text-[#695D70]">{title}</div><div className="mt-1 font-display text-2xl font-bold text-[#290044]">{value}</div></div></div>; }
