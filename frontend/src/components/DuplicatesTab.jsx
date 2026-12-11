import React, { useState, useEffect } from 'react';
import { 
  Copy, 
  Trash2, 
  Filter, 
  ArrowRight, 
  Columns, 
  Rows, 
  CheckCircle2, 
  AlertTriangle 
} from 'lucide-react';
import { api } from '../services/api';

export default function DuplicatesTab({ overview, onOpenPreview, refreshTrigger }) {
  const [dupData, setDupData] = useState(null);
  const [loading, setLoading] = useState(true);
  
  // Row duplication state
  const [selectedSubsetCols, setSelectedSubsetCols] = useState([]);
  const [useAllCols, setUseAllCols] = useState(true);
  const [strategy, setStrategy] = useState('first');

  // Column duplication state
  const [selectedDupColsToDrop, setSelectedDupColsToDrop] = useState([]);

  useEffect(() => {
    loadDuplicates();
  }, [refreshTrigger, useAllCols, selectedSubsetCols]);

  const loadDuplicates = async () => {
    setLoading(true);
    try {
      const cols = useAllCols ? null : selectedSubsetCols;
      const res = await api.detectDuplicates(cols);
      setDupData(res.data);
      // Auto-select redundant duplicate columns (keeping primary column)
      if (res.data?.duplicate_column_groups?.length > 0) {
        const autoSelected = [];
        res.data.duplicate_column_groups.forEach(g => {
          if (g.duplicate_columns && g.duplicate_columns.length > 0) {
            autoSelected.push(...g.duplicate_columns);
          }
        });
        setSelectedDupColsToDrop(autoSelected);
      } else {
        setSelectedDupColsToDrop([]);
      }
    } catch (err) {
      console.error('Erreur lors de la détection des doublons:', err);
    } finally {
      setLoading(false);
    }
  };

  const handleToggleCol = (col) => {
    setUseAllCols(false);
    if (selectedSubsetCols.includes(col)) {
      const updated = selectedSubsetCols.filter((c) => c !== col);
      if (updated.length === 0) setUseAllCols(true);
      setSelectedSubsetCols(updated);
    } else {
      setSelectedSubsetCols([...selectedSubsetCols, col]);
    }
  };

  const handleSelectAllCols = () => {
    setUseAllCols(true);
    setSelectedSubsetCols([]);
  };

  const handleToggleDupColToDrop = (col) => {
    if (selectedDupColsToDrop.includes(col)) {
      setSelectedDupColsToDrop(selectedDupColsToDrop.filter(c => c !== col));
    } else {
      setSelectedDupColsToDrop([...selectedDupColsToDrop, col]);
    }
  };

  // Preview & drop duplicate columns
  const handlePreviewDropColumns = async () => {
    if (selectedDupColsToDrop.length === 0) return;
    try {
      const res = await api.previewDuplicateColumns(selectedDupColsToDrop);
      onOpenPreview({
        title: `Suppression de colonnes dupliquées`,
        subtitle: `${selectedDupColsToDrop.length} colonne(s) identique(s) sélectionnée(s)`,
        previewData: res.data,
        actionType: 'duplicate_columns',
        payload: {
          columns: selectedDupColsToDrop
        }
      });
    } catch (err) {
      alert(`Erreur de prévisualisation : ${err.response?.data?.detail || err.message}`);
    }
  };

  // Preview & deduplicate rows
  const handlePreviewRows = async () => {
    try {
      const cols = useAllCols ? null : selectedSubsetCols;
      const res = await api.previewDuplicates(cols, strategy);
      onOpenPreview({
        title: `Prévisualisation de la déduplication de lignes`,
        subtitle: `Stratégie : ${strategy.toUpperCase()} (${cols ? `${cols.length} variables ciblées` : 'Toutes les variables'})`,
        previewData: res.data,
        actionType: 'duplicates',
        payload: {
          subsetColumns: cols,
          strategy
        }
      });
    } catch (err) {
      alert(`Erreur de prévisualisation : ${err.response?.data?.detail || err.message}`);
    }
  };

  const sampleCols = dupData?.sample_duplicates?.length > 0 ? Object.keys(dupData.sample_duplicates[0]) : [];
  const dupColGroups = dupData?.duplicate_column_groups || [];

  return (
    <div className="space-y-8">
      
      {/* Ligne des KPI globaux */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <div className="bg-[#09090b] border border-zinc-800 p-4 rounded-xl">
          <div className="text-[10px] uppercase font-bold tracking-[0.18em] text-zinc-500">Colonnes Dupliquées</div>
          <div className="text-2xl font-bold font-mono text-amber-400 mt-1">
            {dupColGroups.reduce((acc, g) => acc + g.duplicate_columns.length, 0)}
          </div>
          <div className="text-[10px] font-mono text-zinc-500 mt-0.5">
            DANS {dupColGroups.length} GROUPE(S)
          </div>
        </div>

        <div className="bg-[#09090b] border border-zinc-800 p-4 rounded-xl">
          <div className="text-[10px] uppercase font-bold tracking-[0.18em] text-zinc-500">Lignes en Doublon</div>
          <div className="text-2xl font-bold font-mono text-rose-400 mt-1">
            {dupData?.duplicate_count || 0}
          </div>
          <div className="text-[10px] font-mono text-zinc-500 mt-0.5">
            {dupData?.duplicate_pct}% DU JEU DE DONNÉES
          </div>
        </div>

        <div className="bg-[#09090b] border border-zinc-800 p-4 rounded-xl">
          <div className="text-[10px] uppercase font-bold tracking-[0.18em] text-zinc-500">Lignes Redondantes</div>
          <div className="text-2xl font-bold font-mono text-white mt-1">
            {dupData?.redundant_count || 0}
          </div>
          <div className="text-[10px] font-mono text-zinc-500 mt-0.5">
            COPIES EN SURNOMBRE
          </div>
        </div>

        <div className="bg-[#09090b] border border-zinc-800 p-4 rounded-xl">
          <div className="text-[10px] uppercase font-bold tracking-[0.18em] text-zinc-500">Lignes Post-Nettoyage</div>
          <div className="text-2xl font-bold font-mono text-emerald-400 mt-1">
            {(dupData?.total_rows || 0) - (dupData?.redundant_count || 0)}
          </div>
          <div className="text-[10px] font-mono text-zinc-500 mt-0.5">
            APRÈS DÉDUPLICATION
          </div>
        </div>
      </div>

      {/* ══════════════════════════════════════════════════════════════════════
          SECTION A – COLONNES DUPLIQUÉES (IDENTIQUES)
         ══════════════════════════════════════════════════════════════════════ */}
      <div className="bg-[#09090b] border border-zinc-800 p-6 space-y-5 rounded-xl">
        <div className="pb-3 border-b border-zinc-800 flex items-center justify-between">
          <div>
            <div className="text-[10px] uppercase font-bold tracking-[0.2em] text-[#3884F5] flex items-center gap-1.5">
              <Columns size={13} />
              <span>SECTION A · AUDIT DES COLONNES IDENTIQUES</span>
            </div>
            <h3 className="text-base font-bold text-white mt-1">
              Colonnes Dupliquées (Valeurs 100% Identiques)
            </h3>
            <p className="text-xs text-zinc-400 mt-0.5">
              Détecte les colonnes contenant rigoureusement les mêmes valeurs sur toutes les observations.
            </p>
          </div>
        </div>

        {dupColGroups.length === 0 ? (
          <div 
            style={{
              background: '#ECFDF5',
              border: '1px solid #A7F3D0',
              color: '#065F46'
            }}
            className="p-6 text-center rounded-lg flex items-center justify-center space-x-2 font-mono text-xs font-medium"
          >
            <CheckCircle2 className="w-4 h-4 text-[#10B981]" />
            <span>Aucune colonne dupliquée détectée dans ce jeu de données.</span>
          </div>
        ) : (
          <div className="space-y-4">
            <div className="space-y-3">
              {dupColGroups.map((group, gIdx) => (
                <div key={gIdx} className="bg-zinc-950 border border-zinc-800 p-4 rounded-lg space-y-3">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="flex items-center space-x-2 font-mono text-xs text-zinc-200">
                      <span className="font-bold text-emerald-400 bg-emerald-950/40 border border-emerald-800/60 px-2 py-0.5 rounded">
                        Référence : {group.primary_column}
                      </span>
                      <span className="text-zinc-500 font-bold">≡</span>
                      <span className="text-amber-400">
                        {group.duplicate_columns.join(', ')}
                      </span>
                    </div>
                    <span className="text-[11px] font-mono text-zinc-500">
                      Exemple : <code className="text-zinc-300">{group.sample_value}</code>
                    </span>
                  </div>

                  {/* Checkboxes for duplicate columns to drop */}
                  <div className="pt-2 border-t border-zinc-900 flex flex-wrap gap-3">
                    <span className="text-[11px] text-zinc-400 font-medium">Sélectionner les copies à supprimer :</span>
                    {group.duplicate_columns.map(col => {
                      const isChecked = selectedDupColsToDrop.includes(col);
                      return (
                        <label key={col} className="inline-flex items-center space-x-1.5 text-xs font-mono text-zinc-300 cursor-pointer">
                          <input
                            type="checkbox"
                            checked={isChecked}
                            onChange={() => handleToggleDupColToDrop(col)}
                            className="rounded border-zinc-700 text-[#0A2472] focus:ring-0"
                          />
                          <span className={isChecked ? 'text-rose-300 font-semibold' : 'text-zinc-400'}>
                            {col}
                          </span>
                        </label>
                      );
                    })}
                  </div>
                </div>
              ))}
            </div>

            <div className="flex justify-end pt-2">
              <button
                onClick={handlePreviewDropColumns}
                disabled={selectedDupColsToDrop.length === 0}
                className="flex items-center space-x-2 px-4 py-2 text-xs font-bold uppercase tracking-wider bg-rose-600 hover:bg-rose-500 text-white rounded-lg transition-all cursor-pointer disabled:opacity-40 disabled:cursor-not-allowed shadow-sm"
              >
                <Trash2 className="w-3.5 h-3.5" />
                <span>Supprimer les colonnes sélectionnées ({selectedDupColsToDrop.length})</span>
              </button>
            </div>
          </div>
        )}
      </div>

      {/* ══════════════════════════════════════════════════════════════════════
          SECTION B – LIGNES DUPLIQUÉES
         ══════════════════════════════════════════════════════════════════════ */}
      <div className="bg-[#09090b] border border-zinc-800 p-6 space-y-6 rounded-xl">
        <div className="pb-3 border-b border-zinc-800">
          <div className="text-[10px] uppercase font-bold tracking-[0.2em] text-[#3884F5] flex items-center gap-1.5">
            <Rows size={13} />
            <span>SECTION B · DÉDUPLICATION DES OBSERVATIONS (LIGNES)</span>
          </div>
          <h3 className="text-base font-bold text-white mt-1">
            Critères de Détection & Politique de Résolution des Lignes
          </h3>
          <p className="text-xs text-zinc-400 mt-0.5">
            Identifiez les doublons sur l'ensemble de la ligne ou sur un sous-ensemble de variables identifiantes.
          </p>
        </div>

        {/* Sélection des variables */}
        <div>
          <div className="flex items-center justify-between mb-2">
            <label className="text-[10px] font-bold uppercase tracking-[0.18em] text-zinc-400">
              Variables Prises en Compte
            </label>
            <button
              onClick={handleSelectAllCols}
              className={`text-[10px] font-bold uppercase tracking-wider px-2.5 py-1 border rounded-md transition-colors cursor-pointer ${
                useAllCols ? 'bg-zinc-100 text-zinc-950 border-zinc-200' : 'bg-zinc-900 text-zinc-400 border-zinc-800 hover:text-white'
              }`}
            >
              Toutes les Variables ({overview?.columns})
            </button>
          </div>

          <div className="flex flex-wrap gap-1.5 pt-1">
            {overview?.column_names?.map((col) => {
              const isSelected = useAllCols || selectedSubsetCols.includes(col);
              return (
                <button
                  key={col}
                  onClick={() => handleToggleCol(col)}
                  className={`px-3 py-1.5 text-xs font-mono border rounded-md transition-all cursor-pointer ${
                    isSelected
                      ? 'bg-zinc-900 border-white text-white font-bold'
                      : 'bg-zinc-950 border-zinc-800 text-zinc-400 hover:border-zinc-700'
                  }`}
                >
                  {col}
                </button>
              );
            })}
          </div>
        </div>

        {/* Stratégies de résolution avec explication en 1 phrase */}
        <div className="border-t border-zinc-800 pt-4">
          <label className="text-[10px] font-bold uppercase tracking-[0.18em] text-zinc-400 block mb-3">
            Stratégie de Résolution des Doublons
          </label>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
            
            <button
              onClick={() => setStrategy('first')}
              className={`p-4 border rounded-xl text-left transition-all cursor-pointer ${
                strategy === 'first'
                  ? 'border-[#3884F5] bg-zinc-900 text-white shadow-sm'
                  : 'border-zinc-800 bg-zinc-950 text-zinc-400 hover:border-zinc-700'
              }`}
            >
              <div className="font-bold text-xs uppercase tracking-wider mb-1 text-white">Conserver la 1ère ligne</div>
              <div className="text-[11px] text-zinc-400 leading-relaxed">
                Préserve la première observation rencontrée et élimine toutes les répétitions suivantes.
              </div>
            </button>

            <button
              onClick={() => setStrategy('last')}
              className={`p-4 border rounded-xl text-left transition-all cursor-pointer ${
                strategy === 'last'
                  ? 'border-[#3884F5] bg-zinc-900 text-white shadow-sm'
                  : 'border-zinc-800 bg-zinc-950 text-zinc-400 hover:border-zinc-700'
              }`}
            >
              <div className="font-bold text-xs uppercase tracking-wider mb-1 text-white">Conserver la dernière ligne</div>
              <div className="text-[11px] text-zinc-400 leading-relaxed">
                Préserve l'enregistrement le plus récent ou terminal et supprime les précédents doublons.
              </div>
            </button>

            <button
              onClick={() => setStrategy('none')}
              className={`p-4 border rounded-xl text-left transition-all cursor-pointer ${
                strategy === 'none'
                  ? 'border-rose-400 bg-zinc-900 text-white shadow-sm'
                  : 'border-zinc-800 bg-zinc-950 text-zinc-400 hover:border-zinc-700'
              }`}
            >
              <div className="font-bold text-xs uppercase tracking-wider mb-1 text-rose-400">Supprimer toutes les lignes en double</div>
              <div className="text-[11px] text-zinc-400 leading-relaxed">
                Rejette intégralement toute ligne apparaissant plus d'une fois dans le jeu de données.
              </div>
            </button>

            <button
              onClick={() => setStrategy('keep_all')}
              className={`p-4 border rounded-xl text-left transition-all cursor-pointer ${
                strategy === 'keep_all'
                  ? 'border-[#3884F5] bg-zinc-900 text-white shadow-sm'
                  : 'border-zinc-800 bg-zinc-950 text-zinc-400 hover:border-zinc-700'
              }`}
            >
              <div className="font-bold text-xs uppercase tracking-wider mb-1 text-white">Tout conserver</div>
              <div className="text-[11px] text-zinc-400 leading-relaxed">
                Maintient toutes les occurrences sans procéder à aucune suppression de ligne.
              </div>
            </button>

          </div>
        </div>

        {/* Bouton de prévisualisation */}
        <div className="flex justify-end pt-2 border-t border-zinc-800">
          <button
            onClick={handlePreviewRows}
            disabled={dupData?.duplicate_count === 0}
            className="flex items-center space-x-2 px-5 py-2.5 text-xs font-bold uppercase tracking-wider bg-zinc-100 hover:bg-white text-zinc-950 rounded-lg transition-all cursor-pointer disabled:opacity-40 disabled:cursor-not-allowed shadow-sm"
          >
            <span>PRÉVISUALISER & VALIDER</span>
            <ArrowRight className="w-3.5 h-3.5" />
          </button>
        </div>
      </div>

      {/* Échantillon des 15 premières lignes dupliquées avec badges CONSERVÉE / SUPPRIMÉE */}
      {dupData?.sample_duplicates?.length > 0 && (
        <div className="bg-[#09090b] border border-zinc-800 p-6 space-y-4 rounded-xl">
          <div className="flex items-center justify-between pb-3 border-b border-zinc-800">
            <div>
              <div className="text-[10px] uppercase font-bold tracking-[0.2em] text-zinc-500">
                INSPECTION EN DIRECT DES LIGNES EN DOUBLE
              </div>
              <h3 className="text-sm font-bold uppercase tracking-wide text-white mt-0.5">
                Statut prévisionnel selon la stratégie choisie : <span className="text-[#3884F5]">{strategy.toUpperCase()}</span>
              </h3>
            </div>
            <span className="text-[11px] font-mono text-zinc-500">15 premières lignes en double</span>
          </div>

          <div className="overflow-x-auto border border-zinc-800 max-h-80 bg-zinc-950 rounded-lg">
            <table className="w-full text-left text-xs border-collapse font-mono">
              <thead>
                <tr className="bg-zinc-900 text-zinc-400 font-semibold border-b border-zinc-800 text-[10px] uppercase">
                  <th className="p-2.5 border-r border-zinc-800 text-center w-12 text-zinc-500">#</th>
                  <th className="p-2.5 border-r border-zinc-800 text-center w-28 text-zinc-400">Statut</th>
                  {sampleCols.map((c) => (
                    <th key={c} className="p-2.5 border-r border-zinc-800 whitespace-nowrap">{c}</th>
                  ))}
                </tr>
              </thead>
              <tbody className="divide-y divide-zinc-900 text-[11px]">
                {(() => {
                  const displayedRows = dupData.sample_duplicates.slice(0, 15);
                  // Track occurrences to assign CONSERVÉE vs SUPPRIMÉE based on strategy
                  const occurrenceCounter = {};
                  const rowKeys = displayedRows.map(r => {
                    const keyCols = useAllCols || selectedSubsetCols.length === 0 ? sampleCols : selectedSubsetCols;
                    return keyCols.map(c => String(r[c])).join('||');
                  });

                  // Count total occurrences in displayed sample
                  const totalOccurrences = {};
                  rowKeys.forEach(k => {
                    totalOccurrences[k] = (totalOccurrences[k] || 0) + 1;
                  });

                  const currentSeen = {};

                  return displayedRows.map((row, idx) => {
                    const k = rowKeys[idx];
                    currentSeen[k] = (currentSeen[k] || 0) + 1;
                    const occ = currentSeen[k];
                    const tot = totalOccurrences[k];

                    let isKept = false;
                    if (strategy === 'first') {
                      isKept = (occ === 1);
                    } else if (strategy === 'last') {
                      isKept = (occ === tot);
                    } else if (strategy === 'none') {
                      isKept = false;
                    } else if (strategy === 'keep_all') {
                      isKept = true;
                    }

                    return (
                      <tr 
                        key={idx} 
                        style={isKept ? {} : { backgroundColor: 'rgba(254, 242, 242, 0.08)' }}
                        className={`transition-colors ${isKept ? 'hover:bg-zinc-900/40 text-zinc-300' : 'hover:bg-rose-950/20 text-rose-200'}`}
                      >
                        <td className="p-2.5 border-r border-zinc-800 text-center text-zinc-600">{idx + 1}</td>
                        <td className="p-2.5 border-r border-zinc-800 text-center whitespace-nowrap">
                          {isKept ? (
                            <span className="inline-block px-2 py-0.5 rounded text-[10px] font-bold bg-emerald-500/15 border border-emerald-500/30 text-emerald-400">
                              CONSERVÉE
                            </span>
                          ) : (
                            <span className="inline-block px-2 py-0.5 rounded text-[10px] font-bold bg-rose-500/15 border border-rose-500/30 text-rose-400">
                              SUPPRIMÉE
                            </span>
                          )}
                        </td>
                        {sampleCols.map((c) => (
                          <td key={c} className="p-2.5 border-r border-zinc-800 whitespace-nowrap">
                            {row[c] !== null ? String(row[c]) : 'null'}
                          </td>
                        ))}
                      </tr>
                    );
                  });
                })()}
              </tbody>
            </table>
          </div>
        </div>
      )}

    </div>
  );
}
