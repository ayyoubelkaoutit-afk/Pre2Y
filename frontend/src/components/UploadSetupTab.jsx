import React, { useState, useEffect } from 'react';
import {
  UploadCloud,
  CheckCircle2,
  FileSpreadsheet,
  RefreshCw,
  RotateCcw,
  Check,
} from 'lucide-react';
import { api } from '../services/api';
import CustomSelect from './CustomSelect';

// ─── All 8 academic semantic type labels (must match backend SEMANTIC_TYPES) ───
const SEMANTIC_TYPES = [
  'Numérique continu',
  'Numérique discret',
  'Catégorielle nominale',
  'Catégorielle ordinale',
  'Textuelle',
  'Temporelle',
  'Multimédia',
  'Identifiant',
];

export default function UploadSetupTab({
  overview,
  onUpload,
  onUpdateLearningMode,
  sampleRows,
  isUploading,
}) {
  const [selectedTaskType, setSelectedTaskType] = useState(overview?.task_type || 'supervised');
  const [selectedTarget, setSelectedTarget] = useState(overview?.target_column || '');
  const [isUpdatingMode, setIsUpdatingMode] = useState(false);
  const [dragActive, setDragActive] = useState(false);

  // Semantic type state:
  // savedOverrides: confirmed overrides { [col]: semanticType }
  // pendingSemanticOverrides: local modifications awaiting save { [col]: semanticType | null }
  const [savedOverrides, setSavedOverrides] = useState({});
  const [pendingSemanticOverrides, setPendingSemanticOverrides] = useState({});
  const [isSavingTypes, setIsSavingTypes] = useState(false);

  // Floating Toast notification state: null | { type: 'config' | 'semantic', message: string }
  const [toast, setToast] = useState(null);

  useEffect(() => {
    if (!toast) return;
    const timer = setTimeout(() => {
      setToast(null);
    }, 3000);
    return () => clearTimeout(timer);
  }, [toast]);

  const handleFileChange = (e) => {
    if (e.target.files && e.target.files[0]) {
      onUpload(e.target.files[0]);
      setSavedOverrides({});
      setPendingSemanticOverrides({});
      setToast(null);
    }
  };

  const handleDrop = (e) => {
    e.preventDefault();
    setDragActive(false);
    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      onUpload(e.dataTransfer.files[0]);
      setSavedOverrides({});
      setPendingSemanticOverrides({});
      setToast(null);
    }
  };

  // Top Card: Save ONLY ML configuration (task_type and target_column)
  const handleSaveMode = async () => {
    setIsUpdatingMode(true);
    try {
      await onUpdateLearningMode(
        selectedTaskType,
        selectedTaskType === 'supervised' ? selectedTarget : null
      );
      setToast({
        type: 'config',
        message: 'Configuration Machine Learning enregistrée avec succès'
      });
    } catch (err) {
      console.error('Erreur lors de l\'enregistrement de la configuration:', err);
    } finally {
      setIsUpdatingMode(false);
    }
  };

  const semanticTypes = overview?.semantic_types || {};

  // Track pending change when user selects a type from the column header dropdown
  const handleTypeChange = (col, newType) => {
    const sem = semanticTypes[col] || {};
    const currentSavedType = savedOverrides[col] !== undefined
      ? savedOverrides[col]
      : (sem.semantic_type || '');

    setPendingSemanticOverrides((prev) => {
      const next = { ...prev };
      if (newType === currentSavedType) {
        delete next[col];
      } else {
        next[col] = newType;
      }
      return next;
    });
  };

  // Track pending change to restore auto-detected type
  const handleResetType = (col) => {
    const sem = semanticTypes[col] || {};
    const wasOverridden = sem.is_manual_override || savedOverrides[col] !== undefined;

    setPendingSemanticOverrides((prev) => {
      const next = { ...prev };
      if (wasOverridden) {
        next[col] = null; // null instructs backend to remove the manual override
      } else {
        delete next[col];
      }
      return next;
    });
  };

  const hasPendingChanges = Object.keys(pendingSemanticOverrides).length > 0;

  // Bottom Card: Save ONLY Semantic Types
  const handleSaveSemanticTypes = async () => {
    if (!hasPendingChanges || isSavingTypes) return;
    setIsSavingTypes(true);
    try {
      await api.overrideSemanticTypes(pendingSemanticOverrides);
      setSavedOverrides((prev) => {
        const next = { ...prev };
        for (const [col, val] of Object.entries(pendingSemanticOverrides)) {
          if (val === null) {
            delete next[col];
          } else {
            next[col] = val;
          }
        }
        return next;
      });
      setPendingSemanticOverrides({});
      setToast({
        type: 'semantic',
        message: 'Types sémantiques enregistrés avec succès'
      });
    } catch (err) {
      console.error('Erreur lors de l\'enregistrement des types sémantiques:', err);
    } finally {
      setIsSavingTypes(false);
    }
  };

  const isLoaded = overview && overview.rows > 0;
  const targetAnalysis = overview?.target_analysis;

  return (
    <div className="space-y-8">

      {/* ── Top grid: Upload + Pipeline cards ─────────────────────────── */}
      <div
        className="grid gap-6"
        style={{ gridTemplateColumns: 'minmax(0, 1.35fr) minmax(0, 1fr)', maxWidth: '100%' }}
      >
        {/* Upload zone */}
        <div
          onDragOver={(e) => { e.preventDefault(); setDragActive(true); }}
          onDragLeave={() => setDragActive(false)}
          onDrop={handleDrop}
          className={`border border-slate-300 flex flex-col justify-between text-center transition-all ${
            dragActive ? 'border-[#0A2472] bg-blue-50/40' : 'hover:border-slate-400'
          }`}
          style={{
            minHeight: '400px',
            padding: '36px',
            background: 'rgba(255, 255, 255, 0.92)',
            backdropFilter: 'blur(12px)',
            borderRadius: '12px',
            boxShadow: '0 4px 20px rgba(15, 23, 42, 0.05)',
          }}
        >
          <div className="flex items-center justify-between w-full border-b border-slate-200/80 pb-3 mb-4">
            <span className="text-[11px] font-bold uppercase tracking-widest text-slate-500 font-mono">
              Source de Données
            </span>
            {isLoaded && (
              <label className="cursor-pointer inline-flex items-center space-x-1.5 px-3 py-1 bg-slate-100 hover:bg-slate-200 text-[#0A2472] border border-[#CBD5E1] rounded-md text-[12px] font-semibold transition-all shadow-xs">
                <RefreshCw size={14} className="shrink-0" />
                <span>Remplacer le fichier</span>
                <input
                  type="file"
                  accept=".csv,.xlsx,.xls,.txt"
                  className="hidden"
                  disabled={isUploading}
                  onChange={handleFileChange}
                />
              </label>
            )}
          </div>

          <div className="flex flex-col items-center justify-center my-auto py-6">
            <div className="w-16 h-16 rounded-full bg-blue-50 border border-blue-200 flex items-center justify-center mb-5 text-[#0A2472]">
              <UploadCloud className="w-8 h-8" strokeWidth={1.75} />
            </div>
            <h2 className="text-[24px] font-bold text-slate-900 mb-2">
              Importer un Jeu de Données
            </h2>
            <p className="text-[14px] text-slate-600 max-w-md mx-auto leading-relaxed mb-6 font-medium">
              Glissez-déposez votre fichier ici, ou parcourez vos répertoires locaux. Formats pris en charge :{' '}
              <span className="font-mono text-slate-800 font-semibold">.csv</span>,{' '}
              <span className="font-mono text-slate-800 font-semibold">.xlsx</span>,{' '}
              <span className="font-mono text-slate-800 font-semibold">.xls</span>.
            </p>

            <div className="flex items-center justify-center">
              <label
                className="cursor-pointer inline-flex items-center space-x-2 font-semibold transition-all shadow-sm select-none btn-on-dark"
                style={{
                  background: '#0A2472',
                  color: '#FFFFFF',
                  padding: '12px 28px',
                  borderRadius: '8px',
                  fontSize: '14px',
                  fontWeight: 600,
                }}
                onMouseOver={(e) => (e.currentTarget.style.background = '#1649B8')}
                onMouseOut={(e) => (e.currentTarget.style.background = '#0A2472')}
              >
                <FileSpreadsheet size={18} strokeWidth={1.75} style={{ color: '#FFFFFF', flexShrink: 0 }} />
                <span style={{ color: '#FFFFFF' }}>
                  {isUploading ? 'Analyse du fichier en cours...' : 'PARCOURIR UN FICHIER LOCAL'}
                </span>
                <input
                  type="file"
                  accept=".csv,.xlsx,.xls,.txt"
                  className="hidden"
                  disabled={isUploading}
                  onChange={handleFileChange}
                />
              </label>
            </div>
          </div>

          <div className="pt-4 border-t border-slate-200/80 text-[12px] text-slate-500 flex items-center justify-center space-x-2">
            <span>Détection automatique du séparateur et typage sémantique des colonnes</span>
          </div>
        </div>

        {/* Pipeline card */}
        <div
          className="border border-slate-300 flex flex-col justify-between"
          style={{
            minHeight: '400px',
            padding: '36px',
            background: 'rgba(255, 255, 255, 0.92)',
            backdropFilter: 'blur(12px)',
            borderRadius: '12px',
            boxShadow: '0 4px 20px rgba(15, 23, 42, 0.05)',
            maxWidth: '100%',
            overflow: 'hidden',
          }}
        >
          <div>
            <div className="text-[11px] font-bold uppercase tracking-widest text-slate-500 font-mono mb-2">
              Protocole Standardisé
            </div>
            <h3 className="text-[22px] font-bold text-slate-900 mb-3">Cycle de Traitement</h3>
            <p className="text-[14px] text-slate-600 leading-relaxed mb-6 font-medium">
              Pre2Y applique un pipeline rigoureux et reproductible de validation statistique pour assainir et encoder vos matrices.
            </p>
            <ul className="space-y-3 text-[13px] text-slate-700" style={{ maxWidth: '100%' }}>
              {[
                'Ingestion & Définition de la Cible ML',
                'Statistiques Descriptives & Histogrammes',
                'Imputation Justifiée des Données Manquantes',
                'Déduplication & Traitement des Aberrations',
                'Corrélations, Encodage & Rapport Multi-Feuilles',
              ].map((step, idx) => (
                <li key={idx} className="flex items-center space-x-3">
                  <span className="w-5 h-5 rounded-full bg-blue-50 border border-[#0A2472]/30 text-[#0A2472] font-bold flex items-center justify-center text-[11px] shrink-0 font-mono">
                    {idx + 1}
                  </span>
                  <span className="font-semibold" style={{ wordBreak: 'break-word', whiteSpace: 'normal', minWidth: 0 }}>
                    {step}
                  </span>
                </li>
              ))}
            </ul>
          </div>

          {isLoaded && (
            <div className="mt-6 pt-4 border-t border-slate-200 flex items-center justify-between text-[13px]">
              <span className="flex items-center space-x-2 font-bold text-emerald-600">
                <CheckCircle2 className="w-4 h-4 shrink-0" />
                <span>JEU DE DONNÉES PRÊT</span>
              </span>
              <span className="text-slate-600 font-mono text-[12px] font-semibold">
                {overview.rows.toLocaleString()} LIGNES
              </span>
            </div>
          )}
        </div>
      </div>

      {/* ── Learning mode configuration ─────────────────────────────────── */}
      {isLoaded && (
        <div
          className="border border-slate-300 p-8"
          style={{
            background: 'rgba(255, 255, 255, 0.92)',
            backdropFilter: 'blur(12px)',
            borderRadius: '12px',
            boxShadow: '0 4px 20px rgba(15, 23, 42, 0.05)',
          }}
        >
          <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 mb-6 pb-4 border-b border-slate-200">
            <div>
              <div className="text-[11px] font-bold uppercase tracking-widest text-slate-500 font-mono">
                Configuration
              </div>
              <h2 className="text-[22px] font-bold text-slate-900 mt-1">
                Objectif Machine Learning & Variable Cible
              </h2>
              <p className="text-[14px] text-slate-600 mt-1 font-medium">
                Définissez le mode d'apprentissage et la colonne que votre modèle prédictif devra cibler.
              </p>
            </div>
            <button
              type="button"
              onClick={handleSaveMode}
              disabled={isUpdatingMode}
              className="px-5 py-2.5 text-[13px] font-semibold tracking-wide uppercase transition-all shadow-sm rounded-lg cursor-pointer self-start md:self-auto btn-on-dark"
              style={{ background: '#0A2472', color: '#FFFFFF', border: '1px solid #0A2472' }}
              onMouseOver={(e) => (e.currentTarget.style.background = '#1649B8')}
              onMouseOut={(e) => (e.currentTarget.style.background = '#0A2472')}
            >
              <span style={{ color: '#FFFFFF' }}>
                {isUpdatingMode ? 'Enregistrement...' : 'Enregistrer la configuration'}
              </span>
            </button>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-8">
            {/* Paradigm selection */}
            <div className="space-y-4">
              <label className="text-[13px] font-semibold text-slate-800 block">
                Paradigme d'Apprentissage
              </label>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                {[
                  { key: 'supervised', title: 'Apprentissage Supervisé', desc: 'Prédire une variable cible spécifique (Classification ou Régression).' },
                  { key: 'unsupervised', title: 'Apprentissage Non Supervisé', desc: 'Aucune variable cible. Découverte de groupements, segmentation ou ACP.' },
                ].map(({ key, title, desc }) => (
                  <button
                    key={key}
                    type="button"
                    onClick={() => {
                      setSelectedTaskType(key);
                      if (key === 'unsupervised') setSelectedTarget('');
                    }}
                    className="p-5 border rounded-xl text-left transition-all cursor-pointer"
                    style={
                      selectedTaskType === key
                        ? { background: '#0A2472', borderColor: '#0A2472', boxShadow: '0 2px 8px rgba(10,36,114,0.25)' }
                        : { background: '#fff', borderColor: '#CBD5E1' }
                    }
                  >
                    <div
                      className="font-bold text-[14px] mb-1"
                      style={{ wordBreak: 'break-word', whiteSpace: 'normal', color: selectedTaskType === key ? '#FFFFFF' : '#0F172A' }}
                    >
                      {title}
                    </div>
                    <div
                      className="text-[12px] leading-relaxed font-medium"
                      style={{ color: selectedTaskType === key ? '#E2E8F0' : '#475569' }}
                    >
                      {desc}
                    </div>
                  </button>
                ))}
              </div>
            </div>

            {/* Target variable selector */}
            <div className="space-y-4">
              <label className="text-[13px] font-semibold text-slate-800 flex items-center justify-between">
                <span>Variable Cible (À Prédire)</span>
                {selectedTaskType !== 'supervised' && (
                  <span className="text-[12px] text-slate-500 font-mono font-normal">Désactivé en mode non supervisé</span>
                )}
              </label>
              <CustomSelect
                disabled={selectedTaskType !== 'supervised'}
                value={selectedTarget}
                onChange={(val) => setSelectedTarget(val)}
                placeholder="Sélectionner la variable cible..."
                className="w-full"
                options={[
                  { value: '', label: 'Sélectionner la variable cible...' },
                  ...(overview.column_names?.map((col) => {
                    const sem = semanticTypes[col];
                    const semLabel = sem ? sem.semantic_type : (overview.column_types?.[col] || 'col').toUpperCase();
                    return {
                      value: col,
                      label: `${col} [${semLabel}]`
                    };
                  }) || [])
                ]}
              />

              {targetAnalysis && selectedTaskType === 'supervised' && (
                <div className="bg-slate-50 border border-slate-200 rounded-lg p-4 text-[13px] space-y-3">
                  <div className="flex items-center justify-between">
                    <span className="font-medium text-slate-700">
                      Type de Tâche :{' '}
                      <strong className="text-[#0A2472] uppercase font-bold">
                        {targetAnalysis.target_type === 'classification' ? 'Classification' : 'Régression'}
                      </strong>
                    </span>
                    {targetAnalysis.has_missing && (
                      <span className="text-amber-600 font-semibold text-[12px]">
                        ⚠️ {targetAnalysis.missing_count} valeurs manquantes
                      </span>
                    )}
                  </div>

                  {targetAnalysis.target_type === 'classification' && targetAnalysis.distribution && (
                    <div className="space-y-2 pt-1">
                      <div className="text-[11px] uppercase font-semibold text-slate-500 font-mono">Équilibre des Classes :</div>
                      <div className="flex h-2.5 bg-slate-200 rounded-full overflow-hidden">
                        {targetAnalysis.distribution.map((d, idx) => (
                          <div
                            key={d.label}
                            style={{ width: `${d.percentage}%` }}
                            className={idx % 2 === 0 ? 'bg-[#0A2472]' : 'bg-[#3B82F6]'}
                            title={`${d.label} : ${d.count} (${d.percentage}%)`}
                          />
                        ))}
                      </div>
                      <div className="flex flex-wrap gap-4 font-mono text-[11px] text-slate-600 pt-1">
                        {targetAnalysis.distribution.map((d) => (
                          <span key={d.label}>
                            <strong className="text-slate-800">{d.label} :</strong> {d.count} ({d.percentage}%)
                          </span>
                        ))}
                      </div>
                    </div>
                  )}

                  {targetAnalysis.target_type === 'regression' && (
                    <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 pt-1 font-mono text-[11px] text-slate-700">
                      <div>MOYENNE : <span className="font-bold text-[#0A2472]">{targetAnalysis.mean}</span></div>
                      <div>ÉCART-TYPE : <span className="font-bold text-[#0A2472]">{targetAnalysis.std}</span></div>
                      <div>MÉDIANE : <span className="font-bold text-[#0A2472]">{targetAnalysis.median}</span></div>
                      <div>ASYMÉTRIE : <span className="font-bold text-[#0A2472]">{targetAnalysis.skewness}</span></div>
                    </div>
                  )}
                </div>
              )}
            </div>
          </div>
        </div>
      )}

      {/* ── Raw data preview table with inline semantic type correction ─── */}
      {isLoaded && sampleRows && sampleRows.rows && (
        <div
          className="border border-slate-300 p-8"
          style={{
            background: 'rgba(255, 255, 255, 0.92)',
            backdropFilter: 'blur(12px)',
            borderRadius: '12px',
            boxShadow: '0 4px 20px rgba(15, 23, 42, 0.05)',
          }}
        >
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 mb-4 pb-3 border-b border-slate-200">
            <div>
              <div className="text-[11px] font-bold uppercase tracking-widest text-slate-500 font-mono">
                Inspection de la Matrice Brute
              </div>
              <h3 className="text-[22px] font-bold text-slate-900 mt-1">
                12 Premières Observations
              </h3>
              <p className="text-[13px] text-slate-500 mt-1 font-medium">
                Cliquez sur le menu déroulant sous chaque colonne pour corriger son type sémantique.
              </p>
            </div>
            <div className="flex items-center shrink-0">
              <button
                type="button"
                onClick={handleSaveSemanticTypes}
                disabled={!hasPendingChanges || isSavingTypes}
                className={`inline-flex items-center space-x-1.5 px-3.5 py-1.5 text-[12px] font-bold tracking-wide uppercase transition-all rounded-lg select-none ${
                  hasPendingChanges && !isSavingTypes
                    ? 'cursor-pointer shadow-sm hover:opacity-95'
                    : 'opacity-40 cursor-not-allowed'
                }`}
                style={
                  hasPendingChanges && !isSavingTypes
                    ? { background: '#0A2472', color: '#FFFFFF', border: '1px solid #0A2472' }
                    : { background: '#F1F5F9', color: '#94A3B8', border: '1px solid #CBD5E1' }
                }
              >
                <Check
                  size={14}
                  strokeWidth={2.5}
                  style={{ color: hasPendingChanges && !isSavingTypes ? '#FFFFFF' : '#94A3B8' }}
                />
                <span style={{ color: hasPendingChanges && !isSavingTypes ? '#FFFFFF' : '#94A3B8' }}>
                  {isSavingTypes ? 'Enregistrement...' : 'ENREGISTRER LES TYPES'}
                </span>
              </button>
            </div>
          </div>

          <div className="overflow-x-auto border border-slate-300 rounded-lg bg-white">
            <table className="w-full text-left text-xs border-collapse font-mono">
              <thead>
                <tr className="bg-slate-100 text-slate-700 font-semibold border-b border-slate-300 text-[11px] uppercase">
                  <th className="p-3 border-r border-slate-200 text-center w-12 text-slate-500">#</th>
                  {sampleRows.columns?.map((col) => {
                    const sem = semanticTypes[col] || {};
                    const detectedType = sem.semantic_type || '';
                    const autoType = sem.auto_semantic_type || detectedType;

                    let currentDisplayType = detectedType;
                    if (pendingSemanticOverrides[col] !== undefined) {
                      currentDisplayType = pendingSemanticOverrides[col] === null ? autoType : pendingSemanticOverrides[col];
                    } else if (savedOverrides[col] !== undefined) {
                      currentDisplayType = savedOverrides[col];
                    }

                    let isOverride = sem.is_manual_override || savedOverrides[col] !== undefined;
                    if (pendingSemanticOverrides[col] !== undefined) {
                      isOverride = pendingSemanticOverrides[col] !== null;
                    }

                    return (
                      <th
                        key={col}
                        className="p-3 border-r border-slate-200"
                        style={{ minWidth: '150px', verticalAlign: 'top' }}
                      >
                        {/* Nom de la colonne */}
                        <div className="font-bold text-slate-900 whitespace-nowrap mb-2">{col}</div>

                        {/* Liste déroulante directe du type sémantique */}
                        <div className="flex items-center gap-1.5">
                          <CustomSelect
                            compact
                            value={currentDisplayType}
                            disabled={isSavingTypes}
                            onChange={(val) => handleTypeChange(col, val)}
                            options={SEMANTIC_TYPES}
                            className="w-full"
                          />

                          {/* Bouton de restauration automatique (uniquement si modifié manuellement) */}
                          {isOverride && (
                            <button
                              type="button"
                              onClick={() => handleResetType(col)}
                              title={`Restaurer le type détecté automatiquement (${autoType})`}
                              className="p-1 border border-slate-300 hover:border-slate-400 bg-white hover:bg-slate-50 rounded text-slate-500 hover:text-[#0A2472] transition-colors shrink-0 cursor-pointer shadow-xs"
                            >
                              <RotateCcw size={12} />
                            </button>
                          )}
                        </div>
                      </th>
                    );
                  })}
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-200 text-[12px]">
                {sampleRows.rows.map((row, idx) => (
                  <tr key={idx} className="hover:bg-slate-50 text-slate-700">
                    <td className="p-3 border-r border-slate-200 text-center text-slate-400 font-medium">{idx + 1}</td>
                    {sampleRows.columns?.map((col) => {
                      const val = row[col];
                      const isTarget = col === overview.target_column;
                      return (
                        <td
                          key={col}
                          className={`p-3 border-r border-slate-200 whitespace-nowrap ${
                            val === null ? 'text-amber-600 font-semibold bg-amber-50/50' : ''
                          } ${isTarget ? 'bg-blue-50/80 font-bold text-[#0A2472]' : ''}`}
                        >
                          {val === null ? 'null' : String(val)}
                        </td>
                      );
                    })}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Floating Bottom Notification Toast with Smooth Transition */}
      {toast && (
        <div
          role="status"
          className="fixed bottom-6 right-6 z-[9999] flex items-center space-x-2.5 px-4 py-3 rounded-xl shadow-lg text-[13px] font-semibold tracking-wide transition-all duration-150 ease-out cursor-pointer select-none"
          style={
            toast.type === 'config'
              ? {
                  backgroundColor: '#ECFDF5',
                  border: '1px solid #A7F3D0',
                  color: '#065F46',
                  boxShadow: '0 10px 25px -5px rgba(6, 95, 70, 0.15)'
                }
              : {
                  backgroundColor: '#EFF6FF',
                  border: '1px solid #BFDBFE',
                  color: '#0A2472',
                  boxShadow: '0 10px 25px -5px rgba(10, 36, 114, 0.15)'
                }
          }
          onClick={() => setToast(null)}
        >
          {toast.type === 'config' ? (
            <CheckCircle2 size={16} strokeWidth={2.25} style={{ color: '#065F46', flexShrink: 0 }} />
          ) : (
            <Check size={16} strokeWidth={2.25} style={{ color: '#0A2472', flexShrink: 0 }} />
          )}
          <span>{toast.message}</span>
        </div>
      )}
    </div>
  );
}
