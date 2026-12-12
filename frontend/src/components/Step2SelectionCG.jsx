import { useEffect, useMemo, useState } from 'react';
import { ArrowLeft, CalendarDays, Check, FileCheck2, FileText, Search, Sparkles } from 'lucide-react';
import { Badge } from './Badge.jsx';
import { ErrorBanner } from './ErrorBanner.jsx';
import { PageHeader } from './PageHeader.jsx';

export function Step2SelectionCG({ cp, isLoading, onBack, onConfirm }) {
  const recommendations = Array.isArray(cp?.cg_recommandees) ? cp.cg_recommandees : [];
  const [selectedCgId, setSelectedCgId] = useState(recommendations[0]?.cg_id ?? '');
  const [query, setQuery] = useState('');
  const [error, setError] = useState('');
  const insurer = cp?.metadonnees?.assureur ?? 'Non renseigné';

  useEffect(() => { setSelectedCgId(recommendations[0]?.cg_id ?? ''); }, [recommendations[0]?.cg_id]);
  const filtered = useMemo(() => recommendations.filter(item => `${item.titre ?? ''} ${item.cg_id ?? ''}`.toLowerCase().includes(query.trim().toLowerCase())), [recommendations, query]);

  function submit(event) {
    event.preventDefault();
    if (isLoading) return;
    if (!selectedCgId) { setError('Sélectionnez une version des Conditions Générales proposée par l’API.'); return; }
    setError('');
    onConfirm(selectedCgId);
  }

  return <div className="fade mx-auto max-w-5xl">
    <div className="mb-6 flex items-center gap-2 text-[10px] font-semibold text-muted"><span className="rounded-full bg-brand-soft px-3 py-1 text-brand">02 / 03</span><span>Association des documents</span><div className="ml-auto flex gap-1.5" aria-label="Étape 2 sur 3"><i className="h-1.5 w-8 rounded-full bg-success"/><i className="h-1.5 w-8 rounded-full bg-primary"/><i className="h-1.5 w-8 rounded-full bg-line"/></div></div>
    <PageHeader eyebrow="Appariement · Conditions générales" title="Vérifiez la version à associer." description="Sélectionnez une proposition retournée par le service, puis lancez l’analyse." >
      <Badge tone={cp?.mode === 'demo' ? 'warning' : 'neutral'}><Sparkles size={12}/>{cp?.mode === 'demo' ? 'Correspondance démo' : 'Correspondance API'}</Badge>
    </PageHeader>

    <section className="glass mb-5 flex flex-wrap items-center justify-between gap-4 rounded-2xl p-4"><div className="flex min-w-0 items-center gap-3"><span className="grid h-10 w-10 shrink-0 place-items-center rounded-xl bg-brand-soft text-brand"><FileText size={19}/></span><div className="min-w-0"><div className="truncate text-xs font-bold text-ink">{cp?.filename ?? 'Conditions particulières'}</div><div className="mt-1 text-[10px] text-muted">{cp?.metadonnees?.type_assurance ?? 'Type non renseigné'} · Référence {cp?.cp_id ?? '—'}</div></div></div><div className="rounded-xl border border-line bg-surface-warm px-3.5 py-2 text-[10px] text-muted"><span className="block uppercase tracking-wide">Assureur retourné</span><strong className="mt-0.5 block text-xs text-ink">{insurer}</strong></div></section>

    <form onSubmit={submit} className="glass rounded-3xl p-5 sm:p-7">
      <div className="flex flex-wrap items-end justify-between gap-4"><div><div className="mb-2 flex items-center gap-2 text-[10px] font-bold uppercase tracking-[.14em] text-primary"><Sparkles size={13}/>Recommandation disponible</div><h2 className="font-display text-lg font-bold text-brand">Conditions générales</h2></div>{recommendations.length > 1 && <label className="relative block w-full sm:w-64"><span className="sr-only">Rechercher une condition générale</span><Search size={14} className="absolute left-3 top-1/2 -translate-y-1/2 text-muted"/><input value={query} onChange={event => setQuery(event.target.value)} placeholder="Rechercher une version" className="h-10 w-full rounded-xl border border-line bg-white pl-9 pr-3 text-xs text-ink outline-none placeholder:text-muted focus:border-primary"/></label>}</div>
      <p className="mb-5 mt-2 max-w-2xl text-xs leading-5 text-muted">Les informations et le score ci-dessous proviennent de la réponse actuelle de l’API. En mode démo, ils ne confirment pas que le document correspond réellement à votre contrat.</p>

      {filtered.length ? <fieldset className="space-y-3"><legend className="sr-only">Choisir une version des Conditions Générales</legend>{filtered.map(item => {
        const selected = selectedCgId === item.cg_id;
        return <label key={item.cg_id} className={`flex cursor-pointer items-start gap-3 rounded-2xl border p-4 transition sm:items-center ${selected ? 'border-primary/40 bg-primary-soft/55 ring-2 ring-primary/10' : 'border-line bg-white hover:border-primary/25'}`}>
          <input type="radio" name="selectedCgId" value={item.cg_id} checked={selected} onChange={() => { setSelectedCgId(item.cg_id); setError(''); }} className="mt-1 h-4 w-4 accent-primary sm:mt-0"/>
          <span className="grid h-10 w-10 shrink-0 place-items-center rounded-xl bg-surface-warm text-brand"><FileCheck2 size={18}/></span>
          <span className="min-w-0 flex-1"><span className="block text-xs font-bold text-ink sm:text-sm">{item.titre ?? item.cg_id}</span><span className="mt-1.5 flex flex-wrap gap-x-4 gap-y-1 text-[10px] text-muted"><span className="inline-flex items-center gap-1"><FileText size={12}/>{item.nb_pages != null ? `${item.nb_pages} pages` : 'Pagination non indiquée'}</span><span className="inline-flex items-center gap-1"><CalendarDays size={12}/>{item.date_revision ? `Révision ${item.date_revision}` : 'Date non indiquée'}</span><span>Réf. {item.cg_id}</span></span></span>
          <span className="flex shrink-0 flex-col items-end gap-2">{item.score_match != null && <Badge tone="primary">{Math.round(item.score_match * 100)} %{cp?.mode === 'demo' ? ' · démo' : ''}</Badge>}{selected && <span className="inline-flex items-center gap-1 text-[10px] font-bold text-primary"><Check size={13}/>Sélectionnée</span>}</span>
        </label>;
      })}</fieldset> : <div className="rounded-2xl border border-dashed border-line bg-surface-warm px-5 py-9 text-center"><FileText size={21} className="mx-auto text-muted"/><p className="mt-3 text-xs font-semibold text-ink">{query ? 'Aucune proposition ne correspond à la recherche.' : 'Aucune CG recommandée n’a été retournée.'}</p><p className="mx-auto mt-1 max-w-md text-[10px] leading-5 text-muted">Le catalogue de sélection manuelle n’est pas encore exposé par l’API. Aucune version fictive n’est ajoutée à cette liste.</p></div>}
      <ErrorBanner message={error} onDismiss={() => setError('')} className="mt-4"/>
      {isLoading && <div className="mt-4 flex items-center gap-3 rounded-xl border border-primary/15 bg-primary-soft/50 p-4" role="status" aria-live="polite"><span className="h-5 w-5 animate-spin rounded-full border-2 border-primary/20 border-t-primary"/><span className="text-xs font-medium text-brand">L’analyse est en cours…</span></div>}
      <div className="mt-6 flex flex-wrap items-center justify-between gap-3 border-t border-line pt-5"><button type="button" onClick={onBack} disabled={isLoading} className="inline-flex min-h-11 items-center gap-2 rounded-xl border border-line bg-white px-4 py-3 text-xs font-semibold text-muted transition hover:bg-surface-warm disabled:opacity-50"><ArrowLeft size={15}/>Retour</button><button type="submit" disabled={isLoading || !selectedCgId} aria-busy={isLoading} className="btn-primary inline-flex min-h-11 items-center gap-2 rounded-xl px-5 py-3 text-xs font-bold disabled:cursor-not-allowed disabled:opacity-45">{isLoading ? 'Analyse en cours…' : 'Lancer l’analyse'}{isLoading ? <span className="h-4 w-4 animate-spin rounded-full border-2 border-white/40 border-t-white"/> : <FileCheck2 size={16}/>}</button></div>
    </form>
  </div>;
}
