import { useEffect, useMemo, useState } from 'react';
import { Activity, BarChart3, PieChart as PieIcon, RefreshCw } from 'lucide-react';
import { Bar, BarChart, CartesianGrid, Cell, Pie, PieChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { getAnalytics } from '../api/client.js';
import { demoAnalytics } from '../demoData.js';
import { ErrorBanner } from './ErrorBanner.jsx';

const insurers = ['Tous', 'AXA', 'Allianz', 'Generali', 'MAIF'];
const products = ['Tous', 'Habitation', 'Auto', 'Santé', 'Vie'];
const criteriaOrder = ['T01', 'T02', 'T03', 'T04', 'T05', 'T06'];
const criteriaLabels = { T01: 'Transparence', T02: 'Équité', T03: 'Abusif', T04: 'Vulnérabilité', T05: 'Données', T06: 'Discrimination' };
const donutColors = ['#290044', '#290044', '#A8C9B0', '#E8C88A', '#CDA8C9', '#500071'];
const chartTooltip = { background: '#FFFFFF', border: '1px solid #D6C99A', borderRadius: 12, color: '#290044', fontSize: 12, boxShadow: '0 4px 12px rgba(45,0,0,.08)' };

function rowsFor(data, ...keys) {
  for (const key of keys) if (Array.isArray(data?.[key])) return data[key];
  return [];
}

function metric(row, ...keys) {
  const value = keys.map(key => row?.[key]).find(value => value !== undefined && value !== null && value !== '');
  if (value === undefined) return null;
  const parsed = Number(value);
  return Number.isFinite(parsed) ? parsed : null;
}

export function DashboardBI({ cpId }) {
  const [assureur, setAssureur] = useState('Tous');
  const [produit, setProduit] = useState('Tous');
  const [analytics, setAnalytics] = useState(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState('');
  const [reload, setReload] = useState(0);
  const [isFallback, setIsFallback] = useState(false);

  useEffect(() => {
    let active = true;
    setIsLoading(true);
    setError('');
    getAnalytics().then(result => {
      if (!active) return;
      setAnalytics(result);
      setIsFallback(result?.mode === 'demo');
      setIsLoading(false);
    }).catch(reason => {
      if (!active) return;
      setAnalytics(demoAnalytics);
      setIsFallback(true);
      setError('API indisponible : affichage des statistiques locales de démonstration.');
      setIsLoading(false);
    });
    return () => { active = false; };
  }, [reload]);

  const chartData = useMemo(() => {
    if (!analytics) return { insurers: [], criteria: [], themes: [] };
    const matches = row => (assureur === 'Tous' || (row.assureur ?? row.insurer) === assureur)
      && (produit === 'Tous' || (row.produit ?? row.theme ?? row.product) === produit);
    const insurerRows = rowsFor(analytics, 'clauses_par_assureur', 'clauses_prioritaires_par_assureur', 'clauses_by_insurer').filter(matches);
    const criteriaRows = rowsFor(analytics, 'signaux_par_critere', 'signaux_par_critères', 'criteria_signals').filter(matches);
    const themeRows = rowsFor(analytics, 'anomalies_par_theme', 'anomalies_par_thème', 'anomalies_by_theme').filter(matches);

    let invalidRows = false;
    const insurerMap = new Map();
    insurerRows.forEach(row => {
      const key = row.assureur ?? row.insurer;
      const priorityCount = metric(row, 'prioritaires', 'clauses_prioritaires', 'nb_clauses_prioritaires');
      const totalCount = metric(row, 'total', 'clauses_totales', 'nb_clauses_totales');
      if (!key || priorityCount === null || totalCount === null) { invalidRows = true; return; }
      const aggregate = insurerMap.get(key) ?? { assureur: key, prioritaires: 0, total: 0 };
      aggregate.prioritaires += priorityCount;
      aggregate.total += totalCount;
      insurerMap.set(key, aggregate);
    });
    const insurersData = [...insurerMap.values()].map(row => ({ ...row, proportion: row.total ? Math.round(row.prioritaires / row.total * 1000) / 10 : 0 }));

    const criteriaMap = new Map();
    criteriaRows.forEach(row => {
      const key = row.critere ?? row.criterion ?? row.code_critere;
      const yesCount = metric(row, 'oui', 'signaux_oui', 'nombre_oui', 'count');
      if (!key || yesCount === null) { invalidRows = true; return; }
      const aggregate = criteriaMap.get(key) ?? { critere: key, label: row.label ?? criteriaLabels[key] ?? key, oui: 0 };
      aggregate.oui += yesCount;
      criteriaMap.set(key, aggregate);
    });
    const criteriaData = [...criteriaMap.values()].sort((a, b) => criteriaOrder.indexOf(a.critere) - criteriaOrder.indexOf(b.critere));

    const themeMap = new Map();
    themeRows.forEach(row => {
      const key = row.theme ?? row.produit ?? row.product;
      const anomalyCount = metric(row, 'anomalies', 'nb_anomalies', 'count');
      if (!key || anomalyCount === null) { invalidRows = true; return; }
      const aggregate = themeMap.get(key) ?? { theme: key, anomalies: 0 };
      aggregate.anomalies += anomalyCount;
      themeMap.set(key, aggregate);
    });
    return { insurers: insurersData, criteria: criteriaData, themes: [...themeMap.values()], invalidRows };
  }, [analytics, assureur, produit]);

  return <section className="min-w-0">
    <div className="mb-4 flex flex-wrap items-end justify-between gap-3"><div><div className="mb-2 flex items-center gap-2 text-[11px] font-bold uppercase tracking-[.16em] text-[#290044]"><Activity size={14}/>Vue décisionnelle{isFallback && <span className="rounded-full bg-[#290044] px-2 py-0.5 text-[9px] text-white">Mode démo</span>}</div><h2 className="font-display text-xl font-bold text-[#290044]">Indicateurs de toxicité</h2><p className="mt-1 text-xs text-[#695D70]">{cpId ? `Analyse liée au contrat ${cpId}` : 'Statistiques agrégées des contrats analysés'}</p></div><button onClick={() => setReload(value => value + 1)} disabled={isLoading} className="flex items-center gap-2 rounded-lg border border-[#D6C99A] bg-white px-3 py-2 text-xs font-semibold text-[#695D70] hover:bg-[#FFFDF4] disabled:opacity-50"><RefreshCw size={13} className={isLoading ? 'animate-spin' : ''}/>Actualiser</button></div>
    <div className="glass mb-4 flex flex-wrap items-center gap-3 rounded-2xl p-4"><label className="flex items-center gap-2 text-xs font-semibold text-[#695D70]">Assureur<select value={assureur} onChange={event => setAssureur(event.target.value)} className="rounded-lg border border-[#D6C99A] bg-[#FFFDF4] px-3 py-2 text-xs text-[#290044] outline-none focus:border-[#CDA8C9]">{insurers.map(value => <option key={value}>{value}</option>)}</select></label><label className="flex items-center gap-2 text-xs font-semibold text-[#695D70]">Produit / thème<select value={produit} onChange={event => setProduit(event.target.value)} className="rounded-lg border border-[#D6C99A] bg-[#FFFDF4] px-3 py-2 text-xs text-[#290044] outline-none focus:border-[#CDA8C9]">{products.map(value => <option key={value}>{value}</option>)}</select></label></div>
    {error && <ErrorBanner message={error} className="mb-4"/>}
    {isLoading ? <div className="glass flex min-h-56 items-center justify-center gap-3 rounded-2xl"><span className="h-5 w-5 animate-spin rounded-full border-2 border-[#D6C99A] border-t-[#290044]"/><span className="text-sm text-[#695D70]">Chargement des statistiques…</span></div> : chartData.invalidRows ? <div className="glass rounded-2xl p-8 text-center text-sm text-[#695D70]">Le format des statistiques retournées par l’API est incomplet. Les graphiques ne sont pas calculés.</div> : !chartData.insurers.length && !chartData.criteria.length && !chartData.themes.length ? <div className="glass rounded-2xl p-8 text-center text-sm text-[#695D70]">L’API n’a retourné aucune statistique pour ces filtres.</div> : <>
      <div className="mb-4 grid gap-3 sm:grid-cols-3"><SummaryMetric label="Clauses prioritaires" value={chartData.insurers.reduce((sum, row) => sum + row.prioritaires, 0)}/><SummaryMetric label="Clauses évaluées" value={chartData.insurers.reduce((sum, row) => sum + row.total, 0)}/><SummaryMetric label="Signaux T01–T06" value={chartData.criteria.reduce((sum, row) => sum + row.oui, 0)}/></div>
      <div className="grid gap-4 2xl:grid-cols-2">
      <ChartCard icon={<BarChart3 size={16}/>} title="Clauses prioritaires par assureur" subtitle="Proportion des clauses à risque parmi les clauses évaluées"><div className="h-[240px]"><ResponsiveContainer width="100%" height="100%"><BarChart data={chartData.insurers} margin={{ top: 8, right: 8, left: -20, bottom: 0 }}><defs><linearGradient id="riskBars" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stopColor="#500071"/><stop offset="100%" stopColor="#290044"/></linearGradient></defs><CartesianGrid stroke="#D6C99A" vertical={false}/><XAxis dataKey="assureur" tick={{ fill: '#695D70', fontSize: 10 }} axisLine={false} tickLine={false}/><YAxis unit="%" tick={{ fill: '#695D70', fontSize: 10 }} axisLine={false} tickLine={false}/><Tooltip contentStyle={chartTooltip} formatter={(value, name) => [`${value}%`, name]}/><Bar dataKey="proportion" name="Prioritaires" fill="url(#riskBars)" radius={[5,5,0,0]} maxBarSize={38}/></BarChart></ResponsiveContainer></div></ChartCard>
      <ChartCard icon={<BarChart3 size={16}/>} title="Signaux par critère T01–T06" subtitle="Nombre de signaux évalués OUI"><div className="h-[240px]"><ResponsiveContainer width="100%" height="100%"><BarChart data={chartData.criteria} margin={{ top: 8, right: 8, left: -20, bottom: 0 }}><defs><linearGradient id="criteriaBars" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stopColor="#500071"/><stop offset="100%" stopColor="#290044"/></linearGradient></defs><CartesianGrid stroke="#D6C99A" vertical={false}/><XAxis dataKey="critere" tickFormatter={key => `${key} ${criteriaLabels[key] ?? ''}`} interval={0} tick={{ fill: '#695D70', fontSize: 9 }} axisLine={false} tickLine={false}/><YAxis allowDecimals={false} tick={{ fill: '#695D70', fontSize: 10 }} axisLine={false} tickLine={false}/><Tooltip contentStyle={chartTooltip} labelFormatter={key => `${key} · ${criteriaLabels[key] ?? ''}`}/><Bar dataKey="oui" name="Signaux OUI" fill="url(#criteriaBars)" radius={[5,5,0,0]} maxBarSize={32}/></BarChart></ResponsiveContainer></div></ChartCard>
      <ChartCard icon={<PieIcon size={16}/>} title="Anomalies par thème" subtitle="Répartition Habitation, Auto, Santé et Vie"><div className="flex h-[240px] items-center justify-center gap-4"><div className="h-[220px] w-[220px] max-w-[60%]"><ResponsiveContainer width="100%" height="100%"><PieChart><Pie data={chartData.themes} dataKey="anomalies" nameKey="theme" innerRadius={54} outerRadius={86} paddingAngle={3} stroke="#fff" strokeWidth={2}>{chartData.themes.map((entry, index) => <Cell key={entry.theme} fill={donutColors[index % donutColors.length]}/>)}</Pie><Tooltip contentStyle={chartTooltip}/></PieChart></ResponsiveContainer></div><div className="space-y-2">{chartData.themes.map((entry, index) => <div key={entry.theme} className="flex items-center gap-2 text-xs text-[#695D70]"><span className="h-2.5 w-2.5 rounded-full" style={{ background: donutColors[index % donutColors.length] }}/>{entry.theme}<strong className="ml-auto pl-3 text-[#290044]">{entry.anomalies}</strong></div>)}</div></div></ChartCard>
      </div>
    </>}
  </section>;
}

function ChartCard({ icon, title, subtitle, children }) { return <article className="glass min-w-0 rounded-2xl p-4 sm:p-5"><div className="mb-3 flex items-start gap-2"><span className="mt-0.5 text-[#290044]">{icon}</span><div><h3 className="text-sm font-semibold text-[#290044]">{title}</h3><p className="mt-1 text-[10px] leading-4 text-[#695D70]">{subtitle}</p></div></div>{children}</article>; }
function SummaryMetric({ label, value }) { return <div className="glass rounded-xl p-4"><div className="text-[11px] text-[#695D70]">{label}</div><div className="mt-1 font-display text-2xl font-bold text-[#290044]">{value}</div></div>; }
