import { useEffect, useRef, useState } from 'react';
import { motion } from 'framer-motion';
import { FileText, MessageCircle, Send, Sparkles } from 'lucide-react';
import { sendChatQuestion } from '../api/client.js';
import { answerDemoQuestion } from '../demoData.js';
import { ErrorBanner } from './ErrorBanner.jsx';

const starter = { id: 'welcome', role: 'assistant', text: 'Posez une question sur votre contrat. Les réponses simulées sont signalées en mode démo et accompagnées d’une citation exemple.' };

export function ChatPanel({ cpId }) {
  const [messages, setMessages] = useState([starter]);
  const [question, setQuestion] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState('');
  const [activeCitation, setActiveCitation] = useState(null);
  const [isFallback, setIsFallback] = useState(false);
  const threadRef = useRef(null);

  useEffect(() => {
    threadRef.current?.scrollTo({ top: threadRef.current.scrollHeight, behavior: 'smooth' });
  }, [messages, isLoading]);

  async function submit(event) {
    event.preventDefault();
    const text = question.trim();
    if (!text || isLoading) return;
    setError('');
    setMessages(current => [...current, { id: `${Date.now()}-user`, role: 'user', text }]);
    setQuestion('');
    setIsLoading(true);
    try {
      if (!cpId) throw new Error('Aucun contrat n’est associé à cette conversation.');
      const data = await sendChatQuestion(cpId, text);
      const answer = data.reponse ?? data.answer ?? data.response ?? data.message;
      if (typeof answer !== 'string' || !answer.trim()) throw new Error('Le service de chat n’a pas retourné de réponse.');
      const citations = data.citations ?? data.sources;
      if (!Array.isArray(citations) || citations.length === 0) throw new Error('Le service de chat n’a pas fourni de citation vérifiable.');
      setMessages(current => [...current, {
        id: `${Date.now()}-assistant`,
        role: 'assistant',
        text: answer,
        citations,
      }]);
      setIsFallback(data.mode === 'demo');
    } catch (reason) {
      const fallback = answerDemoQuestion(text);
      setMessages(current => [...current, {
        id: `${Date.now()}-assistant-demo`,
        role: 'assistant',
        text: fallback.reponse,
        citations: fallback.citations,
      }]);
      setIsFallback(true);
      setError('Assistant API indisponible : réponse locale de démonstration.');
    } finally {
      setIsLoading(false);
    }
  }

  return <section className="glass flex min-h-[520px] min-w-0 flex-col overflow-hidden rounded-2xl xl:sticky xl:top-24"><header className="flex items-center justify-between border-b border-[#D6C99A] p-4"><div className="flex items-center gap-3"><div className="grid h-9 w-9 place-items-center rounded-xl bg-[#F3E8F0] text-[#290044]"><Sparkles size={17}/></div><div><h2 className="text-sm font-semibold text-[#290044]">Assistant contractuel</h2><div className="flex items-center gap-1.5 text-[10px] text-[#1E4D2B]"><span className="h-1.5 w-1.5 rounded-full bg-[#1E4D2B]"/>{isFallback ? 'Mode démo' : 'RAG'} · Contrat {cpId || 'démo'}</div></div></div><MessageCircle size={17} className="text-[#695D70]"/></header>
    {error && <div className="px-3 pt-3"><ErrorBanner message={error} onDismiss={() => setError('')}/></div>}
    <div ref={threadRef} className="scroll flex flex-1 flex-col gap-4 overflow-y-auto p-4" aria-live="polite">{messages.map(message => <motion.div key={message.id} initial={{ opacity: 0, y: 8, scale: .99 }} animate={{ opacity: 1, y: 0, scale: 1 }} transition={{ duration: .2 }} className={`flex gap-2.5 ${message.role === 'user' ? 'justify-end' : ''}`}>{message.role === 'assistant' && <div className="mt-1 grid h-7 w-7 shrink-0 place-items-center rounded-lg bg-[#F3E8F0] text-[#290044]"><Sparkles size={14}/></div>}<div className={`max-w-[90%] rounded-2xl p-3 text-xs leading-5 ${message.role === 'assistant' ? 'rounded-tl-sm bg-white text-[#695D70]' : 'rounded-tr-sm bg-[#290044] text-white'}`}>{message.text}{message.citations?.length > 0 && <div className="mt-3 flex flex-wrap gap-2">{message.citations.map((citation, index) => { const label = citation.article ?? citation.titre ?? citation.title ?? 'Référence'; const page = citation.page ?? citation.num_page ?? citation.page_number; return <button key={`${label}-${page}-${index}`} onClick={() => setActiveCitation(citation)} className="flex items-center gap-1.5 rounded-lg border border-[#D6C99A] bg-white px-2.5 py-1.5 text-[10px] font-semibold text-[#290044] transition hover:border-[#CDA8C9] hover:bg-[#D6C99A]"><FileText size={12}/>{label}{page != null && ` · Page ${page}`}</button>; })}</div>}</div></motion.div>)}{isLoading && <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} className="flex items-center gap-2 pl-9 text-xs text-[#695D70]" role="status"><span className="flex gap-1 rounded-full border border-[#CDA8C9] bg-[#FFFDF4] px-3 py-2"><i className="loading-dot"/><i className="loading-dot delay-100"/><i className="loading-dot delay-200"/></span><span>L’assistant compose une réponse...</span></motion.div>}</div>
    {activeCitation && <div className="mx-4 mb-3 rounded-xl border border-[#D6C99A] bg-[#FFFDF4] p-3 text-xs text-[#695D70]"><div className="font-semibold text-[#290044]">Référence documentaire</div><div className="mt-1">{activeCitation.source ?? 'CG'} · {activeCitation.article ?? activeCitation.titre ?? activeCitation.title ?? 'Article'}{(activeCitation.page ?? activeCitation.num_page ?? activeCitation.page_number) != null && ` · page ${activeCitation.page ?? activeCitation.num_page ?? activeCitation.page_number}`}</div><button onClick={() => setActiveCitation(null)} className="mt-2 font-semibold text-[#290044] hover:underline">Fermer</button></div>}
    <form onSubmit={submit} className="border-t border-[#D6C99A] p-3"><div className="flex items-center gap-2 rounded-xl border border-[#D6C99A] bg-[#FFFDF4] px-3 py-2"><input value={question} onChange={event => setQuestion(event.target.value)} disabled={isLoading} placeholder="Posez une question sur votre contrat…" aria-label="Votre question" className="min-w-0 flex-1 bg-transparent text-xs text-[#290044] outline-none placeholder:text-[#695D70] disabled:opacity-50"/><button type="submit" disabled={!question.trim() || isLoading} aria-label="Envoyer la question" className="rounded-lg bg-[#290044] p-2 text-white transition hover:bg-[#500071] disabled:opacity-40"><Send size={15}/></button></div><p className="mt-2 text-center text-[9px] text-[#695D70]">Réponses basées sur vos documents · Vérifiez les informations importantes</p></form>
  </section>;
}
