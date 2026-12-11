import React, { useState, useEffect } from 'react';
import { 
  Binary, 
  Sparkles, 
  ArrowRight,
  AlertCircle,
  X
} from 'lucide-react';
import { api } from '../services/api';
import { useLanguage } from '../context/LanguageContext';
import CustomSelect from './CustomSelect';

export default function EncodingTab({ overview, onOpenPreview, refreshTrigger }) {
  const { t } = useLanguage();
  const [features, setFeatures] = useState([]);
  const [loading, setLoading] = useState(true);
  const [configs, setConfigs] = useState({});
  const [guardrailAlert, setGuardrailAlert] = useState(null);

  const semanticTypes = overview?.semantic_types || {};

  useEffect(() => {
    loadFeatures();
  }, [refreshTrigger, overview]);

  useEffect(() => {
    if (!guardrailAlert) return;
    const timer = setTimeout(() => setGuardrailAlert(null), 6000);
    return () => clearTimeout(timer);
  }, [guardrailAlert]);

  const loadFeatures = async () => {
    setLoading(true);
    try {
      const res = await api.getEncodingFeatures();
      // Exclure strictement la Variable Cible et les variables numériques (0/1 ou continues)
      const validFeatures = (res.data || []).filter((f) => {
        if (f.feature === overview?.target_column || f.is_target) return false;
        const semType = f.semantic_type || semanticTypes[f.feature]?.semantic_type;
        if (semType === 'Numérique continu' || semType === 'Numérique discret') {
          return false;
        }
        return true;
      });
      setFeatures(validFeatures);

      const initConfigs = {};
      validFeatures.forEach((f) => {
        initConfigs[f.feature] = {
          method: f.recommended_method || 'one_hot',
          dropFirst: false
        };
      });
      setConfigs(initConfigs);
    } catch (err) {
      console.error('Erreur lors du chargement des variables d\'encodage:', err);
    } finally {
      setLoading(false);
    }
  };

  const handleConfigChange = (feat, key, val) => {
    setConfigs((prev) => ({
      ...prev,
      [feat]: {
        ...prev[feat],
        [key]: val
      }
    }));
  };

  const handleMethodSelect = (feat, newMethod) => {
    if (newMethod === 'target') {
      const isSupervised = overview?.task_type === 'supervised' && !!overview?.target_column && overview.target_column !== feat;
      if (!isSupervised) {
        setGuardrailAlert(
          t(
            'enc_guardrail_blocked',
            "Action bloquée : Veuillez d'abord activer l'Apprentissage Supervisé et sélectionner une Variable Cible dans l'étape 1 (Ingestion et Cible)."
          )
        );
        return; // Block change
      }
    }
    setGuardrailAlert(null);
    handleConfigChange(feat, 'method', newMethod);
  };

  const handlePreview = async (feat) => {
    if (feat === overview?.target_column) {
      alert("Impossible d'encoder la variable cible directement.");
      return;
    }
    const cfg = configs[feat] || { method: 'one_hot', dropFirst: false };
    if (cfg.method === 'target') {
      const isSupervised = overview?.task_type === 'supervised' && !!overview?.target_column && overview.target_column !== feat;
      if (!isSupervised) {
        setGuardrailAlert(
          t(
            'enc_guardrail_blocked',
            "Action bloquée : Veuillez d'abord activer l'Apprentissage Supervisé et sélectionner une Variable Cible dans l'étape 1 (Ingestion et Cible)."
          )
        );
        return;
      }
    }
    try {
      const res = await api.previewEncoding(feat, cfg.method, cfg.dropFirst);
      onOpenPreview({
        title: `Prévisualisation de l'encodage catégoriel : ${feat}`,
        subtitle: `Méthode : ${cfg.method.toUpperCase()} ${cfg.dropFirst ? '(drop_first=True)' : ''}`,
        previewData: res.data,
        actionType: 'encoding',
        payload: {
          feature: feat,
          method: cfg.method,
          dropFirst: cfg.dropFirst
        }
      });
    } catch (err) {
      alert(`Erreur de prévisualisation : ${err.response?.data?.detail || err.message}`);
    }
  };

  const encodingOptions = [
    { value: 'one_hot', label: t('enc_one_hot', 'Encodage One-Hot (pd.get_dummies)') },
    { value: 'ordinal', label: t('enc_ordinal', 'Encodage Ordinal / Label (0, 1, 2...)') },
    { value: 'binary', label: t('enc_binary', 'Encodage Binaire (Colonnes log2)') },
    { value: 'frequency', label: t('enc_frequency', 'Encodage par Fréquence / Prévalence') },
    { value: 'target', label: t('enc_target', 'Encodage par la Cible (Target Encoding)') },
    { value: 'drop_column', label: t('enc_drop', 'Supprimer la Colonne') },
    { value: 'keep', label: t('enc_keep', 'Conserver tel quel') },
  ];

  if (loading) {
    return <div className="p-12 text-center text-zinc-500 font-mono text-xs">AUDIT DE LA CARDINALITÉ QUALITATIVE...</div>;
  }

  return (
    <div className="space-y-6">
      
      {/* Entête */}
      <div className="bg-[#09090b] border border-zinc-800 p-6 rounded-xl">
        <div>
          <div className="text-[10px] uppercase font-bold tracking-[0.2em] text-[#3884F5]">
            {t('enc_badge', 'TRANSFORMATION TENSORIELLE')}
          </div>
          <h3 className="text-base font-bold text-white mt-0.5">
            {t('enc_title', "Protocole d'Encodage des Variables Qualitatives")}
          </h3>
          <p className="text-xs text-zinc-400 mt-0.5">
            {t('enc_subtitle', 'Transformez les modalités qualitatives en représentations numériques adaptées à la modélisation.')}
          </p>
        </div>
      </div>

      {/* Alerte Garde-Fou Target Encoding */}
      {guardrailAlert && (
        <div className="flex items-center justify-between p-4 bg-rose-50 border border-rose-200 text-rose-800 rounded-xl shadow-sm text-xs font-semibold animate-in fade-in duration-150">
          <div className="flex items-center space-x-2.5">
            <AlertCircle className="w-5 h-5 text-rose-600 shrink-0" />
            <span>{guardrailAlert}</span>
          </div>
          <button
            type="button"
            onClick={() => setGuardrailAlert(null)}
            className="p-1 hover:bg-rose-100 rounded text-rose-600 transition-colors cursor-pointer"
            title="Fermer"
          >
            <X className="w-4 h-4" />
          </button>
        </div>
      )}

      {features.length === 0 ? (
        <div className="bg-[#09090b] border border-zinc-800 p-12 text-center text-zinc-500 font-mono text-xs rounded-xl">
          {t('enc_no_features', 'AUCUNE VARIABLE QUALITATIVE DANS LA MATRICE ACTIVE DU JEU DE DONNÉES.')}
        </div>
      ) : (
        <div className="space-y-3">
          {features.map((f) => {
            const cfg = configs[f.feature] || { method: f.recommended_method || 'one_hot', dropFirst: false };
            const isTarget = f.is_target;
            const activeSemanticType = f.semantic_type || semanticTypes[f.feature]?.semantic_type || f.dtype;

            return (
              <div 
                key={f.feature}
                className={`bg-[#09090b] border p-4 space-y-3 rounded-xl transition-colors ${
                  isTarget ? 'border-zinc-500 bg-zinc-950' : 'border-zinc-800 hover:border-zinc-700'
                }`}
              >
                {/* Entête variable */}
                <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
                  <div className="flex items-center space-x-3 font-mono">
                    <span className="font-bold text-sm text-white">{f.feature}</span>
                    {/* Badge type sémantique synchronisé */}
                    <span className="text-[10px] uppercase px-2 py-0.5 bg-white border border-[#0A2472]/30 text-[#0A2472] rounded font-semibold">
                      {activeSemanticType}
                    </span>
                    {isTarget && (
                      <span className="text-[10px] uppercase px-2 py-0.5 bg-white border border-[#0A2472]/30 text-[#0A2472] font-semibold rounded">
                        {t('enc_target_var', 'VARIABLE CIBLE')}
                      </span>
                    )}
                  </div>

                  <div className="flex items-center space-x-3 text-xs font-mono text-zinc-400">
                    <div>
                      {t('enc_cardinality', 'CARDINALITÉ :')} <strong className="text-white">{f.unique_count}</strong> {t('enc_modalities', 'MODALITÉS')}
                    </div>
                    {f.missing_count > 0 && (
                      <span className="text-amber-400 font-bold">({f.missing_count} {t('enc_missing', 'MANQUANTS')})</span>
                    )}
                  </div>
                </div>

                {/* Profil des modalités */}
                {f.top_categories && f.top_categories.length > 0 && (
                  <div className="flex flex-wrap items-center gap-1 font-mono text-[10px]">
                    <span className="text-zinc-500 uppercase font-bold">{t('enc_top_categories', 'PRINCIPALES MODALITÉS :')}</span>
                    {f.top_categories.map((c) => (
                      <span key={c.category} className="px-1.5 py-0.5 bg-zinc-950 border border-zinc-800 text-zinc-300 rounded">
                        {c.category} ({c.count})
                      </span>
                    ))}
                    {f.unique_count > 5 && (
                      <span className="text-zinc-500">+{f.unique_count - 5} {t('enc_others', 'autres')}</span>
                    )}
                  </div>
                )}

                {/* Justification statistique */}
                <div className="bg-zinc-950 border border-zinc-800 p-3.5 flex items-start space-x-3 text-xs rounded-lg">
                  <div className="p-1 border border-zinc-700 bg-zinc-900 text-zinc-400 shrink-0 mt-0.5 rounded">
                    <Sparkles className="w-3.5 h-3.5" />
                  </div>
                  <div>
                    <div className="flex items-center space-x-2 font-mono">
                      <span className="text-[10px] uppercase font-bold text-zinc-400">{t('enc_recommendation', 'RECOMMANDATION :')}</span>
                      <span className="px-2 py-0.5 bg-white border border-[#0A2472]/30 text-[#0A2472] font-semibold uppercase text-[10px] rounded">
                        {f.recommended_method}
                      </span>
                    </div>
                    <p className="text-zinc-400 mt-1.5 leading-relaxed text-[11px]">
                      {f.justification}
                    </p>
                  </div>
                </div>

                {/* Contrôles */}
                <div className="flex flex-wrap items-center justify-between gap-3 pt-2 border-t border-zinc-900">
                  <div className="flex flex-wrap items-center gap-3">
                    <div className="text-[10px] font-mono uppercase font-bold text-zinc-500">{t('enc_encoding_label', 'ENCODAGE :')}</div>

                    <CustomSelect
                      value={cfg.method}
                      onChange={(val) => handleMethodSelect(f.feature, val)}
                      options={encodingOptions}
                      style={{ minWidth: '270px' }}
                    />

                    {cfg.method === 'one_hot' && (
                      <label className="flex items-center space-x-1.5 text-xs text-zinc-300 font-mono cursor-pointer">
                        <input
                          type="checkbox"
                          checked={cfg.dropFirst}
                          onChange={(e) => handleConfigChange(f.feature, 'dropFirst', e.target.checked)}
                          className="rounded border-zinc-700 text-[#0A2472] focus:ring-0"
                        />
                        <span>{t('enc_drop_first', 'drop_first (k-1 indicatrices)')}</span>
                      </label>
                    )}
                  </div>

                  <button
                    onClick={() => handlePreview(f.feature)}
                    className="flex items-center space-x-2 px-4 py-2 text-xs font-bold uppercase tracking-wider bg-zinc-100 hover:bg-white text-zinc-950 rounded-lg transition-all cursor-pointer shadow-sm"
                  >
                    <span>{t('enc_preview_btn', 'PRÉVISUALISER & VALIDER')}</span>
                    <ArrowRight className="w-3.5 h-3.5" />
                  </button>
                </div>
              </div>
            );
          })}
        </div>
      )}

    </div>
  );
}
