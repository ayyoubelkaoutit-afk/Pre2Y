import React, { useState, useEffect } from 'react';
import { 
  Scale, 
  Sparkles, 
  ArrowRight, 
  CheckCircle2, 
  Layers, 
  Activity,
  SlidersHorizontal,
  Wand2
} from 'lucide-react';
import { api } from '../services/api';
import CustomSelect from './CustomSelect';

export default function ScalingTab({ overview, onOpenPreview, refreshTrigger }) {
  const [columnsAnalysis, setColumnsAnalysis] = useState([]);
  const [loading, setLoading] = useState(true);
  const [configs, setConfigs] = useState({});
  const [bulkApplying, setBulkApplying] = useState(false);

  useEffect(() => {
    loadScalingAnalysis();
  }, [refreshTrigger, overview]);

  const loadScalingAnalysis = async () => {
    setLoading(true);
    try {
      const res = await api.getScalingAnalysis();
      const data = res.data || [];
      setColumnsAnalysis(data);

      const initConfigs = {};
      data.forEach((col) => {
        initConfigs[col.column] = col.recommended_method || 'STANDARD';
      });
      setConfigs(initConfigs);
    } catch (err) {
      console.error('Erreur lors du chargement de l\'analyse de mise à l\'échelle:', err);
    } finally {
      setLoading(false);
    }
  };

  const handleMethodChange = (column, method) => {
    setConfigs((prev) => ({
      ...prev,
      [column]: method
    }));
  };

  const handlePreview = async (column) => {
    const method = configs[column] || 'STANDARD';
    try {
      const res = await api.previewScaling(column, method);
      onOpenPreview({
        title: `Prévisualisation de la mise à l'échelle : ${column}`,
        subtitle: `Méthode : ${method === 'STANDARD' ? 'Standardisation Z-Score (StandardScaler)' : 'Normalisation Min-Max [0, 1] (MinMaxScaler)'}`,
        previewData: res.data,
        actionType: 'scaling',
        payload: {
          column,
          method
        }
      });
    } catch (err) {
      alert(`Erreur de prévisualisation : ${err.response?.data?.detail || err.message}`);
    }
  };

  const handleBulkApply = async () => {
    if (!window.confirm("Appliquer la mise à l'échelle recommandée sur l'ensemble des variables numériques éligibles ?")) {
      return;
    }
    setBulkApplying(true);
    try {
      const res = await api.applyScaling('ALL', 'RECOMMENDED');
      if (res.data?.overview) {
        await loadScalingAnalysis();
      }
    } catch (err) {
      alert(`Erreur lors de l'application en lot : ${err.response?.data?.detail || err.message}`);
    } finally {
      setBulkApplying(false);
    }
  };

  const scalingOptions = [
    { value: 'STANDARD', label: 'Standardisation (StandardScaler / Z-Score)' },
    { value: 'MINMAX', label: 'Normalisation (Min-Max Scaling [0, 1])' },
  ];

  if (loading) {
    return (
      <div className="p-12 text-center text-zinc-500 font-mono text-xs">
        ANALYSE DES DISTRIBUTIONS NUMÉRIQUES POUR LA MISE À L'ÉCHELLE...
      </div>
    );
  }

  return (
    <div className="space-y-6">
      
      {/* Entête */}
      <div className="bg-[#09090b] border border-zinc-800 p-6 rounded-xl flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <div className="text-[10px] uppercase font-bold tracking-[0.2em] text-[#3884F5] flex items-center space-x-1.5">
            <Scale className="w-3.5 h-3.5" />
            <span>MISE À L'ÉCHELLE DES VARIABLES</span>
          </div>
          <h3 className="text-base font-bold text-white mt-0.5">
            Protocole de Standardisation (Z-Score) & Normalisation (Min-Max)
          </h3>
          <p className="text-xs text-zinc-400 mt-0.5 max-w-3xl">
            Ajustez l'échelle des variables continues pour garantir la convergence et la stabilité des estimateurs 
            fondés sur les distances ou les gradients (SVM, Régression logistique, KNN, Réseaux de neurones, PCA).
          </p>
        </div>

        {columnsAnalysis.length > 0 && (
          <button
            type="button"
            onClick={handleBulkApply}
            disabled={bulkApplying}
            className="flex items-center space-x-2 px-4 py-2.5 text-xs font-bold uppercase tracking-wider bg-[#0A2472] hover:bg-[#1649B8] text-white rounded-lg transition-all cursor-pointer shadow-sm shrink-0 disabled:opacity-50"
          >
            <Wand2 className="w-3.5 h-3.5" />
            <span>{bulkApplying ? 'APPLICATION EN COURS...' : 'APPLIQUER TOUT LE PROTOCOLE'}</span>
          </button>
        )}
      </div>

      {columnsAnalysis.length === 0 ? (
        <div className="bg-[#09090b] border border-zinc-800 p-12 text-center text-zinc-500 font-mono text-xs rounded-xl">
          AUCUNE VARIABLE NUMÉRIQUE CONTINUE ÉLIGIBLE À LA MISE À L'ÉCHELLE DANS CE JEU DE DONNÉES.
        </div>
      ) : (
        <div className="space-y-4">
          {columnsAnalysis.map((col) => {
            const currentMethod = configs[col.column] || col.recommended_method || 'STANDARD';
            const isStandard = col.recommended_method === 'STANDARD';

            return (
              <div 
                key={col.column}
                className="bg-[#09090b] border border-zinc-800 hover:border-zinc-700 p-5 space-y-4 rounded-xl transition-colors"
              >
                {/* Entête variable & Métriques initiales */}
                <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-3">
                  <div className="flex items-center space-x-3 font-mono">
                    <span className="font-bold text-sm text-white">{col.column}</span>
                    <span className="text-[10px] uppercase px-2 py-0.5 bg-white border border-[#0A2472]/30 text-[#0A2472] font-semibold rounded">
                      NUMÉRIQUE
                    </span>
                    {col.missing_count > 0 && (
                      <span className="text-[10px] font-mono text-amber-400 font-semibold">
                        ({col.missing_count} manquants préservés)
                      </span>
                    )}
                  </div>

                  {/* Statistiques actuelles */}
                  <div className="grid grid-cols-2 sm:grid-cols-4 gap-2 font-mono text-[11px]">
                    <div className="bg-zinc-950 border border-zinc-800 px-2.5 py-1 rounded">
                      <span className="text-zinc-500 text-[10px]">MIN : </span>
                      <strong className="text-white">{col.min}</strong>
                    </div>
                    <div className="bg-zinc-950 border border-zinc-800 px-2.5 py-1 rounded">
                      <span className="text-zinc-500 text-[10px]">MAX : </span>
                      <strong className="text-white">{col.max}</strong>
                    </div>
                    <div className="bg-zinc-950 border border-zinc-800 px-2.5 py-1 rounded">
                      <span className="text-zinc-500 text-[10px]">MOYENNE (μ) : </span>
                      <strong className="text-white">{col.mean}</strong>
                    </div>
                    <div className="bg-zinc-950 border border-zinc-800 px-2.5 py-1 rounded">
                      <span className="text-zinc-500 text-[10px]">ÉCART-TYPE (σ) : </span>
                      <strong className="text-white">{col.std}</strong>
                    </div>
                  </div>
                </div>

                {/* Justification & Recommandation académique */}
                <div className="bg-zinc-950 border border-zinc-800/80 p-3.5 flex items-start space-x-3 text-xs rounded-lg">
                  <div className="p-1 border border-zinc-700 bg-zinc-900 text-zinc-300 shrink-0 mt-0.5 rounded">
                    <Sparkles className="w-3.5 h-3.5" />
                  </div>
                  <div className="space-y-1">
                    <div className="flex items-center space-x-2 font-mono">
                      <span className="text-[10px] uppercase font-bold text-zinc-400">RECOMMANDATION :</span>
                      <span className="px-2 py-0.5 bg-white border border-[#0A2472]/30 text-[#0A2472] font-bold uppercase text-[10px] rounded">
                        {isStandard ? 'STANDARD (StandardScaler / Z-Score)' : 'MINMAX (Normalisation [0, 1])'}
                      </span>
                      <span className="text-[10px] text-zinc-500 font-mono">
                        (Asymétrie = {col.skew})
                      </span>
                    </div>
                    <p className="text-zinc-400 leading-relaxed text-[11px]">
                      {col.justification}
                    </p>
                  </div>
                </div>

                {/* Contrôles interactifs */}
                <div className="flex flex-wrap items-center justify-between gap-3 pt-2 border-t border-zinc-900">
                  <div className="flex flex-wrap items-center gap-3">
                    <span className="text-[10px] font-mono uppercase font-bold text-zinc-400">
                      MÉTHODE DE MISE À L'ÉCHELLE :
                    </span>
                    <CustomSelect
                      value={currentMethod}
                      onChange={(val) => handleMethodChange(col.column, val)}
                      options={scalingOptions}
                      style={{ minWidth: '320px' }}
                    />
                    {currentMethod === col.recommended_method && (
                      <span className="text-[10px] font-mono text-[#0A2472] bg-white border border-[#0A2472]/30 px-2 py-0.5 font-semibold uppercase rounded flex items-center space-x-1">
                        <CheckCircle2 className="w-3 h-3 text-[#0A2472]" />
                        <span>RECOMMANDATION RETENUE</span>
                      </span>
                    )}
                  </div>

                  <button
                    type="button"
                    onClick={() => handlePreview(col.column)}
                    className="flex items-center space-x-2 px-4 py-2 text-xs font-bold uppercase tracking-wider bg-zinc-100 hover:bg-white text-zinc-950 border border-zinc-200 rounded-lg transition-all cursor-pointer shadow-xs"
                  >
                    <span>PRÉVISUALISER & VALIDER</span>
                    <ArrowRight className="w-3.5 h-3.5" />
                  </button>
                </div>
              </div>
            );
          })}
        </div>
      )}

    </div>
  );
}
