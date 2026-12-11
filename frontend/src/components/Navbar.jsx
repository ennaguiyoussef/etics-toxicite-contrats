import { Sparkles, WandSparkles } from 'lucide-react';

export function Navbar() {
  return <header className="sticky top-0 z-40 border-b border-[#D6C99A]/80 bg-[#EEE3B0]/90 px-4 py-3 backdrop-blur-xl sm:px-7 lg:px-10">
    <div className="mx-auto flex max-w-[1600px] items-center justify-between gap-4">
      <a href="#top" className="group flex items-center gap-3" aria-label="ETICS accueil">
        <span className="grid h-10 w-10 place-items-center rounded-xl bg-gradient-to-br from-[#290044] to-[#8A2A78] text-white shadow-md"><WandSparkles size={19}/></span>
        <span><span className="flex items-center gap-2 font-display text-sm font-extrabold tracking-[.18em] text-[#290044]">ETICS <span className="rounded-full border border-[#8A2A78]/20 bg-white/70 px-2 py-0.5 text-[8px] tracking-[.1em] text-[#500071]">AI POWERED</span></span><span className="mt-0.5 block text-[9px] tracking-wide text-[#695D70]">Contract Intelligence Suite</span></span>
      </a>
      <div className="inline-flex items-center gap-2 rounded-full border border-[#8A2A78]/20 bg-white/70 px-3 py-2 text-[10px] font-semibold text-[#500071]"><Sparkles size={13}/>Espace de démonstration</div>
    </div>
  </header>;
}
