import React, { useState, useEffect } from 'react';
import {
  Layers,
  Sparkles,
  ArrowRight,
  AlertTriangle,
  AlertCircle,
  CheckCircle2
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

export default function ImbalanceTab({ overview, onOpenPreview, refreshTrigger, onNavigateTab }) {
  const [analysis, setAnalysis] = useState(null);
  const [loading, setLoading] = useState(true);
  const [unavailableMsg, setUnavailableMsg] = useState(null);

  const [method, setMethod] = useState('SMOTE');
  const [samplingStrategy, setSamplingStrategy] = useState('auto');
  const [kNeighbors, setKNeighbors] = useState(5);
  const [previewErr, setPreviewErr] = useState(null);

  useEffect(() => {
    loadAnalysis();
  }, [refreshTrigger, overview]);

  const loadAnalysis = async () => {
    setLoading(true);
    setUnavailableMsg(null);
    setPreviewErr(null);
    try {
      const res = await api.getImbalanceAnalysis();
      const data = res.data;
      setAnalysis(data);
      if (data?.recommended_method && data.recommended_method !== 'none') {
        setMethod(data.recommended_method);
      }
      if (data?.recommended_k_neighbors) {
        setKNeighbors(data.recommended_k_neighbors);
      }
    } catch (err) {
      setUnavailableMsg(
        err.response?.data?.detail ||
          "Le rééquilibrage des classes est disponible uniquement pour l'apprentissage supervisé de classification."
      );
      setAnalysis(null);
    } finally {
      setLoading(false);
    }
  };

  const handlePreview = async () => {
    setPreviewErr(null);
    try {
      const res = await api.previewImbalance(method, samplingStrategy, Number(kNeighbors));
      onOpenPreview({
        title: `Prévisualisation du rééquilibrage (${method})`,
        subtitle: `Variable cible : ${analysis.target_column} | Stratégie : ${samplingStrategy}`,
        previewData: res.data,
        actionType: 'imbalance',
        payload: {
          method,
          samplingStrategy,
          kNeighbors: Number(kNeighbors),
        },
      });
    } catch (err) {
      setPreviewErr(err.response?.data?.detail || err.message || 'Erreur lors de la simulation.');
    }
  };

  if (loading) {
    return (
      <div className="p-12 text-center text-zinc-500 font-mono text-xs">
        ANALYSE DE L'ÉQUILIBRE DES CLASSES EN COURS...
      </div>
    );
  }

  if (unavailableMsg || !analysis) {
    return (
      <div className="bg-[#09090b] border border-zinc-800 p-10 text-center space-y-3 rounded-xl">
        <div className="text-sm font-bold text-white uppercase tracking-wide">
          Module Désactivé pour cette Configuration
        </div>
        <p className="text-xs text-zinc-400 max-w-xl mx-auto">
          {unavailableMsg}
        </p>
      </div>
    );
  }

  const methodOptions = [
    { value: 'SMOTE', label: 'SMOTE (Suréchantillonnage synthétique)' },
    { value: 'RandomOverSampler', label: 'RandomOverSampler (Duplication aléatoire)' },
    { value: 'RandomUnderSampler', label: 'RandomUnderSampler (Sous-échantillonnage majoritaire)' },
  ];

  const strategyOptions = [
    { value: 'auto', label: 'auto (Équilibrage complet 1:1)' },
    { value: '0.5', label: '0.5 (Minoritaire = 50% Majoritaire)' },
    { value: '0.75', label: '0.75 (Minoritaire = 75% Majoritaire)' },
    { value: '1.0', label: '1.0 (Ratio 1:1 explicite)' },
  ];

  return (
    <div className="space-y-6">
      {/* Entête */}
      <div className="bg-[#09090b] border border-zinc-800 p-6 rounded-xl">
        <div className="text-[10px] uppercase font-bold tracking-[0.2em] text-[#3884F5] flex items-center space-x-1.5">
          <Layers className="w-3.5 h-3.5" />
          <span>RÉÉQUILIBRAGE DES CLASSES (SMOTE)</span>
        </div>
        <h3 className="text-base font-bold text-white mt-0.5">
          Audit &amp; Rééchantillonnage de la Variable Cible : {analysis.target_column}
        </h3>
        <p className="text-xs text-zinc-400 mt-0.5 max-w-3xl">
          Corrigez les déséquilibres sévères entre classes pour éviter que vos classifieurs n'ignorent la classe minoritaire.
        </p>
      </div>

      {/* Avertissement Data Leakage */}
      <div className="bg-amber-50 border border-amber-200 p-4 rounded-xl flex items-start space-x-3 text-xs text-amber-900">
        <AlertTriangle className="w-5 h-5 text-amber-600 shrink-0 mt-0.5" />
        <div className="space-y-1">
          <div className="font-bold uppercase tracking-wider text-[11px] text-amber-800">
            Vigilance Méthodologique — Fuite de Données (Data Leakage)
          </div>
          <p className="leading-relaxed text-[11px] text-amber-800">
            Appliquer SMOTE sur l'ensemble du jeu de données avant de séparer un jeu de test peut introduire des voisins
            synthétiques corrélés entre apprentissage et test. Pour une évaluation stricte sans fuite, utilisez aussi
            l'option <strong>« SMOTE dans chaque pli »</strong> dans l'onglet <strong>Validation Croisée</strong>.
          </p>
        </div>
      </div>

      {/* KPI */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
        <div className="bg-[#09090b] border border-zinc-800 p-4 rounded-xl">
          <div className="text-[10px] uppercase font-bold tracking-[0.18em] text-zinc-500">Observations</div>
          <div className="text-xl font-bold font-mono text-white mt-1">{analysis.total_rows}</div>
        </div>
        <div className="bg-[#09090b] border border-zinc-800 p-4 rounded-xl">
          <div className="text-[10px] uppercase font-bold tracking-[0.18em] text-zinc-500">Classes Distinctes</div>
          <div className="text-xl font-bold font-mono text-white mt-1">{analysis.classes_count}</div>
        </div>
        <div className="bg-[#09090b] border border-zinc-800 p-4 rounded-xl">
          <div className="text-[10px] uppercase font-bold tracking-[0.18em] text-zinc-500">Ratio Déséquilibre</div>
          <div className="text-xl font-bold font-mono text-amber-400 mt-1">{analysis.imbalance_ratio} : 1</div>
        </div>
        <div className="bg-[#09090b] border border-zinc-800 p-4 rounded-xl">
          <div className="text-[10px] uppercase font-bold tracking-[0.18em] text-zinc-500">Classe Minoritaire</div>
          <div className="text-xl font-bold font-mono text-white mt-1">{analysis.min_class_count}</div>
        </div>
      </div>

      {/* Graphique distribution des classes (style Recharts aligné OverviewDistributionsTab) */}
      <div className="bg-[#09090b] border border-zinc-800 p-6 space-y-4 rounded-xl">
        <div className="pb-3 border-b border-zinc-800 flex items-center justify-between">
          <div>
            <div className="text-[10px] uppercase font-bold tracking-[0.2em] text-zinc-500">
              DISTRIBUTION EMPIRIQUE DE LA CIBLE
            </div>
            <h3 className="text-sm font-bold uppercase tracking-wide text-white mt-0.5">
              Effectifs par Classe ({analysis.target_column})
            </h3>
          </div>
          <span className="text-[10px] uppercase px-2 py-0.5 bg-white border border-[#0A2472]/30 text-[#0A2472] font-semibold rounded">
            {analysis.is_imbalanced ? 'DÉSÉQUILIBRÉ' : 'ÉQUILIBRÉ'}
          </span>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
          <div className="lg:col-span-2 h-64 bg-zinc-950 border border-zinc-800 p-4 rounded-lg">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={analysis.distribution}>
                <CartesianGrid strokeDasharray="2 2" stroke="#CBD5E1" vertical={false} />
                <XAxis dataKey="class_label" stroke="#475569" fontSize={11} tickLine={false} fontFamily="monospace" />
                <YAxis stroke="#475569" fontSize={11} tickLine={false} fontFamily="monospace" />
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
                <Bar dataKey="count" fill="#0A2472" radius={[4, 4, 0, 0]} name="Effectif" />
              </BarChart>
            </ResponsiveContainer>
          </div>

          <div className="bg-zinc-950 border border-zinc-800 p-4 rounded-lg space-y-2.5 text-xs font-mono">
            <div className="text-[10px] uppercase font-bold tracking-[0.18em] text-zinc-500">
              DÉTAIL DES MODALITÉS
            </div>
            {analysis.distribution.map((d) => (
              <div key={d.class_label} className="flex items-center justify-between py-1.5 border-b border-zinc-900">
                <span className="font-bold text-white">{d.class_label}</span>
                <span className="text-zinc-400">
                  <strong className="text-white">{d.count}</strong> ({d.percentage}%)
                </span>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Blockers si matrice non prête */}
      {!analysis.is_ready && analysis.blockers?.length > 0 && (
        <div className="space-y-3">
          {analysis.blockers.map((b, i) => (
            <div
              key={i}
              className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 p-4 bg-rose-50 border border-rose-200 text-rose-800 rounded-xl text-xs font-semibold"
            >
              <div className="flex items-center space-x-2.5">
                <AlertCircle className="w-5 h-5 text-rose-600 shrink-0" />
                <span>{b.message}</span>
              </div>
              {onNavigateTab && b.target_tab && (
                <button
                  type="button"
                  onClick={() => onNavigateTab(b.target_tab)}
                  className="px-3 py-1.5 bg-white border border-rose-300 text-rose-700 hover:bg-rose-100 rounded-lg text-[11px] font-bold uppercase cursor-pointer shrink-0"
                >
                  Aller à l'étape requise
                </button>
              )}
            </div>
          ))}
        </div>
      )}

      {/* Recommandation & Contrôles */}
      <div className="bg-[#09090b] border border-zinc-800 p-5 space-y-4 rounded-xl">
        <div className="bg-zinc-950 border border-zinc-800/80 p-3.5 flex items-start space-x-3 text-xs rounded-lg">
          <div className="p-1 border border-zinc-700 bg-zinc-900 text-zinc-300 shrink-0 mt-0.5 rounded">
            <Sparkles className="w-3.5 h-3.5" />
          </div>
          <div className="space-y-1">
            <div className="flex items-center space-x-2 font-mono">
              <span className="text-[10px] uppercase font-bold text-zinc-400">RECOMMANDATION :</span>
              <span className="px-2 py-0.5 bg-white border border-[#0A2472]/30 text-[#0A2472] font-bold uppercase text-[10px] rounded">
                {analysis.recommended_method}
              </span>
            </div>
            <p className="text-zinc-400 leading-relaxed text-[11px]">{analysis.justification}</p>
          </div>
        </div>

        {previewErr && (
          <div className="p-3 bg-rose-50 border border-rose-200 text-rose-800 rounded-lg text-xs font-semibold flex items-center space-x-2">
            <AlertCircle className="w-4 h-4 text-rose-600 shrink-0" />
            <span>{previewErr}</span>
          </div>
        )}

        <div className="flex flex-wrap items-center justify-between gap-3 pt-2 border-t border-zinc-900">
          <div className="flex flex-wrap items-center gap-3">
            <CustomSelect
              value={method}
              onChange={setMethod}
              options={methodOptions}
              disabled={!analysis.is_ready}
              style={{ minWidth: '280px' }}
            />

            <CustomSelect
              value={samplingStrategy}
              onChange={setSamplingStrategy}
              options={strategyOptions}
              disabled={!analysis.is_ready}
              style={{ minWidth: '240px' }}
            />

            {method === 'SMOTE' && (
              <div className="flex items-center space-x-2 text-xs font-mono text-zinc-400">
                <span>k_neighbors :</span>
                <input
                  type="number"
                  min={1}
                  max={Math.max(1, analysis.min_class_count - 1)}
                  value={kNeighbors}
                  disabled={!analysis.is_ready}
                  onChange={(e) => setKNeighbors(Number(e.target.value))}
                  className="w-16 px-2 py-1.5 text-xs font-mono border border-zinc-800 rounded-lg"
                />
              </div>
            )}

            {method === analysis.recommended_method && (
              <span className="text-[10px] font-mono text-[#0A2472] bg-white border border-[#0A2472]/30 px-2 py-0.5 font-semibold uppercase rounded flex items-center space-x-1">
                <CheckCircle2 className="w-3 h-3 text-[#0A2472]" />
                <span>RECOMMANDATION RETENUE</span>
              </span>
            )}
          </div>

          <button
            type="button"
            onClick={handlePreview}
            disabled={!analysis.is_ready}
            className="flex items-center space-x-2 px-4 py-2 text-xs font-bold uppercase tracking-wider bg-zinc-100 hover:bg-white text-zinc-950 border border-zinc-200 rounded-lg transition-all cursor-pointer shadow-xs disabled:opacity-40 disabled:cursor-not-allowed"
          >
            <span>PRÉVISUALISER &amp; VALIDER</span>
            <ArrowRight className="w-3.5 h-3.5" />
          </button>
        </div>
      </div>
    </div>
  );
}
