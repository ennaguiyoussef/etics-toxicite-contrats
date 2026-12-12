import { useRef, useState } from 'react';
import { AnimatePresence, motion, useReducedMotion } from 'framer-motion';
import { AppShell } from './components/AppShell.jsx';
import { DashboardBI } from './components/DashboardBI.jsx';
import { ErrorBanner } from './components/ErrorBanner.jsx';
import { HomeOverview } from './components/HomeOverview.jsx';
import { Step1Depot } from './components/Step1Depot.jsx';
import { Step2SelectionCG } from './components/Step2SelectionCG.jsx';
import { Step3Rapport } from './components/Step3Rapport.jsx';
import { associateCg, uploadCp } from './api/client.js';

const initialWorkflow = {
  step: 'depot', screen: 'overview', file: null, cp: null, selectedCgId: null,
  rapportId: null, isLoading: false, error: '', demoMode: false,
};

export default function App() {
  const [workflow, setWorkflow] = useState(initialWorkflow);
  const requestInProgress = useRef(false);
  const reduceMotion = useReducedMotion();

  async function handleCpSubmit(file) {
    if (requestInProgress.current) return;
    requestInProgress.current = true;
    setWorkflow(current => ({ ...current, file, error: '', isLoading: true }));
    try {
      const cp = await uploadCp(file);
      if (!cp?.cp_id) throw new Error('La réponse API ne contient pas cp_id.');
      const needsCg = cp.statut === 'cg_requise';
      const reportId = cp.rapport_id ?? cp.report_id;
      if (!needsCg && !reportId) throw new Error('La réponse API ne signale ni CG requise ni rapport prêt.');
      setWorkflow(current => ({ ...current, cp, step: needsCg ? 'selection' : 'rapport', screen: 'flow', rapportId: reportId ?? null, demoMode: cp.mode === 'demo', isLoading: false }));
    } catch (error) {
      setWorkflow(current => ({ ...current, isLoading: false, error: error.message || 'Erreur lors de l’envoi du document.' }));
    } finally { requestInProgress.current = false; }
  }

  async function handleStartAnalysis(selectedCgId) {
    if (!workflow.cp || requestInProgress.current || !selectedCgId) return;
    requestInProgress.current = true;
    setWorkflow(current => ({ ...current, error: '', isLoading: true, selectedCgId }));
    try {
      const result = await associateCg(workflow.cp.cp_id, selectedCgId);
      const rapportId = result.rapport_id ?? result.report_id;
      if (!rapportId) throw new Error('L’API n’a pas retourné de rapport_id.');
      setWorkflow(current => ({ ...current, step: 'rapport', screen: 'flow', rapportId, demoMode: current.demoMode || result.mode === 'demo', isLoading: false }));
    } catch (error) {
      setWorkflow(current => ({ ...current, isLoading: false, error: error.message || 'Impossible de lancer l’analyse. Vérifiez la connexion à l’API, puis réessayez.' }));
    } finally { requestInProgress.current = false; }
  }

  function navigate(target) {
    if (target === 'overview') { setWorkflow(current => ({ ...current, screen: 'overview', error: '' })); return; }
    if (target === 'upload') { setWorkflow({ ...initialWorkflow, step: 'depot', screen: 'flow' }); return; }
    if (target === 'dashboard') { setWorkflow(current => ({ ...current, screen: 'dashboard', error: '' })); return; }
    if (target === 'report' && workflow.rapportId) setWorkflow(current => ({ ...current, screen: 'flow', step: 'rapport', error: '' }));
  }

  const shellScreen = workflow.screen === 'overview' || workflow.screen === 'dashboard'
    ? workflow.screen
    : workflow.step === 'selection' ? 'matching' : workflow.step === 'rapport' ? 'report' : 'upload';
  let content;
  if (workflow.screen === 'overview') content = <HomeOverview cp={workflow.cp} rapportId={workflow.rapportId} onNavigate={navigate}/>;
  else if (workflow.screen === 'dashboard') content = <DashboardBI cpId={workflow.cp?.cp_id}/>;
  else if (workflow.step === 'selection') content = <Step2SelectionCG cp={workflow.cp} isLoading={workflow.isLoading} onBack={() => setWorkflow(current => ({ ...current, step: 'depot', error: '' }))} onConfirm={handleStartAnalysis}/>;
  else if (workflow.step === 'rapport' && workflow.rapportId) content = <Step3Rapport rapportId={workflow.rapportId} cpId={workflow.cp?.cp_id} onBack={() => setWorkflow(current => ({ ...current, screen: 'flow', step: 'selection' }))}/>;
  else content = <Step1Depot initialFile={workflow.file} onSubmit={handleCpSubmit} isLoading={workflow.isLoading}/>;

  const viewKey = workflow.screen === 'dashboard' || workflow.screen === 'overview' ? workflow.screen : workflow.step;
  const transition = reduceMotion ? { duration: 0 } : { duration: .2, ease: 'easeOut' };
  return <AppShell screen={shellScreen} onNavigate={navigate} canOpenReport={Boolean(workflow.rapportId)} cpLabel={workflow.cp?.filename}>
    <AnimatePresence mode="wait"><motion.div key={viewKey} initial={reduceMotion ? false : { opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} exit={reduceMotion ? undefined : { opacity: 0, y: -6 }} transition={transition}>
      {workflow.error && <div className={`mx-auto mb-5 max-w-6xl ${workflow.step === 'depot' ? 'sticky top-[84px] z-20' : ''}`}><ErrorBanner message={workflow.error} onDismiss={() => setWorkflow(current => ({ ...current, error: '' }))}/></div>}
      {content}
    </motion.div></AnimatePresence>
  </AppShell>;
}
