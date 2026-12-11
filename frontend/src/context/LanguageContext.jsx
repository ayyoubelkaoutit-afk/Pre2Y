import React, { createContext, useContext, useState, useEffect } from 'react';

const translations = {
  fr: {
    // Brand
    brand_subtitle: 'PRÉTRAITEMENT AUTOMATISÉ & AUDIT',

    // Navbar
    nav_undo: 'Annuler',
    nav_redo: 'Rétablir',
    nav_reset: 'Réinitialiser',
    nav_export_csv: 'EXPORTER CSV',
    nav_supervised: 'SUPERVISÉ',
    nav_unsupervised: 'NON SUPERVISÉ',
    nav_none: 'AUCUNE',
    nav_rows: 'LIGNES',
    nav_cols: 'COLS',
    nav_language: 'Langue',

    // Steps
    step_upload: 'Ingestion et Cible',
    step_overview: 'Profilage Statistique',
    step_missing: 'Valeurs Manquantes',
    step_duplicates: 'Déduplication',
    step_outliers: 'Valeurs Aberrantes',
    step_encoding: 'Encodage Catégoriel',
    step_feature_engineering: 'Ingénierie Variables',
    step_scaling: "Mise à l'échelle",
    step_imbalance: 'Équilibrage SMOTE',
    step_correlation: 'Analyse Multivariée',
    step_validation: 'Validation Croisée',
    step_history: 'Audit et Exportation',

    // Drawer
    drawer_pipeline: 'PIPELINE PRE2Y',
    drawer_steps: 'Étapes du Traitement',
    drawer_completed: 'Terminé',
    drawer_active: 'En cours',

    // Encoding Tab
    enc_badge: 'TRANSFORMATION TENSORIELLE',
    enc_title: "Protocole d'Encodage des Variables Qualitatives",
    enc_subtitle: 'Transformez les modalités qualitatives en représentations numériques adaptées à la modélisation.',
    enc_no_features: 'AUCUNE VARIABLE QUALITATIVE DANS LA MATRICE ACTIVE DU JEU DE DONNÉES.',
    enc_cardinality: 'CARDINALITÉ :',
    enc_modalities: 'MODALITÉS',
    enc_missing: 'MANQUANTS',
    enc_top_categories: 'PRINCIPALES MODALITÉS :',
    enc_others: 'autres',
    enc_target_var: 'VARIABLE CIBLE',
    enc_recommendation: 'RECOMMANDATION :',
    enc_encoding_label: 'ENCODAGE :',
    enc_preview_btn: 'PRÉVISUALISER & VALIDER',
    enc_drop_first: 'drop_first (k-1 indicatrices)',
    enc_one_hot: 'Encodage One-Hot (pd.get_dummies)',
    enc_ordinal: 'Encodage Ordinal / Label (0, 1, 2...)',
    enc_binary: 'Encodage Binaire (Colonnes log2)',
    enc_frequency: 'Encodage par Fréquence / Prévalence',
    enc_target: 'Encodage par la Cible (Target Encoding)',
    enc_drop: 'Supprimer la Colonne',
    enc_keep: 'Conserver tel quel',
    enc_guardrail_blocked: "Action bloquée : Veuillez d'abord activer l'Apprentissage Supervisé et sélectionner une Variable Cible dans l'étape 1 (Ingestion et Cible).",

    // General common
    common_save: 'Enregistrer',
    common_cancel: 'Annuler',
    common_confirm: 'Confirmer',
    common_apply: 'Appliquer',
    common_close: 'Fermer',
  },
  en: {
    // Brand
    brand_subtitle: 'AUTOMATED PREPROCESSING & AUDIT',

    // Navbar
    nav_undo: 'Undo',
    nav_redo: 'Redo',
    nav_reset: 'Reset',
    nav_export_csv: 'EXPORT CSV',
    nav_supervised: 'SUPERVISED',
    nav_unsupervised: 'UNSUPERVISED',
    nav_none: 'NONE',
    nav_rows: 'ROWS',
    nav_cols: 'COLS',
    nav_language: 'Language',

    // Steps
    step_upload: 'Ingestion & Target',
    step_overview: 'Statistical Profiling',
    step_missing: 'Missing Values',
    step_duplicates: 'Deduplication',
    step_outliers: 'Outliers',
    step_encoding: 'Categorical Encoding',
    step_feature_engineering: 'Feature Engineering',
    step_scaling: 'Feature Scaling',
    step_imbalance: 'SMOTE Imbalance',
    step_correlation: 'Multivariate Analysis',
    step_validation: 'Cross-Validation',
    step_history: 'Audit & Export',

    // Drawer
    drawer_pipeline: 'PRE2Y PIPELINE',
    drawer_steps: 'Processing Steps',
    drawer_completed: 'Completed',
    drawer_active: 'In progress',

    // Encoding Tab
    enc_badge: 'TENSORIAL TRANSFORMATION',
    enc_title: 'Categorical Encoding Protocol',
    enc_subtitle: 'Transform qualitative modalities into numerical representations suitable for machine learning models.',
    enc_no_features: 'NO CATEGORICAL VARIABLES IN THE ACTIVE DATASET MATRIX.',
    enc_cardinality: 'CARDINALITY:',
    enc_modalities: 'MODALITIES',
    enc_missing: 'MISSING',
    enc_top_categories: 'TOP MODALITIES:',
    enc_others: 'others',
    enc_target_var: 'TARGET VARIABLE',
    enc_recommendation: 'RECOMMENDATION:',
    enc_encoding_label: 'ENCODING:',
    enc_preview_btn: 'PREVIEW & VALIDATE',
    enc_drop_first: 'drop_first (k-1 dummy columns)',
    enc_one_hot: 'One-Hot Encoding (pd.get_dummies)',
    enc_ordinal: 'Ordinal / Label Encoding (0, 1, 2...)',
    enc_binary: 'Binary Encoding (log2 bit columns)',
    enc_frequency: 'Frequency / Prevalence Encoding',
    enc_target: 'Target Encoding (Smoothed Mean)',
    enc_drop: 'Drop Column',
    enc_keep: 'Keep Unchanged',
    enc_guardrail_blocked: 'Action blocked: Please first enable Supervised Learning and select a Target Variable in Step 1 (Ingestion & Target).',

    // General common
    common_save: 'Save',
    common_cancel: 'Cancel',
    common_confirm: 'Confirm',
    common_apply: 'Apply',
    common_close: 'Close',
  }
};

const LanguageContext = createContext({
  lang: 'fr',
  setLang: () => {},
  t: (key, fallback) => fallback || key,
});

export function LanguageProvider({ children }) {
  // Default language is strictly 'fr' (French)
  const [lang, setLang] = useState(() => {
    try {
      return localStorage.getItem('pre2y_lang') || 'fr';
    } catch {
      return 'fr';
    }
  });

  useEffect(() => {
    try {
      localStorage.setItem('pre2y_lang', lang);
    } catch {}
  }, [lang]);

  const t = (key, fallback) => {
    const dict = translations[lang] || translations.fr;
    if (dict && dict[key] !== undefined) {
      return dict[key];
    }
    const fallbackDict = translations.fr;
    if (fallbackDict && fallbackDict[key] !== undefined) {
      return fallbackDict[key];
    }
    return fallback !== undefined ? fallback : key;
  };

  return (
    <LanguageContext.Provider value={{ lang, setLang, t }}>
      {children}
    </LanguageContext.Provider>
  );
}

export function useLanguage() {
  return useContext(LanguageContext);
}

export default LanguageContext;
