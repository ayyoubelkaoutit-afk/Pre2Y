import React, { useState, useEffect } from 'react';
import {
  Gauge,
  Play,
  AlertCircle,
  ShieldCheck,
  X
} from 'lucide-react';
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
  CartesianGrid
} from 'recharts';
import { api } from '../services/api';
import CustomSelect from './CustomSelect';

export default function CrossValidationTab({ overview, refreshTrigger }) {
  const [cvFolds, setCvFolds] = useState(5);
  const [strategy, setStrategy] = useState('stratified_kfold');
  const [modelType, setModelType] = useState('random_forest');
  const [applySmoteInFold, setApplySmoteInFold] = useState(false);

  const [running, setRunning] = useState(false);
  const [errorMsg, setErrorMsg] = useState(null);
  const [result, setResult] = useState(null);

  const isSupervised = overview?.task_type === 'supervised' && Boolean(overview?.target_column);
  const isClassification = overview?.target_analysis?.target_type !== 'regression';

  useEffect(() => {
    setResult(null);
    setErrorMsg(null);
    if (!isClassification) {
      setStrategy('kfold');
      setApplySmoteInFold(false);
    }
  }, [refreshTrigger, overview?.target_column, overview?.task_type]);

  const handleRun = async () => {
    setRunning(true);
    setErrorMsg(null);
    try {
      const res = await api.runCrossValidation({
        cv_folds: Number(cvFolds),
        strategy: isClassification ? strategy : 'kfold',
        model_type: modelType,
        apply_smote_in_fold: isClassification ? applySmoteInFold : false,
      });
      setResult(res.data);
    } catch (err) {
      setErrorMsg(err.response?.data?.detail || err.message || 'Erreur lors de la validation croisée.');
    } finally {
      setRunning(false);
    }
  };

  if (!isSupervised) {
    return (
      <div className="bg-[#09090b] border border-zinc-800 p-10 text-center space-y-3 rounded-xl">
        <div className="text-sm font-bold text-white uppercase tracking-wide">
          Mode Supervisé Requis
        </div>
        <p className="text-xs text-zinc-400 max-w-xl mx-auto">
          Veuillez activer l'Apprentissage Supervisé et sélectionner une Variable Cible dans l'étape 1 (Ingestion et Cible)
          pour exécuter le benchmark par validation croisée.
        </p>
      </div>
    );
  }

  const foldMetricKeys = result?.folds?.length > 0
    ? Object.keys(result.folds[0]).filter((k) => !['fold', 'train_size', 'test_size'].includes(k))
    : [];

  return (
    <div className="space-y-6">
      {/* Entête */}
      <div className="bg-[#09090b] border border-zinc-800 p-6 rounded-xl flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <div className="text-[10px] uppercase font-bold tracking-[0.2em] text-[#3884F5] flex items-center space-x-1.5">
            <Gauge className="w-3.5 h-3.5" />
            <span>BENCHMARK EN LECTURE SEULE · ZÉRO MUTATION</span>
          </div>
          <h3 className="text-base font-bold text-white mt-0.5">
            Validation Croisée &amp; Évaluation du Pipeline Prétraité
          </h3>
          <p className="text-xs text-zinc-400 mt-0.5 max-w-3xl">
            Mesurez la performance réelle de votre matrice nettoyée sur la cible{' '}
            <strong className="text-white">{overview?.target_column}</strong> sans modifier les données ni l'historique.
          </p>
        </div>

        <button
          type="button"
          onClick={handleRun}
          disabled={running}
          className="flex items-center space-x-2 px-5 py-2.5 text-xs font-bold uppercase tracking-wider bg-[#0A2472] hover:bg-[#1649B8] text-white rounded-lg transition-all cursor-pointer shadow-sm shrink-0 disabled:opacity-50 btn-on-dark"
          style={{ background: '#0A2472', color: '#FFFFFF' }}
        >
          <Play className="w-3.5 h-3.5" style={{ color: '#FFFFFF' }} />
          <span style={{ color: '#FFFFFF' }}>
            {running ? 'CALCUL EN COURS...' : 'LANCER LE BENCHMARK'}
          </span>
        </button>
      </div>

      {/* Panneau de configuration */}
      <div className="bg-[#09090b] border border-zinc-800 p-5 space-y-4 rounded-xl">
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          <div className="space-y-1.5">
            <label className="text-[10px] font-mono uppercase font-bold text-zinc-400 block">
              Estimateur de Référence
            </label>
            <CustomSelect
              value={modelType}
              onChange={setModelType}
              options={[
                { value: 'random_forest', label: 'Random Forest (Forêt Aléatoire)' },
                {
                  value: 'logistic_or_ridge',
                  label: isClassification ? 'Régression Logistique (+ StandardScaler)' : 'Régression Ridge L2 (+ StandardScaler)',
                },
                { value: 'gradient_boosting', label: 'Gradient Boosting' },
              ]}
              className="w-full"
            />
          </div>

          <div className="space-y-1.5">
            <label className="text-[10px] font-mono uppercase font-bold text-zinc-400 block">
              Nombre de Plis (K-Folds)
            </label>
            <CustomSelect
              value={cvFolds}
              onChange={(val) => setCvFolds(Number(val))}
              options={[
                { value: 3, label: '3 plis (Rapide)' },
                { value: 5, label: '5 plis (Standard académique)' },
                { value: 10, label: '10 plis (Haute précision)' },
              ]}
              className="w-full"
            />
          </div>

          <div className="space-y-1.5">
            <label className="text-[10px] font-mono uppercase font-bold text-zinc-400 block">
              Stratégie de Découpage
            </label>
            <CustomSelect
              value={isClassification ? strategy : 'kfold'}
              onChange={setStrategy}
              disabled={!isClassification}
              options={
                isClassification
                  ? [
                      { value: 'stratified_kfold', label: 'Stratified K-Fold (Préserve les proportions)' },
                      { value: 'kfold', label: 'K-Fold Standard' },
                    ]
                  : [{ value: 'kfold', label: 'K-Fold Standard (Régression)' }]
              }
              className="w-full"
            />
          </div>
        </div>

        {isClassification && (
          <div className="pt-3 border-t border-zinc-900 flex items-center justify-between flex-wrap gap-2">
            <label className="flex items-center space-x-2 text-xs text-zinc-300 font-mono cursor-pointer">
              <input
                type="checkbox"
                checked={applySmoteInFold}
                onChange={(e) => setApplySmoteInFold(e.target.checked)}
                className="rounded border-zinc-700 text-[#0A2472] focus:ring-0"
              />
              <span>
                Appliquer SMOTE uniquement dans chaque pli d'entraînement (Pipeline Imblearn — Zéro Data Leakage)
              </span>
            </label>

            <span className="text-[10px] font-mono text-[#0A2472] bg-white border border-[#0A2472]/30 px-2 py-0.5 rounded font-semibold flex items-center space-x-1">
              <ShieldCheck className="w-3 h-3" />
              <span>PIPELINE ISOLÉ PAR PLI</span>
            </span>
          </div>
        )}
      </div>

      {/* Erreur bloquante */}
      {errorMsg && (
        <div className="flex items-center justify-between p-4 bg-rose-50 border border-rose-200 text-rose-800 rounded-xl shadow-sm text-xs font-semibold">
          <div className="flex items-center space-x-2.5">
            <AlertCircle className="w-5 h-5 text-rose-600 shrink-0" />
            <span>{errorMsg}</span>
          </div>
          <button
            type="button"
            onClick={() => setErrorMsg(null)}
            className="p-1 hover:bg-rose-100 rounded text-rose-600 transition-colors cursor-pointer"
          >
            <X className="w-4 h-4" />
          </button>
        </div>
      )}

      {/* Résultats du Benchmark */}
      {result && (
        <div className="space-y-6">
          {/* KPIs Moyenne ± Écart-type */}
          <div className="grid grid-cols-2 md:grid-cols-5 gap-3">
            {Object.entries(result.metrics_summary || {}).map(([k, info]) => (
              <div key={k} className="bg-[#09090b] border border-zinc-800 p-4 rounded-xl">
                <div className="text-[10px] uppercase font-bold tracking-[0.16em] text-zinc-500">
                  {info.label}
                </div>
                <div className="text-xl font-bold font-mono text-white mt-1">
                  {info.mean}
                </div>
                <div className="text-[11px] font-mono text-zinc-400 mt-0.5">
                  ± {info.std}
                </div>
              </div>
            ))}
          </div>

          {/* Tableau par pli & Top Feature Importances */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            {/* Tableau des plis */}
            <div className="bg-[#09090b] border border-zinc-800 p-6 space-y-4 rounded-xl">
              <div className="pb-3 border-b border-zinc-800 flex items-center justify-between">
                <div>
                  <div className="text-[10px] uppercase font-bold tracking-[0.2em] text-zinc-500">
                    DÉTAIL DES PLIS
                  </div>
                  <h3 className="text-sm font-bold uppercase tracking-wide text-white mt-0.5">
                    {result.model_label} ({result.cv_folds} Plis)
                  </h3>
                </div>
                {result.apply_smote_in_fold && (
                  <span className="text-[10px] uppercase px-2 py-0.5 bg-white border border-[#0A2472]/30 text-[#0A2472] font-semibold rounded">
                    SMOTE IN-FOLD
                  </span>
                )}
              </div>

              <div className="overflow-x-auto border border-zinc-800 rounded-lg bg-zinc-950">
                <table className="w-full text-left text-xs border-collapse font-mono">
                  <thead>
                    <tr className="bg-zinc-900 text-zinc-400 font-semibold border-b border-zinc-800 text-[10px] uppercase">
                      <th className="p-2.5 border-r border-zinc-800 text-center">Pli</th>
                      <th className="p-2.5 border-r border-zinc-800 text-right">Train / Test</th>
                      {foldMetricKeys.map((mk) => (
                        <th key={mk} className="p-2.5 border-r border-zinc-800 text-right">
                          {mk}
                        </th>
                      ))}
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-zinc-900 text-[11px]">
                    {result.folds.map((f) => (
                      <tr key={f.fold} className="hover:bg-zinc-900/40 text-zinc-300">
                        <td className="p-2.5 border-r border-zinc-800 text-center font-bold text-white">#{f.fold}</td>
                        <td className="p-2.5 border-r border-zinc-800 text-right">
                          {f.train_size} / {f.test_size}
                        </td>
                        {foldMetricKeys.map((mk) => (
                          <td key={mk} className="p-2.5 border-r border-zinc-800 text-right font-bold text-white">
                            {f[mk]}
                          </td>
                        ))}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>

            {/* Importance des variables (Recharts) */}
            <div className="bg-[#09090b] border border-zinc-800 p-6 space-y-4 rounded-xl">
              <div className="pb-3 border-b border-zinc-800">
                <div className="text-[10px] uppercase font-bold tracking-[0.2em] text-zinc-500">
                  INTERPRÉTABILITÉ
                </div>
                <h3 className="text-sm font-bold uppercase tracking-wide text-white mt-0.5">
                  Top 15 Variables les Plus Contributives
                </h3>
              </div>

              {result.feature_importances?.length > 0 ? (
                <div className="h-72 bg-zinc-950 border border-zinc-800 p-4 rounded-lg">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={result.feature_importances} layout="vertical" margin={{ left: 10, right: 20 }}>
                      <CartesianGrid strokeDasharray="2 2" stroke="#CBD5E1" horizontal={false} />
                      <XAxis type="number" stroke="#475569" fontSize={10} tickLine={false} fontFamily="monospace" />
                      <YAxis
                        type="category"
                        dataKey="feature"
                        stroke="#475569"
                        fontSize={10}
                        tickLine={false}
                        width={120}
                        fontFamily="monospace"
                      />
                      <Tooltip
                        contentStyle={{
                          backgroundColor: '#FFFFFF',
                          borderColor: '#CBD5E1',
                          borderRadius: '8px',
                          fontSize: '11px',
                          fontFamily: 'monospace',
                          color: '#0F172A'
                        }}
                      />
                      <Bar dataKey="importance" fill="#0A2472" radius={[0, 4, 4, 0]} name="Importance" />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              ) : (
                <div className="py-12 text-center text-zinc-500 font-mono text-xs">
                  IMPORTANCE DES VARIABLES NON DISPONIBLE POUR CET ESTIMATEUR.
                </div>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
