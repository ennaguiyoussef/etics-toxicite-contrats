import { useEffect, useRef, useState } from 'react';
import { motion, useReducedMotion } from 'framer-motion';
import { FileText, MessageCircle, Send, Sparkles } from 'lucide-react';
import { sendChatQuestion } from '../api/client.js';
import { Badge } from './Badge.jsx';
import { ErrorBanner } from './ErrorBanner.jsx';

const starter = { id: 'welcome', role: 'assistant', text: 'Posez une question sur les garanties et les conditions du dossier. Les références s’affichent lorsqu’elles sont fournies par le service.' };
const suggestions = ['Quelle est la franchise applicable ?', 'Que prévoit le contrat en cas de dégât des eaux ?'];

export function ChatPanel({ cpId }) {
  const [messages, setMessages] = useState([starter]);
  const [question, setQuestion] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState('');
  const [activeCitation, setActiveCitation] = useState(null);
  const [demoMode, setDemoMode] = useState(false);
  const threadRef = useRef(null);
  const reduceMotion = useReducedMotion();

  useEffect(() => { threadRef.current?.scrollTo({ top: threadRef.current.scrollHeight, behavior: reduceMotion ? 'auto' : 'smooth' }); }, [messages, isLoading, reduceMotion]);

  async function submit(event, suggestedQuestion) {
    event?.preventDefault();
    const text = (suggestedQuestion ?? question).trim();
    if (!text || isLoading) return;
    setError('');
    setMessages(current => [...current, { id: `${Date.now()}-user`, role: 'user', text }]);
    setQuestion('');
    setIsLoading(true);
    try {
      if (!cpId) throw new Error('Aucun CP courant n’est associé à cette conversation.');
      const data = await sendChatQuestion(cpId, text);
      const answer = data.reponse ?? data.answer ?? data.response ?? data.message;
      if (typeof answer !== 'string' || !answer.trim()) throw new Error('Le service de chat n’a pas retourné de réponse.');
      const citations = Array.isArray(data.citations) ? data.citations : [];
      setMessages(current => [...current, { id: `${Date.now()}-assistant`, role: 'assistant', text: answer, citations, demo: data.mode === 'demo' }]);
      setDemoMode(data.mode === 'demo');
    } catch (reason) {
      setError(reason?.message || 'Impossible d’obtenir une réponse. Réessayez lorsque le service sera disponible.');
    } finally { setIsLoading(false); }
  }

  return <section className="glass flex min-h-[500px] min-w-0 flex-col overflow-hidden rounded-2xl xl:sticky xl:top-24" aria-label="Assistant contractuel">
    <header className="flex items-center justify-between gap-3 border-b border-line px-4 py-4"><div className="flex min-w-0 items-center gap-3"><span className="grid h-10 w-10 shrink-0 place-items-center rounded-xl bg-brand-soft text-brand"><Sparkles size={18}/></span><div className="min-w-0"><h2 className="text-xs font-bold text-ink">Assistant contractuel</h2><p className="mt-1 truncate text-[10px] text-muted">{cpId ? `Dossier ${cpId}` : 'Aucun contrat sélectionné'}</p></div></div><Badge tone={demoMode ? 'warning' : 'unknown'}>{demoMode ? 'Démo' : messages.length > 1 ? 'Réponse API' : 'En attente'}</Badge></header>
    {demoMode && <div className="border-b border-warning-line bg-warning-soft px-4 py-2 text-[9px] leading-4 text-warning">Réponses et références fournies en mode démonstration; les sources ne sont pas vérifiées dans le document.</div>}
    {error && <div className="px-3 pt-3"><ErrorBanner message={error} onDismiss={() => setError('')}/></div>}
    <div ref={threadRef} className="scroll flex flex-1 flex-col gap-4 overflow-y-auto p-4" aria-live="polite">{messages.map(message => <motion.div key={message.id} initial={reduceMotion ? false : { opacity: 0, y: 6 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: reduceMotion ? 0 : .18 }} className={`flex gap-2.5 ${message.role === 'user' ? 'justify-end' : ''}`}>
      {message.role === 'assistant' && <span className="mt-1 grid h-7 w-7 shrink-0 place-items-center rounded-lg bg-brand-soft text-brand"><Sparkles size={14}/></span>}
      <div className={`max-w-[90%] rounded-2xl p-3 text-[11px] leading-5 ${message.role === 'assistant' ? 'rounded-tl-sm border border-line bg-white text-ink' : 'rounded-tr-sm bg-brand text-white'}`}>{message.text}
        {message.demo && <div className="mt-2"><Badge tone="warning">Réponse de démonstration</Badge></div>}
        {message.citations?.length > 0 && <div className="mt-3 flex flex-wrap gap-2">{message.citations.map((citation,index)=>{const article=citation.article ?? citation.titre ?? citation.title ?? 'Référence';const page=citation.page ?? citation.num_page ?? citation.page_number;return <button key={`${article}-${page}-${index}`} type="button" onClick={()=>setActiveCitation(citation)} className="inline-flex items-center gap-1.5 rounded-lg border border-line bg-surface-warm px-2.5 py-1.5 text-[9px] font-semibold text-brand transition hover:border-primary/30 hover:bg-brand-soft"><FileText size={12}/>{article}{page != null && ` · p. ${page}`}</button>;})}</div>}
      </div>
    </motion.div>)}
    {isLoading && <div className="flex items-center gap-2 pl-9 text-[10px] text-muted" role="status"><span className="flex gap-1 rounded-full border border-line bg-white px-3 py-2"><i className="loading-dot"/><i className="loading-dot delay-100"/><i className="loading-dot delay-200"/></span>Le service prépare une réponse…</div>}</div>
    {activeCitation && <div className="mx-4 mb-3 rounded-xl border border-line bg-surface-warm p-3 text-[10px] text-muted"><div className="flex items-center justify-between gap-2"><strong className="text-ink">Référence reçue de l’API</strong><Badge tone={!activeCitation.source || activeCitation.source.toLowerCase().includes('démo') ? 'warning' : 'neutral'}>{!activeCitation.source || activeCitation.source.toLowerCase().includes('démo') ? 'Non vérifiée' : 'Source fournie'}</Badge></div><div className="mt-2">{activeCitation.source ?? 'Source non précisée'} · {activeCitation.article ?? activeCitation.titre ?? activeCitation.title ?? 'Référence'}{(activeCitation.page ?? activeCitation.num_page ?? activeCitation.page_number) != null && ` · page ${activeCitation.page ?? activeCitation.num_page ?? activeCitation.page_number}`}</div><button type="button" onClick={() => setActiveCitation(null)} className="mt-2 font-semibold text-primary hover:text-brand">Fermer</button></div>}
    <footer className="border-t border-line p-3"><div className="mb-2 flex flex-wrap gap-1.5">{suggestions.map(item=><button type="button" key={item} disabled={!cpId || isLoading} onClick={event=>submit(event,item)} className="rounded-full border border-line bg-white px-2.5 py-1.5 text-[9px] text-muted transition hover:border-primary/30 hover:text-brand disabled:cursor-not-allowed disabled:opacity-50">{item}</button>)}</div><form onSubmit={event=>submit(event)} className="flex items-center gap-2 rounded-xl border border-line bg-surface-warm px-3 py-2"><input value={question} onChange={event=>setQuestion(event.target.value)} disabled={!cpId || isLoading} placeholder={cpId ? 'Posez une question…' : 'Importez un contrat pour commencer'} aria-label="Votre question" className="min-w-0 flex-1 bg-transparent text-[11px] text-ink outline-none placeholder:text-muted disabled:opacity-50"/><button type="submit" disabled={!cpId || !question.trim() || isLoading} aria-label="Envoyer la question" className="rounded-lg bg-primary p-2 text-white transition hover:bg-primary-dark disabled:cursor-not-allowed disabled:opacity-40"><Send size={15}/></button></form><p className="mt-2 px-1 text-center text-[9px] leading-4 text-muted">Une citation n’est vérifiable que si le service la rattache effectivement au document.</p></footer>
  </section>;
}
