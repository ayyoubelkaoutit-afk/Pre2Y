import React from 'react';
import { Check, X, ArrowRight, Table, AlertCircle } from 'lucide-react';

export default function BeforeAfterModal({
  isOpen,
  onClose,
  onConfirm,
  title,
  subtitle,
  previewData,
  isApplying
}) {
  if (!isOpen || !previewData) return null;

  const {
    stats_before = {},
    stats_after = {},
    sample_before = [],
    sample_after = [],
    rows_before,
    rows_after,
    affected_rows,
    imputed_value_str,
    new_columns_added = []
  } = previewData;

  const sampleCols = sample_before.length > 0 ? Object.keys(sample_before[0]) : [];

  return (
    <div className="fixed inset-0 z-[60] flex items-center justify-center p-4 bg-slate-900/60 backdrop-blur-sm">
      <div className="modal-card bg-white border border-[#CBD5E1] w-full max-w-4xl max-h-[92vh] flex flex-col shadow-2xl rounded-xl overflow-hidden">
        
        {/* Entête */}
        <div className="px-6 py-4 border-b border-zinc-800 flex items-center justify-between bg-zinc-950">
          <div>
            <div className="text-[10px] uppercase font-bold tracking-[0.2em] text-[#3884F5]">
              AUDIT & CONFIRMATION DE TRANSFORMATION
            </div>
            <h3 className="text-base font-bold text-white tracking-wide mt-0.5">
              {title || 'Aperçu de l\'impact'}
            </h3>
            {subtitle && <p className="text-xs font-mono text-zinc-400 mt-0.5">{subtitle}</p>}
          </div>
          <button
            onClick={onClose}
            className="p-1.5 text-zinc-400 hover:text-white hover:bg-zinc-800 transition-colors rounded-lg border border-transparent hover:border-zinc-700 cursor-pointer"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        {/* Corps */}
        <div className="p-6 overflow-y-auto space-y-6 flex-1 text-xs">
          
          {/* Bandeau d'impact */}
          <div className="bg-zinc-900 border border-zinc-800 p-4 rounded-lg flex flex-col sm:flex-row sm:items-center justify-between gap-3">
            <div className="flex items-center space-x-3">
              <div className="p-2 border border-zinc-700 bg-zinc-950 text-zinc-300 rounded-md">
                <AlertCircle className="w-4 h-4" />
              </div>
              <div>
                <div className="text-[10px] font-bold uppercase tracking-[0.15em] text-zinc-400">
                  Impact Ciblé
                </div>
                <div className="text-zinc-200 font-semibold mt-0.5">
                  {imputed_value_str || `L'opération affecte ${affected_rows ?? (rows_before - rows_after)} enregistrements.`}
                </div>
              </div>
            </div>
            <div className="text-right font-mono text-[11px] text-zinc-400 bg-zinc-950 px-3 py-1.5 border border-zinc-800 rounded-md">
              LIGNES : <span className="text-white font-bold">{rows_before}</span> → <span className="text-emerald-400 font-bold">{rows_after ?? rows_before}</span>
            </div>
          </div>

          {/* Deltas statistiques */}
          {(Object.keys(stats_before).length > 0 || Object.keys(stats_after).length > 0) && (
            <div className="space-y-2">
              <div className="text-[10px] font-bold uppercase tracking-[0.18em] text-zinc-400">
                Évolution des Métriques Statistiques
              </div>
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-2">
                {Object.keys(stats_before).map((key) => {
                  const bVal = stats_before[key];
                  const aVal = stats_after[key];
                  const hasChanged = bVal !== aVal;
                  const labelMap = {
                    mean: "Moyenne",
                    std: "Écart-type",
                    median: "Médiane",
                    min: "Min",
                    max: "Max",
                    skewness: "Asymétrie",
                    missing_count: "Manquants",
                    unique_count: "Uniques",
                    outlier_count: "Aberrations",
                    count: "Effectif"
                  };
                  const labelFr = labelMap[key] || key.replace('_', ' ');

                  return (
                    <div key={key} className="bg-zinc-950 border border-zinc-800 p-3 rounded-lg space-y-1">
                      <div className="text-[10px] text-zinc-500 uppercase font-mono tracking-wider">{labelFr}</div>
                      <div className="flex items-center space-x-2 font-mono text-[11px]">
                        <span className="text-zinc-500 line-through">{bVal !== null ? bVal : 'N/A'}</span>
                        <ArrowRight className="w-3 h-3 text-zinc-600" />
                        <span className={`font-bold ${hasChanged ? 'text-white' : 'text-zinc-400'}`}>
                          {aVal !== null ? aVal : 'N/A'}
                        </span>
                      </div>
                    </div>
                  );
                })}
              </div>
            </div>
          )}

          {/* Nouvelles colonnes */}
          {new_columns_added && new_columns_added.length > 0 && (
            <div className="space-y-2">
              <div className="text-[10px] font-bold uppercase tracking-[0.18em] text-zinc-400">
                Nouvelles Variables Générées ({new_columns_added.length})
              </div>
              <div className="flex flex-wrap gap-1.5">
                {new_columns_added.map((col) => (
                  <span key={col} className="px-2 py-0.5 bg-zinc-900 text-zinc-200 border border-zinc-800 font-mono text-[11px] rounded">
                    +{col}
                  </span>
                ))}
              </div>
            </div>
          )}

          {/* Tableau comparatif avant/après avec contraste soigné et padding-right anti-clipping */}
          {sample_before.length > 0 && (
            <div className="space-y-2">
              <div className="flex items-center justify-between">
                <div className="text-[10px] font-bold uppercase tracking-[0.18em] text-zinc-400 flex items-center space-x-1.5">
                  <Table className="w-3.5 h-3.5" />
                  <span>Aperçu des Données Affectées (Avant vs. Après)</span>
                </div>
                <span className="text-[10px] font-mono text-zinc-500">{sample_before.length} premières lignes</span>
              </div>
              <div className="overflow-x-auto border border-slate-300 max-h-64 bg-white rounded-lg pr-4">
                <table className="w-full text-left text-xs border-collapse">
                  <thead>
                    <tr className="bg-slate-100 text-slate-700 font-semibold border-b border-slate-300 font-mono text-[10px] uppercase">
                      <th className="p-2.5 border-r border-slate-200 w-16 text-center">État</th>
                      {sampleCols.map((c) => (
                        <th key={c} className="p-2.5 border-r border-slate-200 whitespace-nowrap">{c}</th>
                      ))}
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-200 font-mono text-[11px]">
                    {sample_before.slice(0, 5).map((rowB, i) => {
                      const rowA = sample_after[i] || {};
                      return (
                        <React.Fragment key={i}>
                          {/* Ligne AVANT */}
                          <tr className="bg-slate-50/70 text-slate-700">
                            <td className="p-2.5 text-rose-600 font-bold border-r border-slate-200 text-center text-[10px] bg-rose-50/50">
                              AVANT
                            </td>
                            {sampleCols.map((c) => (
                              <td key={c} className={`p-2.5 border-r border-slate-200 ${rowB[c] === null ? 'text-amber-600 italic bg-amber-50/40' : ''}`}>
                                {rowB[c] === null ? 'null' : String(rowB[c])}
                              </td>
                            ))}
                          </tr>
                          {/* Ligne APRÈS – Contrasté avec fond clair et mise en valeur émeraude uniquement sur les cellules modifiées */}
                          <tr style={{ background: '#F8FAFC', color: '#0F172A' }}>
                            <td className="p-2.5 text-emerald-600 font-bold border-r border-slate-200 text-center text-[10px] bg-emerald-50/50">
                              APRÈS
                            </td>
                            {sampleCols.map((c) => {
                              const isModified = rowA[c] !== rowB[c];
                              const cellStyle = isModified 
                                ? { background: '#ECFDF5', color: '#065F46', fontWeight: 700 }
                                : {};
                              return (
                                <td 
                                  key={c} 
                                  style={cellStyle}
                                  className={`p-2.5 border-r border-slate-200 ${rowA[c] === null ? 'text-amber-600 italic' : ''}`}
                                >
                                  {rowA[c] !== undefined ? (rowA[c] === null ? 'null' : String(rowA[c])) : '-'}
                                </td>
                              );
                            })}
                          </tr>
                        </React.Fragment>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            </div>
          )}

        </div>

        {/* Boutons d'actions harmonisés */}
        <div className="px-6 py-4 border-t border-slate-200 bg-slate-50 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <p className="text-[11px] text-slate-500">
            L'opération sera enregistrée dans l'historique de la session avec possibilité d'annulation à tout moment.
          </p>
          <div className="flex items-center space-x-3 shrink-0">
            <button
              type="button"
              onClick={onClose}
              disabled={isApplying}
              style={{
                borderRadius: '8px',
                border: '1px solid #CBD5E1',
                background: '#FFFFFF',
                color: '#334155'
              }}
              className="px-4 py-2 text-xs font-semibold uppercase tracking-wider hover:bg-slate-100 transition-colors cursor-pointer shadow-xs"
            >
              Annuler
            </button>
            <button
              type="button"
              onClick={onConfirm}
              disabled={isApplying}
              style={{
                borderRadius: '8px',
                background: '#0A2472',
                color: '#FFFFFF'
              }}
              className="flex items-center space-x-1.5 px-5 py-2 text-xs font-bold uppercase tracking-wider hover:bg-[#1649B8] transition-all cursor-pointer disabled:opacity-50 shadow-sm"
            >
              <Check className="w-3.5 h-3.5" />
              <span>{isApplying ? 'APPLICATION EN COURS...' : 'CONFIRMER & APPLIQUER'}</span>
            </button>
          </div>
        </div>

      </div>
    </div>
  );
}
