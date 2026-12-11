import React, { useState, useEffect } from 'react';
import { 
  BarChart2, 
  Hash, 
  Layers, 
  AlertTriangle, 
  Copy, 
  HardDrive, 
  Activity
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

export default function OverviewDistributionsTab({ overview }) {
  const [statsData, setStatsData] = useState({ numerical: {}, categorical: {} });
  const [statsView, setStatsView] = useState('numerical');
  const [selectedColumn, setSelectedColumn] = useState('');
  const [distributionData, setDistributionData] = useState(null);
  const [binsCount, setBinsCount] = useState(15);
  const [loadingDist, setLoadingDist] = useState(false);

  useEffect(() => {
    loadStatistics();
    if (overview?.column_names?.length > 0 && !selectedColumn) {
      setSelectedColumn(overview.column_names[0]);
    }
  }, [overview]);

  useEffect(() => {
    if (selectedColumn) {
      loadColumnDistribution(selectedColumn, binsCount);
    }
  }, [selectedColumn, binsCount]);

  const loadStatistics = async () => {
    try {
      const res = await api.getStatistics();
      setStatsData(res.data);
    } catch (err) {
      console.error('Erreur lors du chargement des statistiques:', err);
    }
  };

  const loadColumnDistribution = async (col, bins) => {
    setLoadingDist(true);
    try {
      const res = await api.getDistribution(col, bins);
      setDistributionData(res.data);
    } catch (err) {
      console.error('Erreur lors du chargement de la distribution:', err);
    } finally {
      setLoadingDist(false);
    }
  };

  const numCols = Object.keys(statsData.numerical || {});
  const catCols = Object.keys(statsData.categorical || {});

  return (
    <div className="space-y-6">
      
      {/* Grille des KPI */}
      <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-3">
        
        <div className="bg-[#09090b] border border-zinc-800 p-4">
          <div className="text-[10px] uppercase font-bold tracking-[0.18em] text-zinc-500">Lignes Totales</div>
          <div className="text-xl font-bold font-mono text-white mt-1">
            {overview?.rows?.toLocaleString()}
          </div>
        </div>

        <div className="bg-[#09090b] border border-zinc-800 p-4">
          <div className="text-[10px] uppercase font-bold tracking-[0.18em] text-zinc-500">Colonnes</div>
          <div className="text-xl font-bold font-mono text-white mt-1">
            {overview?.columns}
          </div>
        </div>

        <div className="bg-[#09090b] border border-zinc-800 p-4">
          <div className="text-[10px] uppercase font-bold tracking-[0.18em] text-zinc-500">Cellules Manquantes</div>
          <div className="text-xl font-bold font-mono text-amber-400 mt-1">
            {overview?.total_missing} <span className="text-xs text-zinc-500 font-normal">({overview?.missing_pct}%)</span>
          </div>
        </div>

        <div className="bg-[#09090b] border border-zinc-800 p-4">
          <div className="text-[10px] uppercase font-bold tracking-[0.18em] text-zinc-500">Doublons</div>
          <div className="text-xl font-bold font-mono text-rose-400 mt-1">
            {overview?.duplicates_count} <span className="text-xs text-zinc-500 font-normal">({overview?.duplicates_pct}%)</span>
          </div>
        </div>

        <div className="bg-[#09090b] border border-zinc-800 p-4">
          <div className="text-[10px] uppercase font-bold tracking-[0.18em] text-zinc-500">Ratio Num / Cat</div>
          <div className="text-xl font-bold font-mono text-white mt-1">
            {overview?.numerical_columns?.length || 0} / {overview?.categorical_columns?.length || 0}
          </div>
        </div>

        <div className="bg-[#09090b] border border-zinc-800 p-4">
          <div className="text-[10px] uppercase font-bold tracking-[0.18em] text-zinc-500">Empreinte Mémoire</div>
          <div className="text-xl font-bold font-mono text-white mt-1">
            {overview?.memory_usage_kb} KB
          </div>
        </div>

      </div>

      {/* Visualiseur de distribution empirique */}
      <div className="bg-[#09090b] border border-zinc-800 p-6 space-y-6">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-4 border-b border-zinc-800">
          <div>
            <div className="text-[10px] uppercase font-bold tracking-[0.2em] text-zinc-500">
              ANALYSE EXPLORATOIRE DES DONNÉES
            </div>
            <h3 className="text-sm font-bold uppercase tracking-wide text-white mt-0.5">
              Inspecteur de Distribution Empirique
            </h3>
            <p className="text-xs text-zinc-400 mt-0.5">
              Histogramme de densité pour les variables continues et comptage des modalités qualitatives.
            </p>
          </div>

          <div className="flex items-center space-x-3">
            {/* Sélecteur de variable */}
            <CustomSelect
              value={selectedColumn}
              onChange={(val) => setSelectedColumn(val)}
              options={overview?.column_names?.map((col) => ({
                value: col,
                label: `${col} [${overview.column_types?.[col]?.toUpperCase() || 'COL'}]`
              })) || []}
              style={{ minWidth: '180px' }}
            />

            {/* Sélecteur du nombre de classes */}
            {distributionData?.type === 'numerical' && (
              <div className="flex items-center space-x-1.5 text-xs text-zinc-400 font-mono">
                <span>INTERVALLES :</span>
                <CustomSelect
                  compact
                  value={binsCount}
                  onChange={(val) => setBinsCount(Number(val))}
                  options={[
                    { value: 10, label: '10' },
                    { value: 15, label: '15' },
                    { value: 20, label: '20' },
                    { value: 30, label: '30' },
                  ]}
                  style={{ minWidth: '80px' }}
                />
              </div>
            )}
          </div>
        </div>

        {/* Zone graphique */}
        <div className="grid grid-cols-1 lg:grid-cols-4 gap-4">
          
          {/* Graphique principal */}
          <div className="lg:col-span-3 h-72 w-full bg-zinc-950 border border-zinc-800 p-4 flex items-center justify-center">
            {loadingDist ? (
              <div className="text-xs font-mono text-zinc-500">CALCUL DES CLASSES DE FRÉQUENCE...</div>
            ) : distributionData?.type === 'numerical' ? (
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={distributionData.bins}>
                  <CartesianGrid strokeDasharray="2 2" stroke="#27272a" vertical={false} />
                  <XAxis 
                    dataKey="range_label" 
                    stroke="#71717a" 
                    fontSize={10} 
                    tickLine={false} 
                    fontFamily="monospace"
                  />
                  <YAxis stroke="#71717a" fontSize={10} tickLine={false} fontFamily="monospace" />
                  <Tooltip 
                    contentStyle={{ backgroundColor: '#09090b', borderColor: '#27272a', borderRadius: '0', fontSize: '11px', fontFamily: 'monospace' }}
                    labelStyle={{ color: '#e4e4e7', fontWeight: 600 }}
                  />
                  <Bar dataKey="count" fill="#e4e4e7" radius={0} name="Effectif" />
                </BarChart>
              </ResponsiveContainer>
            ) : distributionData?.type === 'categorical' ? (
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={distributionData.bars} layout="vertical">
                  <CartesianGrid strokeDasharray="2 2" stroke="#27272a" horizontal={false} />
                  <XAxis type="number" stroke="#71717a" fontSize={10} tickLine={false} fontFamily="monospace" />
                  <YAxis 
                    type="category" 
                    dataKey="category" 
                    stroke="#71717a" 
                    fontSize={10} 
                    tickLine={false} 
                    width={90} 
                    fontFamily="monospace"
                  />
                  <Tooltip 
                    contentStyle={{ backgroundColor: '#09090b', borderColor: '#27272a', borderRadius: '0', fontSize: '11px', fontFamily: 'monospace' }}
                  />
                  <Bar dataKey="count" fill="#d4d4d8" radius={0} name="Effectif" />
                </BarChart>
              </ResponsiveContainer>
            ) : (
              <div className="text-xs font-mono text-zinc-500">SÉLECTIONNEZ UNE VARIABLE POUR AFFICHER LA DISTRIBUTION.</div>
            )}
          </div>

          {/* Colonne de synthèse de la variable */}
          <div className="bg-zinc-950 border border-zinc-800 p-4 flex flex-col justify-between text-xs font-mono space-y-3">
            <div>
              <div className="text-[10px] uppercase font-bold tracking-[0.18em] text-zinc-500 mb-1">
                MÉTRIQUES DE LA VARIABLE
              </div>
              <div className="text-sm font-bold text-white truncate">{selectedColumn}</div>
              <div className="text-[10px] text-zinc-400 uppercase mt-0.5">
                TYPE : {distributionData?.type === 'numerical' ? 'NUMÉRIQUE' : 'CATÉGORIEL'}
              </div>
            </div>

            {distributionData?.stats && distributionData.type === 'numerical' && (
              <div className="space-y-1.5 border-t border-zinc-800 pt-3 text-[11px]">
                <div className="flex justify-between text-zinc-400">
                  <span>MOYENNE :</span> <span className="font-bold text-zinc-200">{distributionData.stats.mean}</span>
                </div>
                <div className="flex justify-between text-zinc-400">
                  <span>ÉCART-TYPE :</span> <span className="font-bold text-zinc-200">{distributionData.stats.std}</span>
                </div>
                <div className="flex justify-between text-zinc-400">
                  <span>MÉDIANE :</span> <span className="font-bold text-zinc-200">{distributionData.stats.median}</span>
                </div>
                <div className="flex justify-between text-zinc-400">
                  <span>IQR :</span> <span className="font-bold text-zinc-200">{distributionData.stats.iqr}</span>
                </div>
                <div className="flex justify-between text-zinc-400">
                  <span>MIN / MAX :</span> <span className="font-bold text-zinc-200">{distributionData.stats.min} / {distributionData.stats.max}</span>
                </div>
                <div className="flex justify-between text-zinc-400">
                  <span>ASYMÉTRIE :</span> 
                  <span className={`font-bold ${Math.abs(distributionData.stats.skewness) > 1.0 ? 'text-amber-400' : 'text-zinc-200'}`}>
                    {distributionData.stats.skewness}
                  </span>
                </div>
              </div>
            )}

            {distributionData?.type === 'categorical' && (
              <div className="space-y-1.5 border-t border-zinc-800 pt-3 text-[11px]">
                <div className="flex justify-between text-zinc-400">
                  <span>MODALITÉS :</span> <span className="font-bold text-zinc-200">{distributionData.unique_count}</span>
                </div>
                <div className="flex justify-between text-zinc-400">
                  <span>MANQUANTS :</span> <span className="font-bold text-zinc-200">{distributionData.missing_count}</span>
                </div>
              </div>
            )}

            <div className="border-t border-zinc-800 pt-2 text-[10px] text-zinc-500">
              OBSERVATIONS : <strong className="text-zinc-300">{distributionData?.total_count}</strong>
            </div>
          </div>

        </div>
      </div>

      {/* Matrice de describe() */}
      <div className="bg-[#09090b] border border-zinc-800 p-6 space-y-4">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-3 border-b border-zinc-800">
          <div>
            <div className="text-[10px] uppercase font-bold tracking-[0.2em] text-zinc-500">
              STATISTIQUES DESCRIPTIVES
            </div>
            <h3 className="text-sm font-bold uppercase tracking-wide text-white mt-0.5">
              Matrice Pandas `describe()`
            </h3>
          </div>

          <div className="flex items-center space-x-1 p-0.5 bg-zinc-950 border border-zinc-800 text-xs">
            <button
              onClick={() => setStatsView('numerical')}
              className={`px-3 py-1 font-semibold uppercase tracking-wider text-[11px] transition-all cursor-pointer ${
                statsView === 'numerical' ? 'bg-zinc-100 text-zinc-950' : 'text-zinc-400 hover:text-white'
              }`}
            >
              Numériques ({numCols.length})
            </button>
            <button
              onClick={() => setStatsView('categorical')}
              className={`px-3 py-1 font-semibold uppercase tracking-wider text-[11px] transition-all cursor-pointer ${
                statsView === 'categorical' ? 'bg-zinc-100 text-zinc-950' : 'text-zinc-400 hover:text-white'
              }`}
            >
              Catégorielles ({catCols.length})
            </button>
          </div>
        </div>

        {/* Tableau */}
        <div className="overflow-x-auto border border-zinc-800 bg-zinc-950">
          {statsView === 'numerical' ? (
            <table className="w-full text-left text-xs border-collapse font-mono">
              <thead>
                <tr className="bg-zinc-900 text-zinc-400 font-semibold border-b border-zinc-800 text-[10px] uppercase">
                  <th className="p-2.5 border-r border-zinc-800 sticky left-0 bg-zinc-900">Variable</th>
                  <th className="p-2.5 border-r border-zinc-800 text-right">Effectif</th>
                  <th className="p-2.5 border-r border-zinc-800 text-right">Manquants (%)</th>
                  <th className="p-2.5 border-r border-zinc-800 text-right">Moyenne</th>
                  <th className="p-2.5 border-r border-zinc-800 text-right">Écart-type</th>
                  <th className="p-2.5 border-r border-zinc-800 text-right">Min</th>
                  <th className="p-2.5 border-r border-zinc-800 text-right">25% (Q1)</th>
                  <th className="p-2.5 border-r border-zinc-800 text-right">50% (Médiane)</th>
                  <th className="p-2.5 border-r border-zinc-800 text-right">75% (Q3)</th>
                  <th className="p-2.5 border-r border-zinc-800 text-right">Max</th>
                  <th className="p-2.5 text-right">Asymétrie</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-zinc-900 text-[11px]">
                {numCols.map((col) => {
                  const s = statsData.numerical[col] || {};
                  return (
                    <tr key={col} className="hover:bg-zinc-900/40 text-zinc-300">
                      <td className="p-2.5 border-r border-zinc-800 font-bold text-white sticky left-0 bg-zinc-950 whitespace-nowrap">
                        {col}
                      </td>
                      <td className="p-2.5 border-r border-zinc-800 text-right">{s.count}</td>
                      <td className="p-2.5 border-r border-zinc-800 text-right text-amber-400">
                        {s.missing_count} ({s.missing_pct}%)
                      </td>
                      <td className="p-2.5 border-r border-zinc-800 text-right">{s.mean}</td>
                      <td className="p-2.5 border-r border-zinc-800 text-right">{s.std}</td>
                      <td className="p-2.5 border-r border-zinc-800 text-right">{s.min}</td>
                      <td className="p-2.5 border-r border-zinc-800 text-right">{s['25%']}</td>
                      <td className="p-2.5 border-r border-zinc-800 text-right font-bold text-white">{s['50%']}</td>
                      <td className="p-2.5 border-r border-zinc-800 text-right">{s['75%']}</td>
                      <td className="p-2.5 border-r border-zinc-800 text-right">{s.max}</td>
                      <td className={`p-2.5 text-right font-bold ${Math.abs(s.skewness) > 1.0 ? 'text-amber-400' : 'text-zinc-300'}`}>
                        {s.skewness}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          ) : (
            <table className="w-full text-left text-xs border-collapse font-mono">
              <thead>
                <tr className="bg-zinc-900 text-zinc-400 font-semibold border-b border-zinc-800 text-[10px] uppercase">
                  <th className="p-2.5 border-r border-zinc-800 sticky left-0 bg-zinc-900">Variable</th>
                  <th className="p-2.5 border-r border-zinc-800 text-right">Effectif</th>
                  <th className="p-2.5 border-r border-zinc-800 text-right">Manquants (%)</th>
                  <th className="p-2.5 border-r border-zinc-800 text-right">Modalités</th>
                  <th className="p-2.5 border-r border-zinc-800">Mode</th>
                  <th className="p-2.5 border-r border-zinc-800 text-right">Fréq Mode</th>
                  <th className="p-2.5">Distribution des Modalités</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-zinc-900 text-[11px]">
                {catCols.map((col) => {
                  const s = statsData.categorical[col] || {};
                  return (
                    <tr key={col} className="hover:bg-zinc-900/40 text-zinc-300">
                      <td className="p-2.5 border-r border-zinc-800 font-bold text-white sticky left-0 bg-zinc-950 whitespace-nowrap">
                        {col}
                      </td>
                      <td className="p-2.5 border-r border-zinc-800 text-right">{s.count}</td>
                      <td className="p-2.5 border-r border-zinc-800 text-right text-amber-400">
                        {s.missing_count} ({s.missing_pct}%)
                      </td>
                      <td className="p-2.5 border-r border-zinc-800 text-right font-bold text-white">
                        {s.unique_count}
                      </td>
                      <td className="p-2.5 border-r border-zinc-800 font-bold text-zinc-200">
                        {s.top || 'N/A'}
                      </td>
                      <td className="p-2.5 border-r border-zinc-800 text-right">{s.freq || 0}</td>
                      <td className="p-2.5">
                        <div className="flex flex-wrap gap-1">
                          {s.top_5?.map((item) => (
                            <span key={item.value} className="px-1.5 py-0.5 bg-zinc-900 border border-zinc-800 text-[10px] text-zinc-400">
                              {item.value}: {item.pct}%
                            </span>
                          ))}
                        </div>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          )}
        </div>
      </div>

    </div>
  );
}
