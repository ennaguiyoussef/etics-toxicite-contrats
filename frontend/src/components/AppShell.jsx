import { BarChart3, ChevronRight, CircleHelp, FileSearch, ShieldAlert } from 'lucide-react';
import { Navbar } from './Navbar.jsx';

const items = [
  { id: 'upload', label: 'Nouveau contrat', Icon: FileSearch },
  { id: 'report', label: 'Analyse de toxicité', Icon: ShieldAlert },
  { id: 'dashboard', label: 'Vue décisionnelle', Icon: BarChart3 },
];

export function AppShell({ screen, onNavigate, canOpenReport = false, cpLabel, children }) {
  const active = screen === 'matching' ? 'upload' : screen;
  const navItem = ({ id, label, Icon }) => <button key={id} type="button" onClick={() => onNavigate(id)} disabled={id === 'report' && !canOpenReport} aria-current={active === id ? 'page' : undefined}
    className={`flex w-full items-center gap-3 rounded-xl px-3 py-3 text-left text-xs font-medium transition disabled:cursor-not-allowed disabled:opacity-35 ${active === id ? 'bg-gradient-to-r from-[#290044] to-[#500071] text-white shadow-[0_6px_18px_rgba(80,0,113,.18)]' : 'text-[#695D70] hover:bg-[#FFFDF4] hover:text-[#290044]'}`}>
    <Icon size={17} strokeWidth={1.8}/>{label}
  </button>;

  return <div id="top" className="min-h-screen bg-[#EEE3B0] text-[#290044]">
    <Navbar/>
    <aside className="fixed inset-y-[66px] left-0 z-30 hidden w-[250px] flex-col border-r border-[#D6C99A] bg-[#FFFDF4] px-4 py-5 backdrop-blur-xl lg:flex">
      <div className="mb-2 px-3 text-[9px] font-bold uppercase tracking-[.16em] text-[#695D70]">Espace de travail</div>
      <nav className="space-y-1">{items.map(navItem)}</nav>
      <div className="mt-8 px-3 text-[9px] font-bold uppercase tracking-[.16em] text-[#695D70]">Contrat actif</div>
      <div className="mt-2 rounded-xl border border-[#D6C99A] bg-[#FFFDF4] p-3 text-xs text-[#695D70]">{cpLabel ? <><span className="block font-semibold text-[#290044]">Document courant</span><span className="mt-1 block truncate">{cpLabel}</span></> : 'Aucun document importé.'}</div>
      <div className="mt-auto rounded-2xl border border-[#CDA8C9] bg-[#FFFDF4] p-4"><div className="mb-2 flex items-center gap-2 text-xs font-semibold text-[#290044]"><CircleHelp size={14} className="text-[#290044]"/>Mode démonstration</div><p className="text-[10px] leading-4 text-[#695D70]">Les réponses simulées et les données analytiques sont signalées à l’écran.</p></div>
    </aside>
    <main className="min-h-[calc(100vh-65px)] lg:ml-[250px]">
      <div className="workspace-crumb flex h-12 items-center gap-2 border-b border-[#D6C99A] px-5 text-[11px] text-[#695D70] sm:px-8 lg:px-10"><span>ETICS Workspace</span><ChevronRight size={13}/><span className="text-[#695D70]">{screen === 'matching' ? 'Appariement des CG' : items.find(item => item.id === active)?.label}</span></div>
      <div className="mx-auto max-w-[1600px] px-4 py-7 pb-24 sm:px-7 sm:py-9 lg:px-10">{children}</div>
    </main>
    <nav className="fixed bottom-0 left-0 right-0 z-30 grid grid-cols-3 border-t border-[#D6C99A] bg-[#EEE3B0]/95 p-1 backdrop-blur-xl lg:hidden">{items.map(navItem)}</nav>
  </div>;
}
