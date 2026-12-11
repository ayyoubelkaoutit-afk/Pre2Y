import React, { useState, useEffect } from 'react';
import Navbar from './components/Navbar';
import PipelineDrawer, { PIPELINE_STEPS } from './components/PipelineDrawer';
import UploadSetupTab from './components/UploadSetupTab';
import OverviewDistributionsTab from './components/OverviewDistributionsTab';
import MissingValuesTab from './components/MissingValuesTab';
import DuplicatesTab from './components/DuplicatesTab';
import OutliersTab from './components/OutliersTab';
import CorrelationTab from './components/CorrelationTab';
import EncodingTab from './components/EncodingTab';
import FeatureEngineeringTab from './components/FeatureEngineeringTab';
import ScalingTab from './components/ScalingTab';
import ImbalanceTab from './components/ImbalanceTab';
import CrossValidationTab from './components/CrossValidationTab';
import HistoryExportTab from './components/HistoryExportTab';
import BeforeAfterModal from './components/BeforeAfterModal';
import ArtBackground from './components/ArtBackground';
import { api } from './services/api';
import { CheckCircle, XCircle } from 'lucide-react';

export default function App() {
  const [activeTab, setActiveTab] = useState('upload');
  const [overview, setOverview] = useState(null);
  const [sampleRows, setSampleRows] = useState(null);
  const [historyData, setHistoryData] = useState({ history: [], can_undo: false, can_redo: false, total_steps: 0 });
  const [completedSteps, setCompletedSteps] = useState([]);
  
  const [isUploading, setIsUploading] = useState(false);
  const [loadingAction, setLoadingAction] = useState(false);
  const [refreshTrigger, setRefreshTrigger] = useState(0);

  // Notification Toast
  const [notification, setNotification] = useState(null);

  // Preview Modal State
  const [modalState, setModalState] = useState({
    isOpen: false,
    title: '',
    subtitle: '',
    previewData: null,
    actionType: '',
    payload: null,
    isApplying: false
  });

  const notify = (msg, type = 'success') => {
    setNotification({ msg, type });
    setTimeout(() => setNotification(null), 4000);
  };

  useEffect(() => {
    loadInitialState();
  }, [refreshTrigger]);

  const loadInitialState = async () => {
    try {
      const res = await api.getOverview();
      if (res.data.loaded) {
        setOverview(res.data.overview);
        const [sampleRes, histRes] = await Promise.all([
          api.getSampleRows(12),
          api.getHistory()
        ]);
        setSampleRows(sampleRes.data);
        setHistoryData(histRes.data);
        setCompletedSteps((prev) => Array.from(new Set([...prev, 'upload'])));
      }
    } catch (err) {
      console.error('Erreur lors du chargement de l\'état initial:', err);
    }
  };

  // Suivi automatique des étapes terminées ou visitées
  const handleSelectTab = (tabId) => {
    setActiveTab(tabId);
    setCompletedSteps((prev) => Array.from(new Set([...prev, activeTab])));
  };

  const handleUpload = async (file) => {
    setIsUploading(true);
    try {
      const res = await api.uploadDataset(file);
      setOverview(res.data.overview);
      setCompletedSteps((prev) => Array.from(new Set([...prev, 'upload'])));
      setRefreshTrigger((prev) => prev + 1);
      notify(res.data.message);
      // Reste sur l'onglet Ingestion et Cible pour permettre la configuration de la cible
    } catch (err) {
      notify(err.response?.data?.detail || 'Échec de l\'importation du fichier', 'error');
    } finally {
      setIsUploading(false);
    }
  };

  const handleLoadDemo = async () => {
    setIsUploading(true);
    try {
      const res = await api.loadDemo();
      setOverview(res.data.overview);
      setCompletedSteps((prev) => Array.from(new Set([...prev, 'upload'])));
      setRefreshTrigger((prev) => prev + 1);
      notify(res.data.message);
      setActiveTab('overview');
    } catch (err) {
      notify(err.response?.data?.detail || 'Échec du chargement de la démo', 'error');
    } finally {
      setIsUploading(false);
    }
  };

  const handleUpdateLearningMode = async (taskType, targetColumn) => {
    try {
      const res = await api.updateLearningMode(taskType, targetColumn);
      setOverview(res.data.overview);
      notify(res.data.message);
    } catch (err) {
      notify(err.response?.data?.detail || 'Échec de la mise à jour de la configuration', 'error');
    }
  };

  const handleOpenPreview = (modalConfig) => {
    setModalState({
      isOpen: true,
      title: modalConfig.title,
      subtitle: modalConfig.subtitle,
      previewData: modalConfig.previewData,
      actionType: modalConfig.actionType,
      payload: modalConfig.payload,
      isApplying: false
    });
  };

  const handleConfirmModal = async () => {
    const { actionType, payload } = modalState;
    setModalState((prev) => ({ ...prev, isApplying: true }));

    try {
      let res;
      if (actionType === 'missing') {
        res = await api.applyMissing(payload.feature, payload.method, payload.customValue, payload.kNeighbors);
        setCompletedSteps((prev) => Array.from(new Set([...prev, 'missing'])));
      } else if (actionType === 'duplicates') {
        res = await api.applyDuplicates(payload.subsetColumns, payload.strategy);
        setCompletedSteps((prev) => Array.from(new Set([...prev, 'duplicates'])));
      } else if (actionType === 'duplicate_columns') {
        res = await api.applyDuplicateColumns(payload.columns);
        setCompletedSteps((prev) => Array.from(new Set([...prev, 'duplicates'])));
      } else if (actionType === 'outlier') {
        res = await api.applyOutliers(payload.feature, payload.treatment, payload.method, payload.iqrMultiplier, payload.zThreshold);
        setCompletedSteps((prev) => Array.from(new Set([...prev, 'outliers'])));
      } else if (actionType === 'encoding') {
        res = await api.applyEncoding(payload.feature, payload.method, payload.dropFirst);
        setCompletedSteps((prev) => Array.from(new Set([...prev, 'encoding'])));
      } else if (actionType === 'scaling') {
        res = await api.applyScaling(payload.column, payload.method);
        setCompletedSteps((prev) => Array.from(new Set([...prev, 'scaling'])));
      } else if (actionType === 'feature_engineering') {
        res = await api.applyFeatureEngineering(payload.operation, payload.columns, payload.params);
        setCompletedSteps((prev) => Array.from(new Set([...prev, 'feature_engineering'])));
      } else if (actionType === 'imbalance') {
        res = await api.applyImbalance(payload.method, payload.samplingStrategy, payload.kNeighbors);
        setCompletedSteps((prev) => Array.from(new Set([...prev, 'imbalance'])));
      }

      setOverview(res.data.overview);
      setRefreshTrigger((prev) => prev + 1);
      setModalState((prev) => ({ ...prev, isOpen: false, isApplying: false }));
      notify(res.data.message);
    } catch (err) {
      notify(err.response?.data?.detail || 'Échec de l\'application de la transformation', 'error');
      setModalState((prev) => ({ ...prev, isApplying: false }));
    }
  };

  const handleUndo = async () => {
    setLoadingAction(true);
    try {
      const res = await api.undo();
      setOverview(res.data.overview);
      setRefreshTrigger((prev) => prev + 1);
      notify(res.data.message);
    } catch (err) {
      notify(err.response?.data?.detail || 'Échec de l\'annulation', 'error');
    } finally {
      setLoadingAction(false);
    }
  };

  const handleRedo = async () => {
    setLoadingAction(true);
    try {
      const res = await api.redo();
      setOverview(res.data.overview);
      setRefreshTrigger((prev) => prev + 1);
      notify(res.data.message);
    } catch (err) {
      notify(err.response?.data?.detail || 'Échec du rétablissement', 'error');
    } finally {
      setLoadingAction(false);
    }
  };

  const handleReset = async () => {
    if (!window.confirm('Voulez-vous vraiment réinitialiser toutes les transformations et revenir au jeu de données d\'origine ?')) return;
    setLoadingAction(true);
    try {
      const res = await api.reset();
      setOverview(res.data.overview);
      setCompletedSteps(['upload']);
      setRefreshTrigger((prev) => prev + 1);
      notify(res.data.message);
    } catch (err) {
      notify(err.response?.data?.detail || 'Échec de la réinitialisation', 'error');
    } finally {
      setLoadingAction(false);
    }
  };

  const isLoaded = Boolean(overview && overview.rows > 0);

  return (
    <div className="relative min-h-screen text-slate-800 font-sans selection:bg-[#0A2472] selection:text-white">
      {/* Layer 0 à 4 : Fond Canvas Grain & Diffusion Radiale Bleue */}
      <ArtBackground />
      
      {/* En-tête supérieur compact & nettoyé (Hauteur 64px, z-40) */}
      <Navbar
        overview={overview}
        historyData={historyData}
        onUndo={handleUndo}
        onRedo={handleRedo}
        onReset={handleReset}
        loadingAction={loadingAction}
      />

      {/* Menu Pipeline Latéral Gauche & Déclencheur sous le Logo (z-45 & z-50) */}
      <PipelineDrawer
        activeTab={activeTab}
        onSelectTab={handleSelectTab}
        isLoaded={isLoaded}
        completedSteps={completedSteps}
        overview={overview}
      />

      {/* Espace de travail de premier plan (Layer 5, z-10) */}
      <main className="relative z-10 w-full min-h-screen pt-[132px] pb-16 px-4 sm:px-6 lg:px-8 max-w-[1600px] mx-auto">
        {activeTab === 'upload' && (
          <UploadSetupTab
            overview={overview}
            onUpload={handleUpload}
            onLoadDemo={handleLoadDemo}
            onUpdateLearningMode={handleUpdateLearningMode}
            sampleRows={sampleRows}
            isUploading={isUploading}
          />
        )}

        {activeTab === 'overview' && (
          <OverviewDistributionsTab overview={overview} />
        )}

        {activeTab === 'missing' && (
          <MissingValuesTab
            onOpenPreview={handleOpenPreview}
            refreshTrigger={refreshTrigger}
          />
        )}

        {activeTab === 'duplicates' && (
          <DuplicatesTab
            overview={overview}
            onOpenPreview={handleOpenPreview}
            refreshTrigger={refreshTrigger}
          />
        )}

        {activeTab === 'outliers' && (
          <OutliersTab
            overview={overview}
            onOpenPreview={handleOpenPreview}
            refreshTrigger={refreshTrigger}
          />
        )}

        {activeTab === 'encoding' && (
          <EncodingTab
            overview={overview}
            onOpenPreview={handleOpenPreview}
            refreshTrigger={refreshTrigger}
          />
        )}

        {activeTab === 'feature_engineering' && (
          <FeatureEngineeringTab
            overview={overview}
            onOpenPreview={handleOpenPreview}
            refreshTrigger={refreshTrigger}
          />
        )}

        {activeTab === 'scaling' && (
          <ScalingTab
            overview={overview}
            onOpenPreview={handleOpenPreview}
            refreshTrigger={refreshTrigger}
          />
        )}

        {activeTab === 'imbalance' && (
          <ImbalanceTab
            overview={overview}
            onOpenPreview={handleOpenPreview}
            refreshTrigger={refreshTrigger}
            onNavigateTab={handleSelectTab}
          />
        )}

        {activeTab === 'correlation' && (
          <CorrelationTab overview={overview} />
        )}

        {activeTab === 'validation' && (
          <CrossValidationTab
            overview={overview}
            refreshTrigger={refreshTrigger}
          />
        )}

        {activeTab === 'history' && (
          <HistoryExportTab
            overview={overview}
            historyData={historyData}
            onUndo={handleUndo}
            onRedo={handleRedo}
            onReset={handleReset}
            loadingAction={loadingAction}
          />
        )}
      </main>

      {/* Barre d'état inférieure fine et élégante */}
      <footer className="fixed bottom-0 left-0 right-0 z-30 h-7 px-5 bg-white/80 backdrop-blur-md border-t border-[#CBD5E1] flex items-center justify-between text-[10.5px] font-mono text-slate-500">
        <div className="flex items-center space-x-2">
          <span className={`w-2 h-2 rounded-full ${isLoaded ? 'bg-emerald-500' : 'bg-amber-400'}`} />
          <span className="font-semibold text-slate-700">
            {isLoaded ? `PIPELINE ACTIF · ${overview.filename || 'JEU DE DONNÉES'}` : 'EN ATTENTE D\'IMPORTATION'}
          </span>
        </div>
        <div className="tracking-widest uppercase font-bold text-slate-400">
          PRE2Y · ARCHITECTURE AUDIT & PRÉTRAITEMENT
        </div>
      </footer>

      {/* Dialogue modal de confirmation avant/après */}
      <BeforeAfterModal
        isOpen={modalState.isOpen}
        onClose={() => setModalState((prev) => ({ ...prev, isOpen: false }))}
        onConfirm={handleConfirmModal}
        title={modalState.title}
        subtitle={modalState.subtitle}
        previewData={modalState.previewData}
        isApplying={modalState.isApplying}
      />

      {/* Notification Toast */}
      {notification && (
        <div className="fixed bottom-10 right-6 z-[60] animate-in fade-in slide-in-from-bottom-2 duration-200">
          <div className={`px-4 py-3 flex items-center space-x-2.5 text-xs font-mono font-bold uppercase tracking-wider rounded-lg border shadow-xl ${
            notification.type === 'error'
              ? 'bg-white border-rose-500 text-rose-600'
              : 'bg-white border-[#0A2472] text-[#0A2472]'
          }`}>
            {notification.type === 'error' ? (
              <XCircle className="w-4 h-4 text-rose-500 shrink-0" />
            ) : (
              <CheckCircle className="w-4 h-4 text-[#0A2472] shrink-0" />
            )}
            <span>{notification.msg}</span>
          </div>
        </div>
      )}
    </div>
  );
}
