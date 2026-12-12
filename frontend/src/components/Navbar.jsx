import { Command, Sparkles } from 'lucide-react';
import { BrandMark } from './BrandMark.jsx';

const pageTitles = {
  overview: ['Vue d’ensemble', 'Votre espace de lecture des contrats'],
  upload: ['Nouveau contrat', 'Importez les conditions particulières à examiner'],
  matching: ['Appariement CP · CG', 'Confirmez les conditions générales associées'],
  report: ['Rapport d’analyse', 'Résultats et clauses prioritaires'],
  dashboard: ['Vue analytique', 'Indicateurs et tendances disponibles'],
};

export function Navbar({ screen = 'overview' }) {
  const [title, subtitle] = pageTitles[screen] ?? pageTitles.overview;
  return <header className={`sticky top-0 z-30 flex h-[76px] items-center justify-between border-b bg-[#F5F0FA]/95 px-4 backdrop-blur-xl sm:px-7 lg:px-9 ${screen === 'upload' ? 'contract-header-active border-[#E5DDEC]' : 'border-line'}`}>
    <div className="flex min-w-0 items-center gap-3 lg:gap-6">
      <div className="min-w-0"><div className="flex items-center gap-2"><Command size={15} className="shrink-0 text-primary"/><span className="font-display text-sm font-bold text-ink sm:text-base">{title}</span></div><p className="mt-1 hidden truncate text-xs text-muted sm:block">{subtitle}</p></div>
    </div>
    <div className="ml-3 flex shrink-0 items-center gap-2 rounded-full border border-line bg-white px-3 py-2 text-[10px] font-semibold text-muted sm:text-xs"><span className="h-2 w-2 rounded-full bg-primary"/><span className="hidden sm:inline">Espace <BrandMark compact/></span><span className="sm:hidden">DayAI</span><Sparkles size={14} className="text-primary"/></div>
    {screen === 'upload' && <span className="contract-header-track" aria-hidden="true"/>}
  </header>;
}
