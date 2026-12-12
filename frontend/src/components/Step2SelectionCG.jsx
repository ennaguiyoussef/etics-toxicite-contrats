import { useEffect, useState } from 'react';
import { ArrowLeft, CheckCircle2, FileCheck2, FileText, Sparkles } from 'lucide-react';
import { ErrorBanner } from './ErrorBanner.jsx';

export function Step2SelectionCG({ cp, isLoading, onBack, onConfirm }) {
  const recommendation = cp?.cg_recommandees?.[0];
  const [selectedCgId, setSelectedCgId] = useState(recommendation?.cg_id ?? '');
  const [error, setError] = useState('');
  const insurer = cp?.metadonnees?.assureur ?? 'Non renseigné';
  const alternatives = [
    recommendation,
    { cg_id: `CG-${insurer}-HAB-2024`, titre: 'Conditions Générales Habitation 2024 — V1', score_match: 0.84 },
  ].filter(Boolean);

  useEffect(() => {
    setSelectedCgId(recommendation?.cg_id ?? '');
  }, [recommendation?.cg_id]);

  function submit(event) {
    event.preventDefault();
    if (isLoading) return;
    if (!selectedCgId) {
      setError('Sélectionnez une version des Conditions Générales.');
      return;
    }
    setError('');
    onConfirm(selectedCgId);
  }

  return <div className="fade mx-auto max-w-5xl">
    <div className="mb-6 flex items-center gap-2 text-xs text-[#695D70]"><span>Étape 1</span><span className="text-[#695D70]">/</span><span className="font-semibold text-[#290044]">Étape 2 sur 3</span><div className="ml-auto flex gap-1"><i className="h-1.5 w-9 rounded-full bg-[#290044]  "/><i className="h-1.5 w-9 rounded-full bg-[#290044]  "/><i className="h-1.5 w-9 rounded-full bg-[#D6C99A]"/></div></div>
    <div className="mb-8"><div className="mb-3 flex items-center gap-2 text-[11px] font-bold uppercase tracking-[.17em] text-[#290044]"><Sparkles size={14}/>Étape 02 · Conditions Générales</div><h1 className="font-display text-3xl font-bold tracking-tight text-[#290044] sm:text-[38px]">Confirmez les Conditions Générales.</h1><p className="mt-2 max-w-2xl text-sm leading-6 text-[#695D70]">Vérifiez la version associée à votre contrat puis lancez l’analyse déterministe en mode démo.</p></div>
    <section className="glass mb-5 flex flex-wrap items-center justify-between gap-4 rounded-2xl p-4"><div className="flex min-w-0 items-center gap-3"><div className="rounded-xl bg-[#FFFDF4] p-3 text-[#290044]"><FileText size={19}/></div><div className="min-w-0"><div className="truncate text-xs font-semibold text-[#290044]">{cp?.filename ?? 'Conditions particulières'}</div><div className="mt-1 text-xs text-[#695D70]">{cp?.metadonnees?.type_assurance ?? 'Habitation'} · CP {cp?.cp_id ?? '—'}</div></div></div><div className="rounded-full border border-[#D6C99A] bg-[#FFFDF4] px-3 py-1.5 text-xs text-[#695D70]">Assureur détecté : <strong className="text-[#290044]">{insurer}</strong></div></section>
    <form onSubmit={submit} className="glass rounded-2xl p-6 sm:p-8">
      <div className="mb-2 flex items-center gap-2 text-sm font-semibold text-[#290044]"><Sparkles size={16} className="text-[#290044]"/>Correspondance recommandée</div>
      <p className="mb-5 text-xs leading-5 text-[#695D70]">Le catalogue de démonstration propose une correspondance basée sur l’assureur et le type d’assurance détectés.</p>
      <div className="space-y-3">
        {alternatives.map((item, index) => <label key={item.cg_id} className={`flex cursor-pointer items-start gap-3 rounded-xl border p-4 transition ${selectedCgId === item.cg_id ? 'border-[#CDA8C9] bg-[#F3E8F0]' : 'border-[#D6C99A] bg-white hover:border-[#CDA8C9]'}`}>
          <input type="radio" name="selectedCgId" value={item.cg_id} checked={selectedCgId === item.cg_id} onChange={() => { setSelectedCgId(item.cg_id); setError(''); }} className="mt-1 accent-[#290044]"/>
          <span className="min-w-0 flex-1"><span className="block text-sm font-semibold text-[#290044]">{item.titre ?? item.cg_id}</span><span className="mt-1 block text-xs text-[#695D70]">{item.nb_pages ?? 42} pages · révision {item.date_revision ?? (index === 0 ? '15/01/2025' : '2024')}</span></span>
          <span className="rounded-full bg-[#290044] px-2.5 py-1 text-[10px] font-bold text-white">{item.score_match == null ? 'Alternative' : `${Math.round(item.score_match * 100)} %`}</span>
        </label>)}
      </div>
      <ErrorBanner message={error} onDismiss={() => setError('')} className="mt-4"/>
      {isLoading && <div className="mt-4 flex items-center gap-3 rounded-xl border border-[#D6C99A] bg-[#FFFDF4] p-4" role="status"><span className="h-5 w-5 animate-spin rounded-full border-2 border-[#D6C99A] border-t-[#290044]"/><span className="text-sm text-[#695D70]">Analyse des clauses et calcul du score…</span></div>}
      <div className="mt-6 flex flex-wrap items-center justify-between gap-4"><button type="button" onClick={onBack} disabled={isLoading} className="flex items-center gap-2 rounded-xl border border-[#D6C99A] bg-white px-4 py-3 text-sm font-semibold text-[#695D70] hover:bg-[#FFFDF4] disabled:opacity-50"><ArrowLeft size={15}/>Retour au dépôt</button><button type="submit" disabled={isLoading || !selectedCgId} aria-busy={isLoading} className="flex items-center gap-2 rounded-xl bg-[#290044] px-5 py-3 text-sm font-semibold text-white shadow-sm transition hover:bg-[#500071] disabled:cursor-not-allowed disabled:opacity-50">Lancer l’analyse de toxicité{isLoading ? <span className="h-4 w-4 animate-spin rounded-full border-2 border-white/40 border-t-white"/> : <FileCheck2 size={16}/>}</button></div>
      <div className="mt-4 flex items-center gap-2 text-[10px] text-[#695D70]"><CheckCircle2 size={13} className="text-[#1E4D2B]"/>Données simulées explicitement signalées comme mode démo.</div>
    </form>
  </div>;
}
