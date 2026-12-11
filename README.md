# Pre2Y - Application d'Audit & Prétraitement Automatisé des Données

**Pre2Y** est une plateforme web d'audit et de prétraitement automatisé des données de niveau entreprise, développée avec un backend robuste en **Python (FastAPI, Pandas, Scikit-learn, SciPy, OpenPyXL)** et une interface réactive et moderne en **React (Vite, Tailwind CSS, Recharts, Lucide Icons)**.

L'application guide les data scientists et ingénieurs en apprentissage automatique à travers un pipeline de prétraitement séquentiel et rigoureux. Elle inspecte automatiquement les jeux de données, détecte les anomalies statistiques, génère des recommandations de transformation statistiquement justifiées, fournit des comparaisons interactives avant/après avec modal de validation, et génère un **rapport d'audit Excel (.xlsx) multi-feuilles téléchargeable** comprenant une feuille de synthèse et une feuille dédiée par variable.

---

## Design, Typographie & Interface Utilisateur

- **Typographie principale** : `Noverion Sans Semi Bold Expanded` (avec stack de repli géométrique `Space Grotesk`, `system-ui`, `sans-serif`), graisse 600 et espacement des lettres équilibré.
- **Thème Visuel** : Dark mode épuré, fond noir profond (`#050505` / `#09090b`), surface `#111113`, bordures ultra-fines 1px (`#27272a`), contraste strict et lisibilité optimale.
- **Grille Géométrique** : Disposition en grille géométrique stricte, navigation par onglets d'étapes horizontales délimitées, typographie technique et badges d'état précis.
- **Langue** : Interface, messages statistiques, justifications mathématiques, notifications et rapports Excel 100% en **Français**.

---

## Fonctionnalités Clés

### 1. Ingestion de Données & Configuration d'Apprentissage
- **Prise en charge universelle** : Fichiers `.csv`, `.tsv`, `.xlsx`, et `.xls` avec détection automatique du séparateur.
- **Jeu de démonstration intégré** : Chargement en 1 clic d'un dataset réaliste d'attrition client (*Customer Churn*) comportant des valeurs manquantes, des valeurs aberrantes et des doublons réels.
- **Paradigme d'apprentissage** :
  - **Supervisé** : Sélection de la variable cible avec détection automatique de la tâche (Classification binaire/multiclasse ou Régression continue), analyse de l'équilibre des classes et vérification des valeurs manquantes.
  - **Non Supervisé** : Exploration des structures et groupements sans variable cible.
- **Inspecteur de matrice brute** : Visualisation en direct des 5 premières lignes avec types de données et indicateurs de valeurs nulles.

### 2. Statistiques Descriptives & Distributions Interactives
- **Statistiques descriptives Pandas `describe()` enrichies** :
  - Variables numériques : Nombre, Taux de valeurs manquantes, Moyenne, Écart-type, Variance, Min, Q1 (25%), Médiane (50%), Q3 (75%), Max, Skewness (asymétrie), Kurtosis (aplatissement).
  - Variables catégorielles : Nombre, Taux de valeurs manquantes, Cardinalité unique, Mode, Fréquence du mode, et top-5 des modalités.
- **Visualisations interactives** :
  - Histogrammes dynamiques Recharts avec nombre de classes personnalisable ($10, 15, 20, 30$).
  - Graphiques en barres horizontales pour la distribution des modalités discrètes.

### 3. Détection des Valeurs Manquantes & Imputation Justifiée
- Détection par variable du nombre et du pourcentage de cellules manquantes.
- **Recommandations algorithmiques avec justifications statistiques** :
  - **Médiane** : Recommandée automatiquement en cas de forte asymétrie ($|\text{skew}| > 1.0$) ou de valeurs aberrantes pour éviter le biais de la moyenne.
  - **Moyenne** : Recommandée pour les distributions symétriques sans valeurs aberrantes extrêmes pour préserver l'espérance d'échantillon.
  - **Mode** : Recommandé pour les entiers discrets ou modalités dominantes ($> 40\%$).
  - **Imputation KNN** : Imputation multivariée par les $k$ plus proches voisins préservant les relations de corrélation.
  - **Modalité "Inconnu"** : Recommandée pour les fortes proportions de manquants catégoriels ($> 25\%$) pour transformer le manque en signal informatif.
  - **Valeur Personnalisée** : Définition manuelle d'une valeur de remplacement.
  - **Suppression de lignes** : Élimination des enregistrements incomplets.
- **Sécurité et Confirmation** : Aucune transformation n'est appliquée sans validation explicite de l'utilisateur via la modal comparative Avant/Après.

### 4. Détection & Gestion des Doublons
- Identification des doublons sur l'ensemble des colonnes ou sur un sous-ensemble clé d'identifiants.
- Métriques en temps réel : nombre de doublons, taux d'occurrence et volume d'enregistrements redondants.
- Stratégies de résolution :
  - `first` : Conserver la première occurrence.
  - `last` : Conserver la dernière occurrence.
  - `none` : Supprimer tous les enregistrements impliqués.
  - Conserver tous les enregistrements.
- Comparaison avant/après du nombre d'enregistrements et prévisualisation des lignes supprimées.

### 5. Détection & Traitement des Valeurs Aberrantes (Outliers)
- Détection statistique au choix :
  - **Écart Interquartile (IQR / Tukey)** : Multiplicateurs configurables ($1.5\times, 2.0\times, 3.0\times$).
  - **Score Z Gaussien** : Seuils configurables ($2.5\sigma, 3.0\sigma, 3.5\sigma$).
- Visualisation du résumé à 5 nombres (Min, Q1, Médiane, Q3, Max) et bornes de coupure.
- Stratégies de traitement :
  - **Conserver** : Maintient la variance d'origine.
  - **Supprimer** : Filtre les enregistrements situés au-delà des bornes.
  - **Écrêtage (Winsorisation)** : Rapproche les valeurs extrêmes aux seuils minimal et maximal sans réduire la taille d'échantillon.
  - **Transformation Log (log1p)** : Compresse l'asymétrie droite sévère.
  - **Transformation Racine Carrée** : Stabilise les variances modérées.
  - **Transformation de Yeo-Johnson** : Optimisation de normalité par PowerTransformer de Scikit-learn.
- Prévisualisation des deltas statistiques (moyenne, écart-type, médiane, skewness, min, max).

### 6. Analyse Multivariée des Corrélations
- **Matrices de corrélation** : Coefficients de Pearson (linéaire) et de Spearman (monotone de rang).
- **Heatmap interactive** : Matrice à échelle de couleur avec info-bulles et sélection directe.
- **Top Corrélations** : Synthèse des paires les plus corrélées (positives et négatives) avec explication rédigée de la force et de la direction du lien.
- **Nuage de points bivarié interactif** :
  - Échantillonnage optimisé pour la fluidité d'affichage.
  - Droite de régression linéaire affine ($y = mx + b$).
  - Coefficient de corrélation $r$ et coefficient de détermination $R^2$.

### 7. Encodage des Variables Catégorielles
- Détection de la cardinalité de chaque variable textuelle ou catégorielle.
- Recommandations automatiques :
  - **Encodage One-Hot** : Pour faible cardinalité ($\le 10$ modalités), avec option `drop_first` pour éviter la multicolinéarité.
  - **Encodage Ordinal / Label** : Pour variables binaires ou ordonnées ($0$ à $K-1$).
  - **Encodage Fréquentiel** : Remplace la modalité par sa proportion empirique.
  - **Encodage Cible (Target Encoding)** : Pour apprentissage supervisé à forte cardinalité.
  - **Suppression de colonne** : Supprime les colonnes inutiles ou redondantes.

### 8. Historique d'Audit, Annuler/Rétablir & Exportations
- **Journal séquentiel d'audit** : Horodatage, type d'action, variables affectées, méthode choisie, paramètres et deltas dimensionnels.
- **Annuler (Undo) & Rétablir (Redo)** : Pile bidirectionnelle d'états permettant de remonter ou réappliquer n'importe quelle transformation ou de réinitialiser le dataset.
- **Export CSV nettoyé** : Téléchargement du jeu de données final prêt pour la modélisation.
- **Rapport d'Audit Excel Complet (.xlsx)** :
  - **Feuille Synthèse** : Dimensions initiales vs finales, configuration d'apprentissage, journal des étapes, audit des décisions et recommandations.
  - **Feuille dédiée par variable** :
    - Type de données initial et final.
    - Tableau comparatif des statistiques descriptives initiales vs finales avec deltas d'impact.
    - Qualité des données et anomalies détectées avec preuves statistiques chiffrées.
    - Recommandations algorithmiques et transformations effectivement appliquées.
    - Badges de statut visuels : **APPLIQUÉ**, **REJETÉ**, ou **EN ATTENTE**.

---

## Structure du Projet

```
Pre_traitement_auto/
├── backend/
│   ├── main.py                     # API FastAPI, routes & distribution des fichiers statiques
│   ├── session_manager.py          # Gestion de session, historique & piles undo/redo
│   ├── test_backend.py             # Suite complète de tests unitaires et d'intégration
│   ├── sample_datasets/
│   │   ├── customer_churn.csv      # Jeu de démonstration riche
│   │   └── generate_demo.py        # Générateur de données de démonstration
│   └── services/
│       ├── statistics_service.py   # describe(), distributions & analyses statistiques
│       ├── missing_service.py      # Détection, recommandations & imputations
│       ├── duplicate_service.py    # Détection & déduplication multi-stratégies
│       ├── outlier_service.py      # Détection IQR/Z-Score & 6 traitements d'outliers
│       ├── correlation_service.py  # Matrices Pearson/Spearman & ajustement linéaire
│       ├── encoding_service.py     # Encodage catégoriel & ingénierie des variables
│       └── report_service.py       # Génération du rapport Excel multi-feuilles OpenPyXL
├── frontend/
│   ├── package.json
│   ├── vite.config.js              # Configuration Vite & Tailwind CSS v4
│   ├── src/
│   │   ├── App.jsx                 # Coordinateur maître et navigation par onglets
│   │   ├── main.jsx
│   │   ├── index.css               # Typographie Noverion Sans & styles géométriques sombres
│   │   ├── services/
│   │   │   └── api.js              # Client Axios centralisé
│   │   └── components/
│   │       ├── Navbar.jsx          # Barre supérieure, Annuler/Rétablir, Exportations
│   │       ├── UploadSetupTab.jsx  # Ingestion, Démo, Objectif supervisé/non-supervisé
│   │       ├── OverviewDistributionsTab.jsx # Cartes KPI, describe() & graphiques
│   │       ├── MissingValuesTab.jsx# Audit des manquants & imputations avec justification
│   │       ├── DuplicatesTab.jsx   # Détection & suppression des doublons
│   │       ├── OutliersTab.jsx     # Boîtes à moustaches & traitements d'outliers
│   │       ├── CorrelationTab.jsx  # Heatmap, paires fortes & nuage de points
│   │       ├── EncodingTab.jsx     # Encodage catégoriel & recommandations
│   │       ├── HistoryExportTab.jsx# Historique séquentiel, export CSV & rapport Excel
│   │       └── BeforeAfterModal.jsx# Fenêtre modale comparative Avant/Après
│   └── dist/                       # Build de production prêt à l'emploi
├── requirements.txt            # Dépendances Python (FastAPI, Pandas, Scikit-learn, etc.)
├── run_app.py                      # Lanceur tout-en-un à commande unique
└── README.md
```

---

## Démarrage Rapide

### 1. Prérequis & Installation
- Python 3.9+ (Python 3.11 recommandé)
- Node.js 18+ et npm

Installez les dépendances Python du projet :
```bash
pip install -r requirements.txt
```

### 2. Lancement en une seule commande

Vous pouvez démarrer l'application complète (Backend FastAPI + Frontend React packagé) avec une commande unique :

```bash
python run_app.py
```

Ouvrez ensuite votre navigateur :
- **Interface Utilisateur Pre2Y** : [http://127.0.0.1:8000](http://127.0.0.1:8000)
- **Documentation Interactive de l'API (Swagger UI)** : [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)

### 3. Mode Développement (avec Rechargement à Chaud / HMR)

Pour exécuter le backend et le frontend séparément lors des phases de développement :

**Terminal 1 (Backend FastAPI) :**
```bash
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload
```

**Terminal 2 (Frontend React Vite) :**
```bash
cd frontend
npm run dev
```
Accédez à l'application de développement sur [http://localhost:5173](http://localhost:5173).

---

## Exécution des Tests Automatisés

Pour valider l'ensemble du pipeline (ingestion, calculs statistiques, imputations, déduplication, traitement des anomalies, corrélations, encodage, piles undo/redo, export CSV et génération du rapport Excel multi-feuilles) :

```bash
python backend/test_backend.py
```
