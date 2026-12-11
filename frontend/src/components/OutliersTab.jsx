import React, { useState, useEffect } from 'react';
import { 
  Activity, 
  Sparkles, 
  ArrowRight
} from 'lucide-react';
import { api } from '../services/api';
import CustomSelect from './CustomSelect';

export default function OutliersTab({ overview, onOpenPreview, refreshTrigger }) {
  const numCols = overview?.numerical_columns || [];
  const [selectedFeature, setSelectedFeature] = useState(numCols[0] || '');
  const [detectionMethod, setDetectionMethod] = useState('iqr');
  const [iqrMultiplier, setIqrMultiplier] = useState(1.5);
  const [zThreshold, setZThreshold] = useState(3.0);
  const [treatment, setTreatment] = useState('cap');
  const [outlierData, setOutlierData] = useState(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (numCols.length > 0 && !selectedFeature) {
      setSelectedFeature(numCols[0]);
    }
  }, [overview]);

  useEffect(() => {
    if (selectedFeature) {
      loadOutliers();
    }
  }, [selectedFeature, detectionMethod, iqrMultiplier, zThreshold, refreshTrigger]);

  const loadOutliers = async () => {
    setLoading(true);
    try {
      const res = await api.detectOutliers(selectedFeature, detectionMethod, iqrMultiplier, zThreshold);
      setOutlierData(res.data);
      if (res.data?.recommended_treatment) {
        setTreatment(res.data.recommended_treatment);
      }
    } catch (err) {
      console.error('Erreur lors de la détection des valeurs aberrantes:', err);
    } finally {
      setLoading(false);
    }
  };

  const handlePreview = async () => {
    try {
      const res = await api.previewOutliers(
        selectedFeature,
        treatment,
        detectionMethod,
        iqrMultiplier,
        zThreshold
      );
      onOpenPreview({
        title: `Prévisualisation du traitement des aberrations : ${selectedFeature}`,
        subtitle: `Méthode : ${detectionMethod.toUpperCase()} | Traitement : ${treatment.toUpperCase()}`,
        previewData: res.data,
        actionType: 'outlier',
        payload: {
          feature: selectedFeature,
          treatment,
          method: detectionMethod,
          iqrMultiplier,
          zThreshold
        }
      });
    } catch (err) {
      alert(`Erreur de prévisualisation : ${err.response?.data?.detail || err.message}`);
    }
  };

  if (numCols.length === 0) {
    return (
      <div className="bg-[#09090b] border border-zinc-800 p-12 text-center text-zinc-500 font-mono text-xs">
        AUCUNE VARIABLE NUMÉRIQUE DISPONIBLE POUR L'AUDIT DES VALEURS ABERRANTES.
      </div>
    );
  }

  const box = outlierData?.boxplot_data || {};

  return (
    <div className="space-y-6">
      
      {/* Barre de contrôle */}
      <div className="bg-[#09090b] border border-zinc-800 p-6">
        <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4">
          <div>
            <div className="text-[10px] uppercase font-bold tracking-[0.2em] text-zinc-500">
              DÉTECTION D'ANOMALIES
            </div>
            <h3 className="text-sm font-bold uppercase tracking-wide text-white mt-0.5">
              Seuils & Détection des Valeurs Aberrantes
            </h3>
            <p className="text-xs text-zinc-400 mt-0.5">
              Identifiez les observations extrêmes à l'aide de l'écart interquartile (IQR) ou du Score Z gaussien.
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-3">
            {/* Variable */}
            <div className="flex items-center space-x-2">
              <span className="text-[10px] font-mono uppercase font-bold text-zinc-400">Variable :</span>
              <CustomSelect
                value={selectedFeature}
                onChange={(val) => setSelectedFeature(val)}
                options={numCols}
                style={{ minWidth: '150px' }}
              />
            </div>

            {/* Méthode */}
            <div className="flex items-center space-x-1 p-0.5 bg-zinc-950 border border-zinc-800 text-xs">
              <button
                onClick={() => setDetectionMethod('iqr')}
                className={`px-3 py-1 font-semibold uppercase tracking-wider text-[11px] transition-all cursor-pointer ${
                  detectionMethod === 'iqr' ? 'bg-zinc-100 text-zinc-950' : 'text-zinc-400 hover:text-white'
                }`}
              >
                IQR (Tukey)
              </button>
              <button
                onClick={() => setDetectionMethod('zscore')}
                className={`px-3 py-1 font-semibold uppercase tracking-wider text-[11px] transition-all cursor-pointer ${
                  detectionMethod === 'zscore' ? 'bg-zinc-100 text-zinc-950' : 'text-zinc-400 hover:text-white'
                }`}
              >
                Score Z (Gauss)
              </button>
            </div>

            {/* Paramètre */}
            {detectionMethod === 'iqr' ? (
              <div className="flex items-center space-x-1.5 text-xs text-zinc-400 font-mono">
                <span>MULTIPLICATEUR :</span>
                <CustomSelect
                  value={iqrMultiplier}
                  onChange={(val) => setIqrMultiplier(Number(val))}
                  options={[
                    { value: 1.5, label: '1.5 (Standard)' },
                    { value: 2.0, label: '2.0 (Conservateur)' },
                    { value: 3.0, label: '3.0 (Extrême)' },
                  ]}
                  style={{ minWidth: '150px' }}
                />
              </div>
            ) : (
              <div className="flex items-center space-x-1.5 text-xs text-zinc-400 font-mono">
                <span>SEUIL :</span>
                <CustomSelect
                  value={zThreshold}
                  onChange={(val) => setZThreshold(Number(val))}
                  options={[
                    { value: 2.5, label: '2.5 σ' },
                    { value: 3.0, label: '3.0 σ (Standard)' },
                    { value: 3.5, label: '3.5 σ' },
                  ]}
                  style={{ minWidth: '150px' }}
                />
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Grille des résultats */}
      {outlierData && (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
          
          {/* Diagramme en boîte & Résumé */}
          <div className="lg:col-span-2 bg-[#09090b] border border-zinc-800 p-6 space-y-4">
            <div className="flex items-center justify-between pb-3 border-b border-zinc-800">
              <div className="text-[10px] uppercase font-bold tracking-[0.18em] text-zinc-500">
                RÉSUMÉ À 5 NOMBRES & BORNES DE COUPURE
              </div>
              <span className="text-[11px] font-mono text-zinc-400">
                MÉTHODE : {detectionMethod.toUpperCase()}
              </span>
            </div>

            {/* Diagramme en boîte plat */}
            <div className="bg-zinc-950 border border-zinc-800 p-6">
              <div className="text-[10px] font-mono text-zinc-400 mb-6 flex justify-between">
                <span>MIN : <strong className="text-white">{box.min}</strong></span>
                <span>BORNE INF : <strong className="text-amber-400">{box.lower_bound}</strong></span>
                <span>MÉDIANE : <strong className="text-white font-bold">{box.median}</strong></span>
                <span>BORNE SUP : <strong className="text-amber-400">{box.upper_bound}</strong></span>
                <span>MAX : <strong className="text-white">{box.max}</strong></span>
              </div>

              <div className="h-12 relative flex items-center my-6">
                <div className="absolute left-[10%] right-[10%] h-[1px] bg-zinc-700" />
                <div className="absolute left-[10%] h-6 w-[1px] bg-zinc-500" />
                <div className="absolute right-[10%] h-6 w-[1px] bg-zinc-500" />
                
                <div className="absolute left-[30%] right-[30%] h-8 bg-zinc-900 border border-zinc-500 flex items-center justify-center">
                  <div className="w-[2px] h-full bg-white" title={`Médiane : ${box.median}`} />
                </div>

                {outlierData.outlier_count > 0 && (
                  <>
                    <div className="absolute left-[3%] w-2 h-2 bg-rose-500" />
                    <div className="absolute right-[3%] w-2 h-2 bg-rose-500" />
                  </>
                )}
              </div>

              <div className="grid grid-cols-5 gap-2 text-center text-[10px] font-mono text-zinc-400 pt-3 border-t border-zinc-800">
                <div>Q1 : {box.q1}</div>
                <div>MÉDIANE : {box.median}</div>
                <div>Q3 : {box.q3}</div>
                <div>IQR : {box.q3 && box.q1 ? (box.q3 - box.q1).toFixed(2) : '-'}</div>
                <div>ASYMÉTRIE : {outlierData.stats?.skewness}</div>
              </div>
            </div>

            {/* Métriques */}
            <div className="grid grid-cols-3 gap-3 text-xs font-mono">
              <div className="bg-zinc-950 p-3 border border-zinc-800">
                <div className="text-[10px] text-zinc-500">ABERRATIONS DÉTECTÉES</div>
                <div className="text-lg font-bold text-rose-400 mt-0.5">
                  {outlierData.outlier_count}
                </div>
              </div>
              <div className="bg-zinc-950 p-3 border border-zinc-800">
                <div className="text-[10px] text-zinc-500">PROPORTION</div>
                <div className="text-lg font-bold text-white mt-0.5">
                  {outlierData.outlier_pct}%
                </div>
              </div>
              <div className="bg-zinc-950 p-3 border border-zinc-800">
                <div className="text-[10px] text-zinc-500">VALEURS DANS LES BORNES</div>
                <div className="text-lg font-bold text-emerald-400 mt-0.5">
                  {outlierData.stats?.total_rows - outlierData.outlier_count}
                </div>
              </div>
            </div>

            {/* Échantillon des valeurs aberrantes */}
            {outlierData.sample_outliers?.length > 0 && (
              <div className="pt-2">
                <div className="text-[10px] font-mono font-bold uppercase tracking-wider text-zinc-500 mb-1.5">
                  Échantillon des valeurs extrêmes identifiées :
                </div>
                <div className="flex flex-wrap gap-1 font-mono text-[10px]">
                  {outlierData.sample_outliers.map((val, i) => (
                    <span key={i} className="px-2 py-0.5 bg-zinc-950 text-rose-400 border border-zinc-800">
                      {val}
                    </span>
                  ))}
                </div>
              </div>
            )}
          </div>

          {/* Options de traitement */}
          <div className="bg-[#09090b] border border-zinc-800 p-6 flex flex-col justify-between space-y-4">
            <div className="space-y-4">
              <div className="bg-zinc-950 border border-zinc-800 p-4 text-xs space-y-2">
                <div className="flex items-center space-x-2 font-mono">
                  <span className="text-[10px] uppercase font-bold text-zinc-400">RECOMMANDATION :</span>
                  <span className="uppercase text-[#0A2472] font-semibold bg-white border border-[#0A2472]/30 px-1.5 py-0.5 rounded">
                    {outlierData.recommended_treatment}
                  </span>
                </div>
                <p className="text-zinc-400 leading-relaxed text-[11px]">
                  {outlierData.justification}
                </p>
              </div>

              <div className="space-y-2">
                <label className="text-[10px] font-bold uppercase tracking-[0.18em] text-zinc-400 block">
                  Sélectionner l'Action de Traitement
                </label>
                
                <div className="space-y-1.5 text-xs">
                  {[
                    { id: 'keep', title: 'Conserver les aberrations', desc: 'Préserve la variance naturelle des données.' },
                    { id: 'remove', title: 'Supprimer les lignes', desc: 'Filtre les observations au-delà des bornes.' },
                    { id: 'cap', title: 'Écrêter / Winsoriser', desc: 'Ramène les extrêmes aux bornes statistiques.' },
                    { id: 'transform_log', title: 'Transformation Log (log1p)', desc: 'Compresse mathématiquement l\'asymétrie à droite.' },
                    { id: 'transform_sqrt', title: 'Transformation Racine Carrée', desc: 'Stabilisateur modéré de variance.' },
                    { id: 'transform_yeo', title: 'Transformation Yeo-Johnson', desc: 'Transformation optimale pour approcher la normalité.' }
                  ].map((opt) => (
                    <button
                      key={opt.id}
                      onClick={() => setTreatment(opt.id)}
                      className={`w-full p-2.5 border text-left transition-all cursor-pointer ${
                        treatment === opt.id
                          ? 'border-white bg-zinc-900 text-white'
                          : 'border-zinc-800 bg-zinc-950 text-zinc-400 hover:border-zinc-700'
                      }`}
                    >
                      <div className="font-bold text-xs uppercase tracking-wider">{opt.title}</div>
                      <div className="text-[10px] text-zinc-500 mt-0.5">{opt.desc}</div>
                    </button>
                  ))}
                </div>
              </div>
            </div>

            <button
              onClick={handlePreview}
              className="w-full flex items-center justify-center space-x-2 px-4 py-2.5 text-xs font-bold uppercase tracking-wider bg-zinc-100 hover:bg-white text-zinc-950 border border-zinc-200 transition-all cursor-pointer"
            >
              <span>PRÉVISUALISER & VALIDER</span>
              <ArrowRight className="w-3.5 h-3.5" />
            </button>
          </div>

        </div>
      )}

    </div>
  );
}
