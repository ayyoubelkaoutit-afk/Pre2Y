import React, { useState, useEffect, useRef } from 'react';
import { 
  Menu, 
  Check, 
  DatabaseZap, 
  BarChart3, 
  Grid2x2X, 
  CopyMinus, 
  ChartCandlestick, 
  Waypoints, 
  Binary, 
  Wrench,
  Scale,
  Layers,
  Gauge,
  ShieldCheck 
} from 'lucide-react';

import { useLanguage } from '../context/LanguageContext';

export const PIPELINE_STEPS = [
  { id: 'upload', label: 'Ingestion et Cible', icon: DatabaseZap },
  { id: 'overview', label: 'Profilage Statistique', icon: BarChart3 },
  { id: 'missing', label: 'Valeurs Manquantes', icon: Grid2x2X },
  { id: 'duplicates', label: 'Déduplication', icon: CopyMinus },
  { id: 'outliers', label: 'Valeurs Aberrantes', icon: ChartCandlestick },
  { id: 'encoding', label: 'Encodage Catégoriel', icon: Binary },
  { id: 'feature_engineering', label: 'Ingénierie Variables', icon: Wrench },
  { id: 'scaling', label: "Mise à l'échelle", icon: Scale },
  { id: 'imbalance', label: 'Équilibrage SMOTE', icon: Layers },
  { id: 'correlation', label: 'Analyse Multivariée', icon: Waypoints },
  { id: 'validation', label: 'Validation Croisée', icon: Gauge },
  { id: 'history', label: 'Audit et Exportation', icon: ShieldCheck }
];

export default function PipelineDrawer({
  activeTab,
  onSelectTab,
  isLoaded,
  completedSteps = [],
  overview = null
}) {
  const { t } = useLanguage();
  const [isOpen, setIsOpen] = useState(false);
  const [isPinned, setIsPinned] = useState(false);
  const triggerRef = useRef(null);
  const drawerRef = useRef(null);
  const timeoutRef = useRef(null);

  const activeStep = PIPELINE_STEPS.find((s) => s.id === activeTab) || PIPELINE_STEPS[0];
  const activeLabel = t(`step_${activeStep.id}`, activeStep.label);

  // Gestion du survol avec période de grâce (Notion-style interaction)
  const handleMouseEnter = () => {
    if (timeoutRef.current) {
      clearTimeout(timeoutRef.current);
      timeoutRef.current = null;
    }
    setIsOpen(true);
  };

  const handleMouseLeave = () => {
    if (!isPinned) {
      timeoutRef.current = setTimeout(() => {
        setIsOpen(false);
      }, 220);
    }
  };

  // Clic pour épingler / basculer l'état
  const handleTriggerClick = () => {
    if (isPinned) {
      setIsPinned(false);
      setIsOpen(false);
    } else {
      setIsPinned(true);
      setIsOpen(true);
    }
  };

  // Fermeture lors d'un clic en dehors si non épinglé ou pour désépingler
  useEffect(() => {
    const handleOutsideClick = (event) => {
      if (
        drawerRef.current &&
        !drawerRef.current.contains(event.target) &&
        triggerRef.current &&
        !triggerRef.current.contains(event.target)
      ) {
        setIsPinned(false);
        setIsOpen(false);
      }
    };

    document.addEventListener('mousedown', handleOutsideClick);
    return () => {
      document.removeEventListener('mousedown', handleOutsideClick);
      if (timeoutRef.current) clearTimeout(timeoutRef.current);
    };
  }, []);

  return (
    <>
      {/* Bouton Déclencheur Pilule à Gauche (Directement sous le Logo PRE2Y à left: 24px, top: 78px) */}
      <div
        className="fixed left-[24px] top-[78px] z-[45]"
        onMouseEnter={handleMouseEnter}
        onMouseLeave={handleMouseLeave}
      >
        <button
          ref={triggerRef}
          type="button"
          onClick={handleTriggerClick}
          className="flex items-center space-x-2.5 transition-all duration-200 hover:bg-white cursor-pointer select-none"
          style={{
            background: 'rgba(255, 255, 255, 0.94)',
            backdropFilter: 'blur(14px)',
            border: '1px solid #CBD5E1',
            borderRadius: '9999px',
            padding: '8px 16px',
            boxShadow: '0 4px 14px rgba(15, 23, 42, 0.08)'
          }}
          title={isPinned ? 'Volet épinglé (cliquer pour masquer)' : 'Survoler ou cliquer pour ouvrir le menu'}
        >
          <Menu 
            size={18} 
            strokeWidth={1.75} 
            strokeLinecap="round" 
            strokeLinejoin="round" 
            className="text-slate-700 shrink-0" 
          />
          <span className="w-2 h-2 rounded-full bg-[#0A2472] shrink-0" />
          <span className="text-[13px] font-semibold tracking-wide text-slate-800">
            {activeLabel}
          </span>
          {isPinned && (
            <span className="text-[10px] text-slate-400 font-mono ml-1">●</span>
          )}
        </button>
      </div>

      {/* Volet Latéral Déroulant Révélé au Survol (Notion-Style) */}
      {isOpen && (
        <div
          ref={drawerRef}
          onMouseEnter={handleMouseEnter}
          onMouseLeave={handleMouseLeave}
          className="fixed left-[24px] top-[126px] z-[50] flex flex-col overflow-hidden"
          style={{
            width: '280px',
            background: 'rgba(255, 255, 255, 0.94)',
            backdropFilter: 'blur(14px)',
            border: '1px solid #CBD5E1',
            borderRadius: '12px',
            boxShadow: '0 20px 40px rgba(15, 23, 42, 0.12)',
            transition: 'all 220ms cubic-bezier(0.16, 1, 0.3, 1)'
          }}
        >
          {/* En-tête du volet */}
          <div className="px-4 py-3 border-b border-[#CBD5E1]/70 flex items-center justify-between text-[11px] font-bold uppercase tracking-wider text-slate-500 bg-slate-50/70">
            <span>Étapes du Pipeline</span>
            <span className="text-[#0A2472] font-semibold font-mono">
              {completedSteps.length}/{PIPELINE_STEPS.length} TERMINÉES
            </span>
          </div>

          {/* Liste des étapes dans l'ordre séquentiel exact */}
          <div className="py-2 flex flex-col">
            {PIPELINE_STEPS.map((step) => {
              const Icon = step.icon;
              const isActive = activeTab === step.id;
              const isImbalanceEligible =
                overview?.task_type === 'supervised' &&
                Boolean(overview?.target_column) &&
                overview?.target_analysis?.target_type === 'classification';
              const isImbalanceLocked = step.id === 'imbalance' && isLoaded && !isImbalanceEligible;
              const isDisabled = (!isLoaded && step.id !== 'upload') || isImbalanceLocked;
              const isCompleted = completedSteps.includes(step.id);

              return (
                <button
                  key={step.id}
                  type="button"
                  disabled={isDisabled}
                  title={
                    isImbalanceLocked
                      ? "Disponible uniquement en mode Apprentissage Supervisé avec une variable cible de classification."
                      : undefined
                  }
                  onClick={() => {
                    onSelectTab(step.id);
                    if (!isPinned) setIsOpen(false);
                  }}
                  className={`w-full flex items-center px-4 py-2.5 text-[13px] font-semibold transition-all duration-150 text-left ${
                    isDisabled 
                      ? 'opacity-40 cursor-not-allowed text-slate-400' 
                      : 'cursor-pointer hover:bg-slate-100/80 text-slate-700'
                  }`}
                  style={{
                    borderLeft: isActive ? '3px solid #0A2472' : '3px solid transparent',
                    backgroundColor: isActive ? '#EFF6FF' : undefined,
                    color: isActive ? '#0A2472' : undefined,
                    fontWeight: isActive ? 700 : 600
                  }}
                >
                  <Icon 
                    size={18} 
                    strokeWidth={1.75} 
                    strokeLinecap="round" 
                    strokeLinejoin="round" 
                    className={`shrink-0 mr-3 ${isActive ? 'text-[#0A2472]' : 'text-slate-500'}`} 
                  />
                  
                  <span className="truncate flex-1">
                    {t(`step_${step.id}`, step.label)}
                  </span>

                  {/* Indicateur d'étape terminée */}
                  {isCompleted && (
                    <Check 
                      size={15} 
                      strokeWidth={2} 
                      strokeLinecap="round" 
                      strokeLinejoin="round" 
                      className="text-[#0A2472] ml-2 shrink-0" 
                    />
                  )}
                </button>
              );
            })}
          </div>
        </div>
      )}
    </>
  );
}
