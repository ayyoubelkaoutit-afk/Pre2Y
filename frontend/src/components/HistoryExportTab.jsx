import React from 'react';
import { 
  RotateCcw, 
  RotateCw, 
  RefreshCw, 
  Download, 
  FileSpreadsheet, 
  FileText,
  Clock
} from 'lucide-react';

export default function HistoryExportTab({
  overview,
  historyData,
  onUndo,
  onRedo,
  onReset,
  loadingAction
}) {
  const steps = historyData?.history || [];

  return (
    <div className="space-y-6">
      
      {/* Blocs d'export - 3 Colonnes Équilibrées */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-5">
        
        {/* Export CSV */}
        <div className="bg-[#09090b] border border-zinc-800 p-6 flex flex-col justify-between space-y-4 rounded-xl">
          <div>
            <div className="text-[10px] uppercase font-bold tracking-[0.2em] text-zinc-500 mb-1">
              EXPORT DU JEU DE DONNÉES
            </div>
            <h3 className="text-sm font-bold uppercase tracking-wide text-white">
              Télécharger le Jeu Nettoyé en CSV
            </h3>
            <p className="text-xs text-zinc-400 leading-relaxed mt-1">
              Téléchargez la matrice finale transformée avec les imputations, l'écrêtage des aberrations et les encodages appliqués.
            </p>
          </div>

          <div className="pt-2">
            <a
              href="/api/export/csv"
              download
              className="w-full flex items-center justify-center space-x-2 px-4 py-2.5 text-xs font-bold uppercase tracking-wider bg-zinc-900 hover:bg-zinc-800 text-white border border-zinc-700 rounded-lg transition-all"
            >
              <Download className="w-3.5 h-3.5 text-zinc-400" />
              <span>TÉLÉCHARGER LE JEU NETTOYÉ EN CSV</span>
            </a>
          </div>
        </div>

        {/* Export Rapport Excel */}
        <div className="bg-[#09090b] border border-zinc-800 p-6 flex flex-col justify-between space-y-4 rounded-xl">
          <div>
            <div className="text-[10px] uppercase font-bold tracking-[0.2em] text-zinc-500 mb-1">
              CONFORMITÉ & RAPPORT D'AUDIT
            </div>
            <h3 className="text-sm font-bold uppercase tracking-wide text-white">
              Télécharger le Rapport Excel (.xlsx)
            </h3>
            <p className="text-xs text-zinc-400 leading-relaxed mt-1">
              Classeur Excel multi-feuilles avec feuille de Synthèse générale et feuille d'audit dédiée pour chaque variable avec statistiques avant/après.
            </p>
          </div>

          <div className="pt-2">
            <a
              href="/api/export/excel"
              download
              className="w-full flex items-center justify-center space-x-2 px-4 py-2.5 text-xs font-bold uppercase tracking-wider rounded-lg transition-colors duration-150 shadow-xs hover:bg-[#D1FAE5]"
              style={{
                backgroundColor: '#ECFDF5',
                border: '1px solid #A7F3D0',
                color: '#065F46'
              }}
            >
              <FileSpreadsheet className="w-3.5 h-3.5" style={{ color: '#065F46' }} />
              <span>TÉLÉCHARGER LE RAPPORT EXCEL (.XLSX)</span>
            </a>
          </div>
        </div>

        {/* Export Rapport PDF */}
        <div className="bg-[#09090b] border border-zinc-800 p-6 flex flex-col justify-between space-y-4 rounded-xl">
          <div>
            <div className="text-[10px] uppercase font-bold tracking-[0.2em] text-zinc-500 mb-1">
              CONFORMITÉ & RAPPORT D'AUDIT
            </div>
            <h3 className="text-sm font-bold uppercase tracking-wide text-white">
              Télécharger le Rapport PDF (.pdf)
            </h3>
            <p className="text-xs text-zinc-400 leading-relaxed mt-1">
              Rapport d'audit complet et synthétique au format PDF prêt pour diffusion, incluant métriques clés, schéma sémantique et journal complet.
            </p>
          </div>

          <div className="pt-2">
            <a
              href="/api/export/pdf"
              download
              className="w-full flex items-center justify-center space-x-2 px-4 py-2.5 text-xs font-bold uppercase tracking-wider rounded-lg transition-colors duration-150 shadow-xs hover:bg-[#FEE2E2]"
              style={{
                backgroundColor: '#FEF2F2',
                border: '1px solid #FECACA',
                color: '#991B1B'
              }}
            >
              <FileText className="w-3.5 h-3.5" style={{ color: '#991B1B' }} />
              <span>TÉLÉCHARGER LE RAPPORT PDF (.PDF)</span>
            </a>
          </div>
        </div>

      </div>

      {/* Journal d'audit séquentiel */}
      <div className="bg-[#09090b] border border-zinc-800 p-6 space-y-6">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-3 border-b border-zinc-800">
          <div>
            <div className="text-[10px] uppercase font-bold tracking-[0.2em] text-zinc-500">
              JOURNAL D'AUDIT
            </div>
            <h3 className="text-sm font-bold uppercase tracking-wide text-white mt-0.5">
              Historique Séquentiel des Transformations ({steps.length} Étapes)
            </h3>
            <p className="text-xs text-zinc-400 mt-0.5">
              Chronologie exhaustive de chaque opération exécutée, paramètres associés et deltas statistiques.
            </p>
          </div>

          <div className="flex items-center space-x-2">
            <button
              onClick={onUndo}
              disabled={!historyData?.can_undo || loadingAction}
              className="flex items-center space-x-1.5 px-3 py-1.5 text-xs font-semibold uppercase tracking-wider bg-zinc-900 hover:bg-zinc-800 text-zinc-300 border border-zinc-800 disabled:opacity-30 disabled:cursor-not-allowed cursor-pointer"
            >
              <RotateCcw className="w-3 h-3" />
              <span>Annuler</span>
            </button>

            <button
              onClick={onRedo}
              disabled={!historyData?.can_redo || loadingAction}
              className="flex items-center space-x-1.5 px-3 py-1.5 text-xs font-semibold uppercase tracking-wider bg-zinc-900 hover:bg-zinc-800 text-zinc-300 border border-zinc-800 disabled:opacity-30 disabled:cursor-not-allowed cursor-pointer"
            >
              <RotateCw className="w-3 h-3" />
              <span>Rétablir</span>
            </button>

            <button
              onClick={onReset}
              disabled={steps.length === 0 || loadingAction}
              className="flex items-center space-x-1.5 px-3 py-1.5 text-xs font-semibold uppercase tracking-wider bg-zinc-900 hover:bg-zinc-800 text-zinc-400 hover:text-rose-400 border border-zinc-800 disabled:opacity-30 disabled:cursor-not-allowed cursor-pointer"
            >
              <RefreshCw className="w-3 h-3" />
              <span>Réinitialiser</span>
            </button>
          </div>
        </div>

        {steps.length === 0 ? (
          <div className="py-12 text-center text-zinc-500 font-mono text-xs">
            AUCUNE TRANSFORMATION ENREGISTRÉE DANS LA SESSION ACTIVE.
          </div>
        ) : (
          <div className="relative pl-6 border-l border-zinc-800 space-y-4">
            {steps.map((step, idx) => {
              const featStr = Array.isArray(step.feature) ? step.feature.join(', ') : step.feature;
              const sb = step.stats_before || {};
              const sa = step.stats_after || {};

              return (
                <div key={step.step_id || idx} className="relative">
                  <div className="absolute -left-[29px] top-2 w-2.5 h-2.5 bg-white border border-zinc-900" />

                  <div className="bg-zinc-950 border border-zinc-800 p-4 space-y-2">
                    <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-1 text-xs font-mono">
                      <div className="flex items-center space-x-2">
                        <span className="font-bold text-white text-xs">
                          ÉTAPE #{step.step_id} : {step.action.toUpperCase()}
                        </span>
                        <span className="px-1.5 py-0.5 bg-white border border-[#0A2472]/30 text-[#0A2472] font-semibold text-[10px] uppercase rounded">
                          {step.method}
                        </span>
                      </div>
                      <div className="flex items-center space-x-1 text-zinc-500 text-[10px]">
                        <Clock className="w-3 h-3" />
                        <span>{step.timestamp}</span>
                      </div>
                    </div>

                    <p className="text-xs text-zinc-300">
                      {step.description}
                    </p>

                    <div className="flex flex-wrap items-center justify-between gap-2 text-[10px] font-mono text-zinc-400 pt-2 border-t border-zinc-900">
                      <div>
                        CIBLE : <strong className="text-white">{featStr || 'JEU DE DONNÉES'}</strong>
                      </div>
                      <div className="flex items-center space-x-4">
                        <span>
                          LIGNES : <strong className="text-zinc-300">{sb.rows}</strong> → <strong className="text-emerald-400">{sa.rows}</strong>
                        </span>
                        <span>
                          COLONNES : <strong className="text-zinc-300">{sb.cols}</strong> → <strong className="text-emerald-400">{sa.cols}</strong>
                        </span>
                      </div>
                    </div>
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
