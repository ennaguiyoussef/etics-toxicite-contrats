import { useRef, useState } from 'react';
import { motion } from 'framer-motion';
import { CheckCircle2, CloudUpload, FileText, LockKeyhole, Sparkles } from 'lucide-react';
import { ErrorBanner } from './ErrorBanner.jsx';

export function Step1Depot({ initialFile = null, onSubmit, isLoading }) {
  const inputRef = useRef(null);
  const [file, setFile] = useState(initialFile);
  const [error, setError] = useState('');
  const [dragging, setDragging] = useState(false);

  function selectFile(candidate) {
    if (!candidate) return;
    const hasPdfExtension = candidate.name.toLowerCase().endsWith('.pdf');
    const isPdf = candidate.type === 'application/pdf' || (!candidate.type && hasPdfExtension);
    if (!isPdf) {
      setFile(null);
      setError('Seuls les fichiers PDF sont acceptés');
      return;
    }
    setError('');
    setFile(candidate);
  }

  function submit(event) {
    event.preventDefault();
    if (!file) {
      setError('Sélectionnez un fichier PDF avant de continuer.');
      return;
    }
    onSubmit(file);
  }

  return <div className="fade mx-auto max-w-5xl">
    <div className="mb-6 flex items-center gap-2 text-xs text-[#695D70]"><span className="font-semibold text-[#290044]">Étape 1 sur 3</span><div className="ml-2 flex gap-1"><i className="h-1.5 w-9 rounded-full bg-[#290044]  "/><i className="h-1.5 w-9 rounded-full bg-[#D6C99A]"/><i className="h-1.5 w-9 rounded-full bg-[#D6C99A]"/></div><span className="ml-auto rounded-full bg-[#290044] px-3 py-1 text-[10px] font-semibold text-white">IA Powered</span></div>
    <div className="mb-8"><div className="mb-3 flex items-center gap-2 text-[11px] font-bold uppercase tracking-[.17em] text-[#290044]"><Sparkles size={14}/>Importation · Conditions particulières</div><h1 className="font-display text-3xl font-bold tracking-tight text-[#290044] sm:text-[38px]">Votre contrat, en toute clarté.</h1><p className="mt-2 max-w-2xl text-sm leading-6 text-[#695D70]">Déposez les Conditions Particulières. En mode démo, l’assureur et les métadonnées sont simulés et signalés comme tels dans le parcours.</p></div>
    <form onSubmit={submit} className="grid gap-5 lg:grid-cols-[1.4fr_.8fr]">
      <section className="glass rounded-2xl p-6 sm:p-8"><div className="mb-5"><h2 className="text-sm font-semibold text-[#290044]">Conditions particulières</h2><p className="mt-1 text-xs text-[#695D70]">Document client · PDF jusqu’à 25 Mo</p></div>
        <motion.div role="button" tabIndex={0} aria-label="Déposer ou sélectionner un PDF" onKeyDown={event => event.key === 'Enter' && inputRef.current?.click()} onClick={() => inputRef.current?.click()} onDragOver={event => { event.preventDefault(); setDragging(true); }} onDragLeave={() => setDragging(false)} onDrop={event => { event.preventDefault(); setDragging(false); selectFile(event.dataTransfer.files?.[0]); }} whileHover={{ scale: 1.006 }} animate={dragging ? { boxShadow: '0 0 42px rgba(6,182,212,.2)' } : { boxShadow: '0 0 0 rgba(6,182,212,0)' }} transition={{ duration: .2 }} className={`grid-bg flex min-h-[240px] cursor-pointer flex-col items-center justify-center rounded-xl border border-dashed px-5 text-center transition ${dragging ? 'drop-active' : 'border-[#D6C99A] hover:border-[#CDA8C9]'}`}>
          <input ref={inputRef} type="file" accept="application/pdf,.pdf" className="hidden" onChange={event => selectFile(event.target.files?.[0])}/><div className="mb-4 rounded-2xl border border-[#D6C99A] bg-white p-4 text-[#290044]"><CloudUpload size={25}/></div><div className="font-semibold text-[#290044]">Glissez votre contrat ici</div><div className="mt-1 text-sm text-[#695D70]">ou <span className="font-semibold text-[#290044] underline underline-offset-4">parcourez vos fichiers</span></div><div className="mt-4 flex gap-2"><span className="rounded-full bg-[#290044] px-2.5 py-1 text-[10px] font-semibold text-white">PDF</span><span className="rounded-full border border-[#D6C99A] bg-white px-2.5 py-1 text-[10px] font-semibold text-[#695D70]">Sécurisé & confidentiel</span></div>
        </motion.div>
        {file && <div className="mt-4 flex items-center justify-between rounded-xl border border-[#D6C99A] bg-[#FFFDF4] p-3"><div className="flex min-w-0 items-center gap-3"><div className="rounded-lg bg-[#F3E8F0] p-2 text-[#290044]"><FileText size={17}/></div><div className="min-w-0"><div className="truncate text-xs font-semibold text-[#290044]">{file.name}</div><div className="mt-1 text-[11px] text-[#695D70]">{file.size ? `${(file.size / 1024 / 1024).toFixed(1)} Mo · ` : ''}PDF prêt à analyser</div></div></div><div className="flex shrink-0 items-center gap-2 text-[#1E4D2B]"><CheckCircle2 size={17}/><span className="text-xs">Prêt</span></div></div>}
        <ErrorBanner message={error} onDismiss={() => setError('')} className="mt-4"/>
        {isLoading && <div className="mt-4 rounded-xl border border-[#D6C99A] bg-[#FFFDF4] p-4" role="status"><div className="mb-3 flex items-center gap-3"><div className="h-5 w-5 animate-spin rounded-full border-2 border-[#D6C99A] border-t-cyan-300"/><span className="text-sm font-medium text-[#290044]">Scan IA en cours… extraction du CP</span></div><div className="h-1 overflow-hidden rounded-full bg-[#D6C99A]"><div className="scan-line"/></div></div>}
        <div className="mt-5 flex justify-end"><button type="submit" disabled={!file || isLoading} className="flex items-center justify-center gap-2 rounded-xl bg-[#290044] px-5 py-3 text-sm font-semibold text-white shadow-sm transition hover:bg-[#500071] disabled:cursor-not-allowed disabled:opacity-45">Rechercher les CG associées<Sparkles size={16}/></button></div>
      </section>
      <div className="space-y-4"><section className="glass rounded-2xl p-5"><div className="mb-4 flex items-center justify-between"><div><h2 className="text-sm font-semibold text-[#290044]">Métadonnées du contrat</h2><p className="mt-1 text-xs text-[#695D70]">Les valeurs simulées apparaîtront après l’envoi au backend démo.</p></div><span className="rounded-full border border-[#D6C99A] bg-[#FFFDF4] px-2.5 py-1 text-[10px] font-semibold text-[#695D70]">En attente</span></div><div className="flex min-h-24 items-center gap-3 border-t border-[#D6C99A] py-4 text-xs leading-5 text-[#695D70]"><FileText size={17} className="shrink-0 text-[#290044]"/>Aucune donnée extraite pour le moment.</div></section><div className="glass flex gap-3 rounded-2xl p-4"><LockKeyhole size={17} className="shrink-0 text-[#290044]"/><div><h3 className="text-xs font-semibold text-[#290044]">Traitement des documents</h3><p className="mt-1 text-xs leading-5 text-[#695D70]">Le PDF est validé par l’API. En mode démo, il n’est pas transmis à un extracteur externe et les métadonnées sont illustratives.</p></div></div></div>
    </form>
  </div>;
}
