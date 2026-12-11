import React, { useState, useEffect } from 'react';
import { 
  AlertTriangle, 
  CheckCircle, 
  Sparkles, 
  Info,
  ArrowRight
} from 'lucide-react';
import { api } from '../services/api';
import CustomSelect from './CustomSelect';

export default function MissingValuesTab({ onOpenPreview, refreshTrigger }) {
  const [missingData, setMissingData] = useState(null);
  const [loading, setLoading] = useState(true);
  
  const [featureConfigs, setFeatureConfigs] = useState({});

  useEffect(() => {
    loadMissing();
  }, [refreshTrigger]);

  const loadMissing = async () => {
    setLoading(true);
    try {
      const res = await api.detectMissing();
      setMissingData(res.data);

      const initialConfigs = {};
      res.data.features?.forEach((f) => {
        initialConfigs[f.feature] = {
          method: f.recommended_method !== 'None' ? f.recommended_method : (f.is_numeric ? 'median' : 'mode'),
          customValue: '',
          kNeighbors: 5
        };
      });
      setFeatureConfigs(initialConfigs);
    } catch (err) {
      console.error('Erreur lors de la détection des valeurs manquantes:', err);
    } finally {
      setLoading(false);
    }
  };

  const handleConfigChange = (feature, key, value) => {
    setFeatureConfigs((prev) => ({
      ...prev,
      [feature]: {
        ...prev[feature],
        [key]: value
      }
    }));
  };

  const handlePreview = async (feature) => {
    const config = featureConfigs[feature] || { method: 'median', customValue: '', kNeighbors: 5 };
    try {
      const res = await api.previewMissing(feature, config.method, config.customValue, config.kNeighbors);
      onOpenPreview({
        title: `Prévisualisation de l'imputation : ${feature}`,
        subtitle: `Méthode : ${config.method.toUpperCase()} ${config.method === 'knn' ? `(k=${config.kNeighbors})` : ''}`,
        previewData: res.data,
        actionType: 'missing',
        payload: {
          feature,
          method: config.method,
          customValue: config.customValue,
          kNeighbors: config.kNeighbors
        }
      });
    } catch (err) {
      alert(`Erreur de prévisualisation : ${err.response?.data?.detail || err.message}`);
    }
  };

  if (loading) {
    return <div className="p-12 text-center text-zinc-500 font-mono text-xs">AUDIT DES VALEURS MANQUANTES EN COURS...</div>;
  }

  const featuresWithMissing = missingData?.features?.filter((f) => f.missing_count > 0) || [];
  const cleanFeatures = missingData?.features?.filter((f) => f.missing_count === 0) || [];

  return (
    <div className="space-y-6">
      
      {/* Ligne des KPI */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
        
        <div className="bg-[#09090b] border border-zinc-800 p-4">
          <div className="text-[10px] uppercase font-bold tracking-[0.18em] text-zinc-500">Cellules Manquantes</div>
          <div className="text-2xl font-bold font-mono text-amber-400 mt-1">
            {missingData?.total_missing_cells}
          </div>
          <div className="text-[10px] font-mono text-zinc-500 mt-0.5">
            SUR {featuresWithMissing.length} VARIABLE(S)
          </div>
        </div>

        <div className="bg-[#09090b] border border-zinc-800 p-4">
          <div className="text-[10px] uppercase font-bold tracking-[0.18em] text-zinc-500">Lignes Incomplètes</div>
          <div className="text-2xl font-bold font-mono text-white mt-1">
            {missingData?.rows_with_missing}
          </div>
          <div className="text-[10px] font-mono text-zinc-500 mt-0.5">
            {roundPct(missingData?.rows_with_missing, missingData?.total_rows)}% DES LIGNES DU JEU
          </div>
        </div>

        <div className="bg-[#09090b] border border-zinc-800 p-4">
          <div className="text-[10px] uppercase font-bold tracking-[0.18em] text-zinc-500">Colonnes Complètes</div>
          <div className="text-2xl font-bold font-mono text-emerald-400 mt-1">
            {cleanFeatures.length} / {missingData?.total_cols}
          </div>
          <div className="text-[10px] font-mono text-zinc-500 mt-0.5">100% DE COMPLÉTUDE</div>
        </div>

      </div>

      {/* Avertissement de sécurité */}
      <div className="bg-[#09090b] border border-zinc-800 p-4 flex items-start space-x-3 text-xs">
        <div className="p-1.5 border border-zinc-700 bg-zinc-950 text-zinc-300 shrink-0">
          <Info className="w-4 h-4" />
        </div>
        <div className="space-y-1">
          <div className="font-bold uppercase tracking-wider text-white text-[11px]">
            Politique d'Imputation Statistique Justifiée
          </div>
          <p className="text-zinc-400 leading-relaxed text-[11px]">
            Les méthodes d'imputation sont recommandées selon l'asymétrie (skewness), la présence d'aberrations et la cardinalité de chaque variable. <strong className="text-zinc-200">Aucune méthode n'est appliquée automatiquement</strong> ; prévisualisez l'impact avant de valider.
          </p>
        </div>
      </div>

      {/* Liste des variables avec données manquantes */}
      <div className="bg-[#09090b] border border-zinc-800 p-6 space-y-4">
        <div className="pb-3 border-b border-zinc-800">
          <div className="text-[10px] uppercase font-bold tracking-[0.2em] text-zinc-500">
            TRAITEMENT PAR VARIABLE
          </div>
          <h3 className="text-sm font-bold uppercase tracking-wide text-white mt-0.5">
            Variables avec Valeurs Manquantes ({featuresWithMissing.length})
          </h3>
        </div>

        {featuresWithMissing.length === 0 ? (
          <div className="py-12 text-center text-zinc-500 font-mono text-xs">
            LE JEU DE DONNÉES EST 100% COMPLET. AUCUNE VALEUR MANQUANTE DÉTECTÉE.
          </div>
        ) : (
          <div className="space-y-3">
            {featuresWithMissing.map((f) => {
              const cfg = featureConfigs[f.feature] || { method: f.recommended_method, customValue: '', kNeighbors: 5 };
              const isRecommended = cfg.method === f.recommended_method;

              return (
                <div 
                  key={f.feature}
                  className="bg-zinc-950 border border-zinc-800 hover:border-zinc-700 p-4 space-y-3 transition-colors"
                >
                  <div className="flex flex-col md:flex-row md:items-center justify-between gap-2">
                    <div className="flex items-center space-x-3 font-mono">
                      <span className="font-bold text-sm text-white">{f.feature}</span>
                      <span className="text-[10px] uppercase px-1.5 py-0.5 bg-white border border-[#0A2472]/30 text-[#0A2472] font-semibold rounded">
                        {f.is_numeric ? 'NUMÉRIQUE' : 'CATÉGORIEL'}
                      </span>
                    </div>

                    <div className="flex items-center space-x-3 text-xs font-mono">
                      <div className="text-zinc-400">
                        MANQUANTS : <strong className="text-amber-400">{f.missing_count}</strong> ({f.missing_pct}%)
                      </div>
                      <div className="w-20 h-1.5 bg-zinc-900 border border-zinc-800">
                        <div 
                          className="h-full bg-amber-400" 
                          style={{ width: `${Math.min(f.missing_pct, 100)}%` }} 
                        />
                      </div>
                    </div>
                  </div>

                  {/* Justification de recommandation */}
                  <div className="bg-zinc-900 border border-zinc-800 p-3 flex items-start space-x-3 text-xs">
                    <div className="p-1 border border-zinc-700 bg-zinc-950 text-zinc-400 shrink-0 mt-0.5">
                      <Sparkles className="w-3.5 h-3.5" />
                    </div>
                    <div>
                      <div className="flex items-center space-x-2">
                        <span className="font-mono text-[10px] uppercase font-bold text-zinc-400">Recommandation :</span>
                        <span className="px-1.5 py-0.5 bg-white border border-[#0A2472]/30 text-[#0A2472] font-mono text-[11px] font-semibold uppercase rounded">
                          {f.recommended_method}
                        </span>
                      </div>
                      <p className="text-zinc-400 mt-1 leading-relaxed text-[11px]">
                        {f.justification}
                      </p>
                    </div>
                  </div>

                  {/* Contrôles */}
                  <div className="flex flex-wrap items-center justify-between gap-3 pt-1 border-t border-zinc-900">
                    <div className="flex flex-wrap items-center gap-3">
                      <div className="text-[10px] font-mono uppercase font-bold text-zinc-500">Méthode :</div>
                      
                      <CustomSelect
                        value={cfg.method}
                        onChange={(val) => handleConfigChange(f.feature, 'method', val)}
                        options={f.is_numeric ? [
                          { value: 'median', label: 'Médiane (Robuste aux extrêmes/asymétrie)' },
                          { value: 'mean', label: 'Moyenne (Tendance centrale)' },
                          { value: 'mode', label: 'Mode (Valeur la plus fréquente)' },
                          { value: 'knn', label: 'Imputation KNN (k-plus proches voisins)' },
                          { value: 'drop_rows', label: 'Supprimer les lignes incomplètes' },
                        ] : [
                          { value: 'mode', label: 'Mode (Modalité la plus fréquente)' },
                          { value: 'unknown', label: 'Catégorie "Inconnu"' },
                          { value: 'custom', label: 'Valeur constante personnalisée' },
                          { value: 'drop_rows', label: 'Supprimer les lignes incomplètes' },
                        ]}
                        style={{ minWidth: '260px' }}
                      />

                      {cfg.method === 'custom' && (
                        <input
                          type="text"
                          placeholder="Valeur constante..."
                          value={cfg.customValue}
                          onChange={(e) => handleConfigChange(f.feature, 'customValue', e.target.value)}
                          className="bg-zinc-900 border border-zinc-800 px-3 py-1.5 text-xs text-zinc-200 focus:outline-none focus:border-zinc-500 font-mono w-40"
                        />
                      )}

                      {cfg.method === 'knn' && (
                        <div className="flex items-center space-x-1.5 text-xs text-zinc-400 font-mono">
                          <span>k :</span>
                          <input
                            type="number"
                            min={1}
                            max={20}
                            value={cfg.kNeighbors}
                            onChange={(e) => handleConfigChange(f.feature, 'kNeighbors', Number(e.target.value))}
                            className="bg-zinc-900 border border-zinc-800 px-2 py-1 text-xs text-zinc-200 w-14 font-mono"
                          />
                        </div>
                      )}

                      {isRecommended && (
                        <span className="text-[10px] font-mono text-[#0A2472] bg-white border border-[#0A2472]/30 px-2 py-0.5 font-semibold uppercase rounded">
                          CONFORME À LA RECOMMANDATION
                        </span>
                      )}
                    </div>

                    <button
                      onClick={() => handlePreview(f.feature)}
                      className="flex items-center space-x-2 px-3.5 py-1.5 text-xs font-bold uppercase tracking-wider bg-zinc-100 hover:bg-white text-zinc-950 border border-zinc-200 transition-all cursor-pointer"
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

    </div>
  );
}

function roundPct(part, total) {
  if (!total || total === 0) return 0;
  return Math.round((part / total) * 100);
}
