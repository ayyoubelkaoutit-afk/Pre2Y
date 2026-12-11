import React from 'react';
import { 
  Database, 
  Crosshair, 
  Undo2, 
  Redo2, 
  RotateCcw, 
  Download,
  Globe
} from 'lucide-react';
import { useLanguage } from '../context/LanguageContext';
import CustomSelect from './CustomSelect';

export default function Navbar({
  overview,
  historyData,
  onUndo,
  onRedo,
  onReset,
  loadingAction
}) {
  const { lang, setLang, t } = useLanguage();
  const isLoaded = overview && overview.rows > 0;

  return (
    <header 
      className="fixed top-0 left-0 right-0 h-[64px] z-40 flex items-center justify-between gap-2"
      style={{
        padding: '0 16px',
        background: 'rgba(255, 255, 255, 0.94)',
        backdropFilter: 'blur(14px)',
        borderBottom: '1px solid #CBD5E1',
        boxShadow: '0 2px 10px rgba(15, 23, 42, 0.04)'
      }}
    >
      {/* Zone Gauche & Centre-Gauche */}
      <div className="flex items-center space-x-4 min-w-0">
        
        {/* Identité de Marque */}
        <div className="flex items-center space-x-3 shrink-0">
          <div className="flex flex-col">
            <span className="font-extrabold text-[1.4rem] tracking-[0.08em] font-mono leading-none text-[#0F172A] flex items-center">
              PRE2<span className="text-[#0A2472] border-b-[2.5px] border-[#0A2472] pb-0.5 ml-[1px]">Y</span>
            </span>
            <span className="text-[9px] font-bold tracking-[0.16em] text-slate-500 uppercase mt-1">
              {t('brand_subtitle', 'PRÉTRAITEMENT AUTOMATISÉ & AUDIT')}
            </span>
          </div>
        </div>

        {/* Séparateur vertical subtil */}
        {isLoaded && <div className="h-6 w-px bg-[#CBD5E1] hidden md:block shrink-0" />}

        {/* Centre-Gauche : Pilule Métadonnées du Jeu de Données */}
        {isLoaded && (
          <div 
            className="hidden md:flex items-center space-x-2.5 text-xs rounded-lg px-3 py-1.5 truncate max-w-[260px] lg:max-w-none"
            style={{
              background: 'rgba(241, 245, 249, 0.90)',
              border: '1px solid #CBD5E1'
            }}
          >
            {/* Nom du fichier avec troncature et infobulle title */}
            <div className="flex items-center space-x-1.5 font-mono text-[12px] text-slate-800 shrink-0">
              <Database size={16} strokeWidth={1.75} strokeLinecap="round" strokeLinejoin="round" className="text-[#0A2472] shrink-0" />
              <span
                title={overview.filename || 'dataset.csv'}
                className="font-semibold text-[#0F172A] inline-block truncate max-w-[120px] lg:max-w-[200px]"
              >
                {overview.filename || 'dataset.csv'}
              </span>
            </div>

            <span className="text-slate-400 font-mono shrink-0">/</span>

            {/* Dimensions */}
            <span className="text-slate-600 font-mono text-[12px] shrink-0">
              {overview.rows.toLocaleString()} {t('nav_rows', 'LIGNES')} × {overview.columns} {t('nav_cols', 'COLS')}
            </span>

            <span className="text-slate-400 font-mono shrink-0">/</span>

            {/* Configuration d'apprentissage & cible */}
            <div className="flex items-center space-x-1.5 font-mono text-[12px] text-slate-700 shrink-0 truncate">
              <Crosshair size={16} strokeWidth={1.75} strokeLinecap="round" strokeLinejoin="round" className="text-[#0A2472] shrink-0" />
              <span className="uppercase font-semibold text-slate-800 truncate">
                {overview.task_type === 'supervised' ? t('nav_supervised', 'SUPERVISÉ') : t('nav_unsupervised', 'NON SUPERVISÉ')} : {overview.target_column || t('nav_none', 'AUCUNE')}
              </span>
            </div>
          </div>
        )}
      </div>

      {/* Zone Droite : Contrôles d'Historique + Export CSV + Langue */}
      <div className="flex items-center space-x-2.5 shrink-0 ml-auto">
        
        {/* Contrôles d'Historique (Icon-Only) */}
        {isLoaded && (
          <div className="flex items-center space-x-1.5 shrink-0">
            <button
              type="button"
              onClick={onUndo}
              disabled={!historyData?.can_undo || loadingAction}
              title={t('nav_undo', 'Annuler')}
              className="p-2 bg-white hover:bg-slate-50 text-slate-700 hover:text-[#0A2472] border border-[#CBD5E1] rounded-lg transition-all shadow-xs disabled:opacity-40 disabled:cursor-not-allowed cursor-pointer"
            >
              <Undo2 size={16} strokeWidth={1.75} strokeLinecap="round" strokeLinejoin="round" />
            </button>

            <button
              type="button"
              onClick={onRedo}
              disabled={!historyData?.can_redo || loadingAction}
              title={t('nav_redo', 'Rétablir')}
              className="p-2 bg-white hover:bg-slate-50 text-slate-700 hover:text-[#0A2472] border border-[#CBD5E1] rounded-lg transition-all shadow-xs disabled:opacity-40 disabled:cursor-not-allowed cursor-pointer"
            >
              <Redo2 size={16} strokeWidth={1.75} strokeLinecap="round" strokeLinejoin="round" />
            </button>

            <button
              type="button"
              onClick={onReset}
              disabled={historyData?.total_steps === 0 || loadingAction}
              title={t('nav_reset', 'Réinitialiser')}
              className="p-2 bg-white hover:bg-rose-50 text-slate-600 hover:text-rose-600 border border-[#CBD5E1] rounded-lg transition-all shadow-xs disabled:opacity-40 disabled:cursor-not-allowed cursor-pointer"
            >
              <RotateCcw size={16} strokeWidth={1.75} strokeLinecap="round" strokeLinejoin="round" />
            </button>
          </div>
        )}

        {/* Séparateur vertical */}
        {isLoaded && <div className="h-5 w-px bg-[#CBD5E1] hidden sm:block shrink-0" />}

        {/* Action Export CSV (Label hidden on screens < xl) */}
        {isLoaded && (
          <div className="flex items-center shrink-0">
            <a
              href="/api/export/csv"
              download
              title={t('nav_export_csv', 'EXPORTER CSV')}
              className="flex items-center space-x-1.5 px-3 py-1.5 xl:px-3.5 bg-white hover:bg-slate-50 text-slate-700 hover:text-[#0A2472] border border-[#CBD5E1] rounded-lg text-[13px] font-semibold tracking-wide uppercase transition-all shadow-xs shrink-0"
            >
              <Download size={16} strokeWidth={1.75} strokeLinecap="round" strokeLinejoin="round" className="text-[#0A2472]" />
              <span className="hidden xl:inline">{t('nav_export_csv', 'EXPORTER CSV')}</span>
            </a>
          </div>
        )}

        {/* Séparateur vertical */}
        <div className="h-5 w-px bg-[#CBD5E1] shrink-0" />

        {/* Sélecteur de Langue Icon-Only avec Globe */}
        <div className="shrink-0">
          <CustomSelect
            iconOnly
            icon={<Globe size={16} strokeWidth={1.75} className="text-[#0A2472]" />}
            title={lang === 'fr' ? 'Langue : Français' : 'Language: English'}
            value={lang}
            onChange={(newLang) => setLang(newLang)}
            options={[
              { value: 'fr', label: 'Français' },
              { value: 'en', label: 'English' }
            ]}
          />
        </div>

      </div>
    </header>
  );
}
