import React, { useState, useEffect } from 'react';
import { 
  GitCommit, 
  ArrowUpRight, 
  ArrowDownRight, 
  TrendingUp 
} from 'lucide-react';
import { 
  ScatterChart, 
  Scatter, 
  XAxis, 
  YAxis, 
  CartesianGrid, 
  Tooltip, 
  ResponsiveContainer 
} from 'recharts';
import { api } from '../services/api';
import CustomSelect from './CustomSelect';

export default function CorrelationTab({ overview }) {
  const [method, setMethod] = useState('pearson');
  const [matrixData, setMatrixData] = useState(null);
  const [loadingMatrix, setLoadingMatrix] = useState(true);

  const [featureX, setFeatureX] = useState('');
  const [featureY, setFeatureY] = useState('');
  const [scatterData, setScatterData] = useState(null);
  const [loadingScatter, setLoadingScatter] = useState(false);

  useEffect(() => {
    loadMatrix();
  }, [method, overview]);

  const loadMatrix = async () => {
    setLoadingMatrix(true);
    try {
      const res = await api.getCorrelationMatrix(method);
      setMatrixData(res.data);

      if (res.data?.columns?.length >= 2) {
        if (!featureX || !res.data.columns.includes(featureX)) {
          setFeatureX(res.data.columns[0]);
        }
        if (!featureY || !res.data.columns.includes(featureY)) {
          setFeatureY(res.data.columns[1]);
        }
      }
    } catch (err) {
      console.error('Erreur lors du calcul de la matrice de corrélation:', err);
    } finally {
      setLoadingMatrix(false);
    }
  };

  useEffect(() => {
    if (featureX && featureY && featureX !== featureY) {
      loadScatter();
    }
  }, [featureX, featureY]);

  const loadScatter = async () => {
    setLoadingScatter(true);
    try {
      const res = await api.getCorrelationScatter(featureX, featureY);
      setScatterData(res.data);
    } catch (err) {
      console.error('Erreur lors de la génération du nuage de points:', err);
    } finally {
      setLoadingScatter(false);
    }
  };

  const handleSelectPair = (f1, f2) => {
    setFeatureX(f1);
    setFeatureY(f2);
  };

  const cols = matrixData?.columns || [];

  return (
    <div className="space-y-6">
      
      {/* Barre de contrôle */}
      <div className="bg-[#09090b] border border-zinc-800 p-6 flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <div className="text-[10px] uppercase font-bold tracking-[0.2em] text-zinc-500">
            RELATIONS MULTIVARIÉES
          </div>
          <h3 className="text-sm font-bold uppercase tracking-wide text-white mt-0.5">
            Matrice de Corrélation Linéaire & Monotone
          </h3>
          <p className="text-xs text-zinc-400 mt-0.5">
            Évaluez la colinéarité, l'interdépendance des descripteurs et les associations bivariées majeures.
          </p>
        </div>

        {/* Sélecteur de méthode */}
        <div className="flex items-center space-x-1 p-0.5 bg-zinc-950 border border-zinc-800 text-xs">
          <button
            onClick={() => setMethod('pearson')}
            className={`px-3 py-1 font-semibold uppercase tracking-wider text-[11px] transition-all cursor-pointer ${
              method === 'pearson' ? 'bg-zinc-100 text-zinc-950' : 'text-zinc-400 hover:text-white'
            }`}
          >
            Pearson (Linéaire)
          </button>
          <button
            onClick={() => setMethod('spearman')}
            className={`px-3 py-1 font-semibold uppercase tracking-wider text-[11px] transition-all cursor-pointer ${
              method === 'spearman' ? 'bg-zinc-100 text-zinc-950' : 'text-zinc-400 hover:text-white'
            }`}
          >
            Spearman (Rang)
          </button>
        </div>
      </div>

      {cols.length < 2 ? (
        <div className="bg-[#09090b] border border-zinc-800 p-12 text-center text-zinc-500 font-mono text-xs">
          AU MOINS 2 VARIABLES NUMÉRIQUES SONT REQUISES POUR LA MATRICE DE CORRÉLATION.
        </div>
      ) : (
        <>
          {/* Grille Heatmap & Paires fortes */}
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
            
            {/* Heatmap */}
            <div className="lg:col-span-2 bg-[#09090b] border border-zinc-800 p-6 space-y-4">
              <div className="flex items-center justify-between pb-3 border-b border-zinc-800">
                <div className="text-[10px] uppercase font-bold tracking-[0.18em] text-zinc-500">
                  GRILLE DE CORRÉLATION INTERACTIVE
                </div>
                <div className="flex items-center space-x-3 font-mono text-[10px] text-zinc-400">
                  <span className="flex items-center space-x-1">
                    <span className="w-2 h-2 bg-rose-500" /> <span>Négative (-1.0)</span>
                  </span>
                  <span className="flex items-center space-x-1">
                    <span className="w-2 h-2 bg-zinc-700" /> <span>Neutre (0.0)</span>
                  </span>
                  <span className="flex items-center space-x-1">
                    <span className="w-2 h-2 bg-zinc-200" /> <span>Positive (+1.0)</span>
                  </span>
                </div>
              </div>

              <div className="overflow-x-auto border border-zinc-800 bg-zinc-950">
                <table className="w-full text-center text-xs border-collapse font-mono">
                  <thead>
                    <tr className="bg-zinc-900 text-zinc-400 font-semibold border-b border-zinc-800 text-[10px] uppercase">
                      <th className="p-2 border-r border-zinc-800 text-left bg-zinc-900">
                        Variable
                      </th>
                      {cols.map((c) => (
                        <th key={c} className="p-2 border-r border-zinc-800 truncate max-w-[80px]" title={c}>
                          {c}
                        </th>
                      ))}
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-zinc-900 text-[11px]">
                    {cols.map((rowCol, rIdx) => (
                      <tr key={rowCol}>
                        <td className="p-2 border-r border-zinc-800 font-bold text-left text-white bg-zinc-950 whitespace-nowrap">
                          {rowCol}
                        </td>
                        {cols.map((colCol, cIdx) => {
                          const val = matrixData?.matrix?.[rIdx]?.[cIdx];
                          const bgStyle = getHeatmapColor(val);
                          return (
                            <td 
                              key={colCol} 
                              onClick={() => rIdx !== cIdx && handleSelectPair(rowCol, colCol)}
                              title={`${rowCol} vs ${colCol} : ${val}`}
                              style={{ backgroundColor: bgStyle }}
                              className={`p-2 border-r border-zinc-800 font-bold transition-opacity hover:opacity-80 ${
                                rIdx !== cIdx ? 'cursor-pointer' : 'cursor-default'
                              } ${val === 1 ? 'text-zinc-500' : 'text-white'}`}
                            >
                              {val !== null ? val.toFixed(2) : '-'}
                            </td>
                          );
                        })}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>

            {/* Paires de corrélation les plus fortes */}
            <div className="space-y-4">
              
              {/* Corrélations Positives */}
              <div className="bg-[#09090b] border border-zinc-800 p-5 space-y-3">
                <div className="flex items-center space-x-2 text-zinc-200 text-[10px] font-bold uppercase tracking-[0.18em]">
                  <ArrowUpRight className="w-3.5 h-3.5 text-emerald-400" />
                  <span>Plus Fortes Corrélations Positives</span>
                </div>
                
                <div className="space-y-2">
                  {matrixData?.top_positive?.slice(0, 4).map((p, i) => (
                    <div 
                      key={i}
                      onClick={() => handleSelectPair(p.feature1, p.feature2)}
                      className="bg-zinc-950 hover:bg-zinc-900 border border-zinc-800 hover:border-zinc-600 p-2.5 transition-all cursor-pointer text-xs"
                    >
                      <div className="flex justify-between items-center mb-1 font-mono">
                        <span className="font-bold text-white truncate text-[11px]">{p.feature1} & {p.feature2}</span>
                        <span className="font-bold text-emerald-400 bg-zinc-900 border border-zinc-800 px-1 py-0.5 text-[10px]">
                          +{p.correlation}
                        </span>
                      </div>
                      <div className="text-[10px] text-zinc-400 leading-tight">
                        {p.explanation}
                      </div>
                    </div>
                  ))}
                  {matrixData?.top_positive?.length === 0 && (
                    <div className="text-xs font-mono text-zinc-500 italic">Aucune corrélation positive détectée.</div>
                  )}
                </div>
              </div>

              {/* Corrélations Négatives */}
              <div className="bg-[#09090b] border border-zinc-800 p-5 space-y-3">
                <div className="flex items-center space-x-2 text-zinc-200 text-[10px] font-bold uppercase tracking-[0.18em]">
                  <ArrowDownRight className="w-3.5 h-3.5 text-rose-400" />
                  <span>Plus Fortes Corrélations Négatives</span>
                </div>
                
                <div className="space-y-2">
                  {matrixData?.top_negative?.slice(0, 4).map((p, i) => (
                    <div 
                      key={i}
                      onClick={() => handleSelectPair(p.feature1, p.feature2)}
                      className="bg-zinc-950 hover:bg-zinc-900 border border-zinc-800 hover:border-zinc-600 p-2.5 transition-all cursor-pointer text-xs"
                    >
                      <div className="flex justify-between items-center mb-1 font-mono">
                        <span className="font-bold text-white truncate text-[11px]">{p.feature1} & {p.feature2}</span>
                        <span className="font-bold text-rose-400 bg-zinc-900 border border-zinc-800 px-1 py-0.5 text-[10px]">
                          {p.correlation}
                        </span>
                      </div>
                      <div className="text-[10px] text-zinc-400 leading-tight">
                        {p.explanation}
                      </div>
                    </div>
                  ))}
                  {matrixData?.top_negative?.length === 0 && (
                    <div className="text-xs font-mono text-zinc-500 italic">Aucune corrélation négative détectée.</div>
                  )}
                </div>
              </div>

            </div>

          </div>

          {/* Nuage de points bivarié & régression */}
          <div className="bg-[#09090b] border border-zinc-800 p-6 space-y-6">
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-3 border-b border-zinc-800">
              <div>
                <div className="text-[10px] uppercase font-bold tracking-[0.2em] text-zinc-500">
                  AJUSTEMENT PAR RÉGRESSION LINÉAIRE
                </div>
                <h3 className="text-sm font-bold uppercase tracking-wide text-white mt-0.5">
                  Nuage Bivarié & Droite de Tendance
                </h3>
                <p className="text-xs text-zinc-400 mt-0.5">
                  Visualisez la dispersion empirique bivariée et la pente de régression linéaire ($y = mx + b$).
                </p>
              </div>

              {/* Sélecteurs de variables */}
              <div className="flex flex-wrap items-center gap-3">
                <div className="flex items-center space-x-1.5 text-xs font-mono">
                  <span className="text-zinc-400 font-bold">X :</span>
                  <CustomSelect
                    compact
                    value={featureX}
                    onChange={(val) => setFeatureX(val)}
                    options={cols}
                    style={{ minWidth: '130px' }}
                  />
                </div>

                <div className="flex items-center space-x-1.5 text-xs font-mono">
                  <span className="text-zinc-400 font-bold">Y :</span>
                  <CustomSelect
                    compact
                    value={featureY}
                    onChange={(val) => setFeatureY(val)}
                    options={cols}
                    style={{ minWidth: '130px' }}
                  />
                </div>
              </div>
            </div>

            {/* Zone graphique */}
            <div className="grid grid-cols-1 lg:grid-cols-4 gap-4">
              
              <div className="lg:col-span-3 h-80 bg-zinc-950 border border-zinc-800 p-4 flex items-center justify-center">
                {loadingScatter ? (
                  <div className="text-xs font-mono text-zinc-500">CALCUL DE LA DROITE DE RÉGRESSION...</div>
                ) : scatterData?.points ? (
                  <ResponsiveContainer width="100%" height="100%">
                    <ScatterChart margin={{ top: 10, right: 20, bottom: 20, left: 10 }}>
                      <CartesianGrid strokeDasharray="2 2" stroke="#27272a" />
                      <XAxis 
                        dataKey="x" 
                        name={featureX} 
                        stroke="#71717a" 
                        fontSize={10} 
                        tickLine={false} 
                        fontFamily="monospace"
                      />
                      <YAxis 
                        dataKey="y" 
                        name={featureY} 
                        stroke="#71717a" 
                        fontSize={10} 
                        tickLine={false} 
                        fontFamily="monospace"
                      />
                      <Tooltip 
                        cursor={{ strokeDasharray: '2 2' }} 
                        contentStyle={{ backgroundColor: '#09090b', borderColor: '#27272a', borderRadius: '0', fontSize: '11px', fontFamily: 'monospace' }}
                      />
                      <Scatter 
                        data={scatterData.points} 
                        fill="#e4e4e7" 
                        opacity={0.7} 
                      />
                    </ScatterChart>
                  </ResponsiveContainer>
                ) : (
                  <div className="text-xs font-mono text-zinc-500">SÉLECTIONNEZ 2 VARIABLES DISTINCTES.</div>
                )}
              </div>

              {/* Résumé de régression */}
              <div className="bg-zinc-950 border border-zinc-800 p-4 flex flex-col justify-between text-xs font-mono space-y-3">
                <div>
                  <div className="text-[10px] uppercase font-bold tracking-[0.18em] text-zinc-500 mb-2">
                    PARAMÈTRES LINÉAIRES
                  </div>
                  <div className="text-white font-bold truncate">{featureX} vs {featureY}</div>
                </div>

                {scatterData && (
                  <div className="space-y-2 border-t border-zinc-800 pt-3 text-[11px]">
                    <div className="flex justify-between">
                      <span className="text-zinc-500">PEARSON r :</span>
                      <span className="font-bold text-white">{scatterData.correlation}</span>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-zinc-500">VARIANCE R² :</span>
                      <span className="font-bold text-white">{(scatterData.r_squared * 100).toFixed(2)}%</span>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-zinc-500">PENTE (m) :</span>
                      <span className="text-zinc-300">{scatterData.slope}</span>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-zinc-500">ORDONNÉE (b) :</span>
                      <span className="text-zinc-300">{scatterData.intercept}</span>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-zinc-500">ÉCHANTILLONS :</span>
                      <span className="text-zinc-400">{scatterData.sampled_points}</span>
                    </div>
                  </div>
                )}

                <div className="border-t border-zinc-800 pt-2 text-[10px] text-zinc-400">
                  ÉQUATION : <span className="font-bold text-white">y = {scatterData?.slope || 0}x + {scatterData?.intercept || 0}</span>
                </div>
              </div>

            </div>
          </div>
        </>
      )}

    </div>
  );
}

function getHeatmapColor(val) {
  if (val === null || val === undefined) return '#09090b';
  if (val === 1) return '#27272a';
  if (val > 0) {
    const alpha = Math.min(Math.max(val * 0.7, 0.1), 0.85);
    return `rgba(255, 255, 255, ${alpha * 0.4})`;
  } else {
    const alpha = Math.min(Math.max(Math.abs(val) * 0.7, 0.1), 0.85);
    return `rgba(244, 63, 94, ${alpha * 0.5})`;
  }
}
