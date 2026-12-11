import React, { useState, useEffect } from 'react';
import {
  Wrench,
  Sparkles,
  ArrowRight,
  AlertCircle,
  X,
  Plus
} from 'lucide-react';
import { api } from '../services/api';
import CustomSelect from './CustomSelect';

const DATETIME_PARTS = [
  { id: 'year', label: 'Année (year)' },
  { id: 'month', label: 'Mois (month)' },
  { id: 'day', label: 'Jour (day)' },
  { id: 'dayofweek', label: 'Jour semaine (dayofweek)' },
  { id: 'hour', label: 'Heure (hour)' },
];

export default function FeatureEngineeringTab({ overview, onOpenPreview, refreshTrigger }) {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [errorMsg, setErrorMsg] = useState(null);

  // Manual builder state
  const [operation, setOperation] = useState('numeric_interaction');
  const [colA, setColA] = useState('');
  const [colB, setColB] = useState('');
  const [interactionType, setInteractionType] = useState('ratio');
  const [customName, setCustomName] = useState('');

  const [dtCol, setDtCol] = useState('');
  const [dtParts, setDtParts] = useState(['year', 'month', 'day', 'dayofweek']);
  const [dtDropOriginal, setDtDropOriginal] = useState(false);

  const [polyCols, setPolyCols] = useState([]);
  const [binCol, setBinCol] = useState('');
  const [binStrategy, setBinStrategy] = useState('quantile');
  const [binCount, setBinCount] = useState(4);
  const [dropCols, setDropCols] = useState([]);

  useEffect(() => {
    loadSuggestions();
  }, [refreshTrigger, overview]);

  const loadSuggestions = async () => {
    setLoading(true);
    try {
      const res = await api.getFeatureEngineeringSuggestions();
      const payload = res.data || {};
      setData(payload);

      const numCols = payload.eligible_numeric || [];
      const dtCols = payload.eligible_datetime || [];

      if (numCols.length >= 1) {
        setColA((prev) => (numCols.includes(prev) ? prev : numCols[0]));
        setBinCol((prev) => (numCols.includes(prev) ? prev : numCols[0]));
        setPolyCols((prev) => {
          const valid = prev.filter((c) => numCols.includes(c));
          return valid.length > 0 ? valid : [numCols[0]];
        });
      } else {
        setColA('');
        setBinCol('');
        setPolyCols([]);
      }

      if (numCols.length >= 2) {
        setColB((prev) => (numCols.includes(prev) && prev !== numCols[0] ? prev : numCols[1]));
      } else {
        setColB('');
      }

      if (dtCols.length >= 1) {
        setDtCol((prev) => (dtCols.includes(prev) ? prev : dtCols[0]));
      } else {
        setDtCol('');
      }

      setDropCols((prev) => prev.filter((c) => (payload.eligible_all_features || []).includes(c)));
    } catch (err) {
      console.error('Erreur chargement suggestions Feature Engineering:', err);
    } finally {
      setLoading(false);
    }
  };

  const triggerPreview = async (op, columns, params, title, subtitle) => {
    setErrorMsg(null);
    try {
      const res = await api.previewFeatureEngineering(op, columns, params);
      onOpenPreview({
        title,
        subtitle,
        previewData: res.data,
        actionType: 'feature_engineering',
        payload: {
          operation: op,
          columns,
          params,
        },
      });
    } catch (err) {
      setErrorMsg(err.response?.data?.detail || err.message || 'Erreur lors de la prévisualisation.');
    }
  };

  const handleManualPreview = () => {
    if (operation === 'numeric_interaction') {
      if (!colA || !colB) {
        setErrorMsg('Sélectionnez 2 variables numériques pour créer une interaction.');
        return;
      }
      triggerPreview(
        'numeric_interaction',
        [colA, colB],
        { interaction_type: interactionType, new_column_name: customName },
        `Prévisualisation d'interaction : ${colA} & ${colB}`,
        `Opération : ${interactionType.toUpperCase()}`
      );
    } else if (operation === 'datetime_extract') {
      if (!dtCol) {
        setErrorMsg('Aucune colonne temporelle sélectionnée.');
        return;
      }
      triggerPreview(
        'datetime_extract',
        [dtCol],
        { parts: dtParts, drop_original: dtDropOriginal },
        `Extraction temporelle : ${dtCol}`,
        `Composantes : ${dtParts.join(', ')}`
      );
    } else if (operation === 'polynomial') {
      if (polyCols.length === 0) {
        setErrorMsg('Sélectionnez au moins 1 variable numérique (max 3).');
        return;
      }
      triggerPreview(
        'polynomial',
        polyCols,
        { degree: 2 },
        `Génération polynomiale (Degré 2)`,
        `Variables sources : ${polyCols.join(', ')}`
      );
    } else if (operation === 'binning') {
      if (!binCol) {
        setErrorMsg('Sélectionnez une variable numérique à discrétiser.');
        return;
      }
      triggerPreview(
        'binning',
        [binCol],
        { strategy: binStrategy, n_bins: Number(binCount) },
        `Discrétisation : ${binCol}`,
        `Stratégie : ${binStrategy === 'quantile' ? 'Quantiles' : 'Largeur uniforme'} (${binCount} classes)`
      );
    } else if (operation === 'drop_features') {
      if (dropCols.length === 0) {
        setErrorMsg('Sélectionnez au moins une variable à supprimer.');
        return;
      }
      triggerPreview(
        'drop_features',
        dropCols,
        { reason: 'manual_selection' },
        `Suppression de variables explicatives`,
        `${dropCols.length} colonne(s) ciblée(s)`
      );
    }
  };

  const togglePolyCol = (col) => {
    setPolyCols((prev) => {
      if (prev.includes(col)) return prev.filter((c) => c !== col);
      if (prev.length >= 3) return prev;
      return [...prev, col];
    });
  };

  const toggleDropCol = (col) => {
    setDropCols((prev) => (prev.includes(col) ? prev.filter((c) => c !== col) : [...prev, col]));
  };

  const toggleDtPart = (part) => {
    setDtParts((prev) => (prev.includes(part) ? prev.filter((p) => p !== part) : [...prev, part]));
  };

  if (loading) {
    return (
      <div className="p-12 text-center text-zinc-500 font-mono text-xs">
        ANALYSE DES OPPORTUNITÉS D'INGÉNIERIE DE CARACTÉRISTIQUES...
      </div>
    );
  }

  const suggestions = data?.suggestions || [];
  const numCols = data?.eligible_numeric || [];
  const dtCols = data?.eligible_datetime || [];
  const allFeatures = data?.eligible_all_features || [];

  const operationOptions = [
    { value: 'numeric_interaction', label: 'Interaction Numérique (Ratio, Produit, Somme, Différence)' },
    { value: 'datetime_extract', label: 'Extraction Temporelle (Année, Mois, Jour, Heure)' },
    { value: 'polynomial', label: 'Variables Polynomiales (Degré 2)' },
    { value: 'binning', label: 'Discrétisation / Binning (Quantiles ou Uniforme)' },
    { value: 'drop_features', label: 'Suppression de Variables Redondantes' },
  ];

  return (
    <div className="space-y-6">
      {/* Entête */}
      <div className="bg-[#09090b] border border-zinc-800 p-6 rounded-xl flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <div className="text-[10px] uppercase font-bold tracking-[0.2em] text-[#3884F5] flex items-center space-x-1.5">
            <Wrench className="w-3.5 h-3.5" />
            <span>INGÉNIERIE DE CARACTÉRISTIQUES</span>
          </div>
          <h3 className="text-base font-bold text-white mt-0.5">
            Création de Variables &amp; Réduction de Redondance
          </h3>
          <p className="text-xs text-zinc-400 mt-0.5 max-w-3xl">
            Enrichissez l'espace des descripteurs (composantes calendaires, ratios protégés contre la division par zéro,
            termes polynomiaux de degré 2, discrétisation) ou éliminez la colinéarité sans altérer la variable cible.
          </p>
        </div>
      </div>

      {/* Alerte d'erreur */}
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

      {/* Suggestions Automatiques */}
      <div className="bg-[#09090b] border border-zinc-800 p-6 space-y-4 rounded-xl">
        <div className="pb-3 border-b border-zinc-800 flex items-center justify-between">
          <div>
            <div className="text-[10px] uppercase font-bold tracking-[0.2em] text-zinc-500">
              RECOMMANDATIONS CONTEXTUELLES
            </div>
            <h3 className="text-sm font-bold uppercase tracking-wide text-white mt-0.5">
              Pistes Automatiques Détectées ({suggestions.length})
            </h3>
          </div>
        </div>

        {suggestions.length === 0 ? (
          <div className="py-8 text-center text-zinc-500 font-mono text-xs">
            AUCUNE SUGGESTION AUTOMATIQUE SUPPLÉMENTAIRE POUR LA STRUCTURE ACTUELLE.
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {suggestions.map((s) => (
              <div
                key={s.id}
                className="bg-zinc-950 border border-zinc-800 hover:border-zinc-700 p-4 rounded-xl flex flex-col justify-between space-y-3 transition-colors"
              >
                <div className="space-y-2">
                  <div className="flex items-center justify-between gap-2">
                    <span className="font-bold text-sm text-white font-mono">{s.title}</span>
                    <span className="text-[10px] uppercase px-2 py-0.5 bg-white border border-[#0A2472]/30 text-[#0A2472] font-semibold rounded shrink-0">
                      {s.badge}
                    </span>
                  </div>
                  <p className="text-xs text-zinc-400 leading-relaxed">{s.description}</p>
                </div>

                <div className="flex items-center justify-between pt-2 border-t border-zinc-900 gap-2">
                  <div className="text-[10px] font-mono text-zinc-500 truncate">
                    CIBLE : <strong className="text-zinc-300">{s.columns.join(', ')}</strong>
                  </div>
                  <button
                    type="button"
                    onClick={() =>
                      triggerPreview(s.operation, s.columns, s.params, s.title, `Suggestion : ${s.badge}`)
                    }
                    className="flex items-center space-x-1.5 px-3.5 py-1.5 text-xs font-bold uppercase tracking-wider bg-zinc-100 hover:bg-white text-zinc-950 border border-zinc-200 rounded-lg transition-all cursor-pointer shrink-0"
                  >
                    <span>PRÉVISUALISER</span>
                    <ArrowRight className="w-3.5 h-3.5" />
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Constructeur Manuel */}
      <div className="bg-[#09090b] border border-zinc-800 p-6 space-y-5 rounded-xl">
        <div className="pb-3 border-b border-zinc-800 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <div>
            <div className="text-[10px] uppercase font-bold tracking-[0.2em] text-[#3884F5] flex items-center space-x-1.5">
              <Plus className="w-3.5 h-3.5" />
              <span>ATELIER PERSONNALISÉ</span>
            </div>
            <h3 className="text-sm font-bold uppercase tracking-wide text-white mt-0.5">
              Constructeur d'Opérations Sur Mesure
            </h3>
          </div>

          <CustomSelect
            value={operation}
            onChange={(val) => {
              setOperation(val);
              setErrorMsg(null);
            }}
            options={operationOptions}
            style={{ minWidth: '320px' }}
          />
        </div>

        {/* Formulaire dynamique selon l'opération */}
        {operation === 'numeric_interaction' && (
          <div className="grid grid-cols-1 md:grid-cols-4 gap-4 items-end">
            <div className="space-y-1.5">
              <label className="text-[10px] font-mono uppercase font-bold text-zinc-400 block">Variable A</label>
              <CustomSelect
                value={colA}
                onChange={setColA}
                options={numCols}
                placeholder="Aucune variable numérique..."
                className="w-full"
              />
            </div>
            <div className="space-y-1.5">
              <label className="text-[10px] font-mono uppercase font-bold text-zinc-400 block">Opérateur</label>
              <CustomSelect
                value={interactionType}
                onChange={setInteractionType}
                options={[
                  { value: 'ratio', label: 'Ratio (A ÷ B)' },
                  { value: 'product', label: 'Produit (A × B)' },
                  { value: 'sum', label: 'Somme (A + B)' },
                  { value: 'difference', label: 'Différence (A − B)' },
                ]}
                className="w-full"
              />
            </div>
            <div className="space-y-1.5">
              <label className="text-[10px] font-mono uppercase font-bold text-zinc-400 block">Variable B</label>
              <CustomSelect
                value={colB}
                onChange={setColB}
                options={numCols}
                placeholder="Aucune variable numérique..."
                className="w-full"
              />
            </div>
            <div className="space-y-1.5">
              <label className="text-[10px] font-mono uppercase font-bold text-zinc-400 block">
                Nom personnalisé (optionnel)
              </label>
              <input
                type="text"
                value={customName}
                onChange={(e) => setCustomName(e.target.value)}
                placeholder="ex: revenu_par_mois"
                className="w-full px-3 py-2 text-xs font-mono border border-zinc-800 rounded-lg"
              />
            </div>
          </div>
        )}

        {operation === 'datetime_extract' && (
          <div className="space-y-4">
            {dtCols.length === 0 ? (
              <div className="text-xs font-mono text-zinc-500 p-4 bg-zinc-950 border border-zinc-800 rounded-lg">
                Aucune colonne de type Temporelle détectée dans le jeu de données actif.
              </div>
            ) : (
              <div className="space-y-4">
                <div className="flex flex-wrap items-center gap-4">
                  <div className="space-y-1.5">
                    <label className="text-[10px] font-mono uppercase font-bold text-zinc-400 block">
                      Colonne Temporelle
                    </label>
                    <CustomSelect value={dtCol} onChange={setDtCol} options={dtCols} style={{ minWidth: '220px' }} />
                  </div>

                  <label className="flex items-center space-x-2 text-xs text-zinc-300 font-mono cursor-pointer mt-5">
                    <input
                      type="checkbox"
                      checked={dtDropOriginal}
                      onChange={(e) => setDtDropOriginal(e.target.checked)}
                      className="rounded border-zinc-700 text-[#0A2472] focus:ring-0"
                    />
                    <span>Supprimer la colonne date d'origine après extraction</span>
                  </label>
                </div>

                <div className="flex flex-wrap gap-2">
                  {DATETIME_PARTS.map((p) => {
                    const active = dtParts.includes(p.id);
                    return (
                      <button
                        key={p.id}
                        type="button"
                        onClick={() => toggleDtPart(p.id)}
                        className={`px-3 py-1.5 text-xs font-mono border rounded-lg cursor-pointer transition-all ${
                          active
                            ? 'bg-white border-[#0A2472] text-[#0A2472] font-bold'
                            : 'bg-zinc-950 border-zinc-800 text-zinc-400'
                        }`}
                      >
                        {p.label}
                      </button>
                    );
                  })}
                </div>
              </div>
            )}
          </div>
        )}

        {operation === 'polynomial' && (
          <div className="space-y-3">
            <div className="text-[11px] font-mono text-zinc-400">
              Sélectionnez jusqu'à 3 variables numériques pour générer les carrés et termes croisés (degré 2) :
            </div>
            <div className="flex flex-wrap gap-2">
              {numCols.map((col) => {
                const selected = polyCols.includes(col);
                return (
                  <button
                    key={col}
                    type="button"
                    onClick={() => togglePolyCol(col)}
                    className={`px-3 py-1.5 text-xs font-mono border rounded-lg cursor-pointer transition-all ${
                      selected
                        ? 'bg-white border-[#0A2472] text-[#0A2472] font-bold'
                        : 'bg-zinc-950 border-zinc-800 text-zinc-400'
                    }`}
                  >
                    {col}
                  </button>
                );
              })}
            </div>
          </div>
        )}

        {operation === 'binning' && (
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4 items-end">
            <div className="space-y-1.5">
              <label className="text-[10px] font-mono uppercase font-bold text-zinc-400 block">
                Variable Numérique
              </label>
              <CustomSelect value={binCol} onChange={setBinCol} options={numCols} className="w-full" />
            </div>
            <div className="space-y-1.5">
              <label className="text-[10px] font-mono uppercase font-bold text-zinc-400 block">
                Stratégie de Découpage
              </label>
              <CustomSelect
                value={binStrategy}
                onChange={setBinStrategy}
                options={[
                  { value: 'quantile', label: 'Quantiles (Effectifs égaux — qcut)' },
                  { value: 'uniform', label: 'Intervalles égaux (Largeur uniforme — cut)' },
                ]}
                className="w-full"
              />
            </div>
            <div className="space-y-1.5">
              <label className="text-[10px] font-mono uppercase font-bold text-zinc-400 block">
                Nombre de classes (2–10)
              </label>
              <CustomSelect
                value={binCount}
                onChange={(val) => setBinCount(Number(val))}
                options={[
                  { value: 3, label: '3 classes' },
                  { value: 4, label: '4 classes (Quartiles)' },
                  { value: 5, label: '5 classes (Quintiles)' },
                  { value: 8, label: '8 classes' },
                  { value: 10, label: '10 classes (Déciles)' },
                ]}
                className="w-full"
              />
            </div>
          </div>
        )}

        {operation === 'drop_features' && (
          <div className="space-y-3">
            <div className="text-[11px] font-mono text-zinc-400">
              Sélectionnez les variables explicatives à retirer de la matrice (la variable cible est protégée) :
            </div>
            <div className="flex flex-wrap gap-2">
              {allFeatures.map((col) => {
                const selected = dropCols.includes(col);
                return (
                  <button
                    key={col}
                    type="button"
                    onClick={() => toggleDropCol(col)}
                    className={`px-3 py-1.5 text-xs font-mono border rounded-lg cursor-pointer transition-all ${
                      selected
                        ? 'bg-rose-50 border-rose-500 text-rose-700 font-bold'
                        : 'bg-zinc-950 border-zinc-800 text-zinc-400'
                    }`}
                  >
                    {col}
                  </button>
                );
              })}
            </div>
          </div>
        )}

        <div className="flex justify-end pt-3 border-t border-zinc-900">
          <button
            type="button"
            onClick={handleManualPreview}
            className="flex items-center space-x-2 px-4 py-2 text-xs font-bold uppercase tracking-wider bg-zinc-100 hover:bg-white text-zinc-950 border border-zinc-200 rounded-lg transition-all cursor-pointer shadow-xs"
          >
            <span>PRÉVISUALISER &amp; VALIDER</span>
            <ArrowRight className="w-3.5 h-3.5" />
          </button>
        </div>
      </div>
    </div>
  );
}
