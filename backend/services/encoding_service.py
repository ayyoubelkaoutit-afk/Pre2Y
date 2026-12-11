import math
import unicodedata
from typing import Dict, List, Any, Optional, Tuple
import numpy as np
import pandas as pd
from services.semantic_type_detector import detect_all_columns, SEMANTIC_TYPES


ORDINAL_SEQUENCES = [
    # Low / Medium / High
    ["tres faible", "faible", "moyen", "eleve", "tres eleve"],
    ["tres faible", "faible", "moyen", "fort", "tres fort"],
    ["faible", "moyen", "eleve"],
    ["faible", "moyen", "fort"],
    ["faible", "moyen", "haut"],
    ["bas", "moyen", "haut"],
    ["low", "medium", "high"],
    ["very low", "low", "medium", "high", "very high"],
    # Beginner / Intermediate / Expert
    ["debutant", "intermediaire", "avance", "expert"],
    ["debutant", "intermediaire", "confirme", "expert"],
    ["debutant", "intermediaire", "expert"],
    ["beginner", "intermediate", "advanced", "expert"],
    # Small / Medium / Large
    ["petit", "moyen", "grand"],
    ["tres petit", "petit", "moyen", "grand", "tres grand"],
    ["small", "medium", "large"],
    ["xs", "s", "m", "l", "xl", "xxl"],
    # Yes / No
    ["non", "oui"],
    ["no", "yes"],
    ["faux", "vrai"],
    ["false", "true"],
    # Bad / Fair / Good / Excellent
    ["mauvais", "passable", "moyen", "bon", "tres bon", "excellent"],
    ["mauvais", "moyen", "bon", "excellent"],
    ["poor", "fair", "good", "very good", "excellent"],
    ["poor", "fair", "good", "excellent"],
]


def _normalize_str(val: Any) -> str:
    s = str(val).strip().lower()
    return "".join(
        c for c in unicodedata.normalize("NFD", s)
        if unicodedata.category(c) != "Mn"
    )


class EncodingService:
    @staticmethod
    def _detect_ordinal_mapping(series: pd.Series) -> Optional[Dict[str, int]]:
        """Détecte si une colonne qualitative possède un ordre naturel connu (FR ou EN)."""
        unique_vals = [v for v in series.dropna().unique()]
        if len(unique_vals) < 2 or len(unique_vals) > 12:
            return None

        norm_vals = {_normalize_str(v): v for v in unique_vals}
        norm_set = set(norm_vals.keys())

        for seq in ORDINAL_SEQUENCES:
            seq_norm = [_normalize_str(x) for x in seq]
            if norm_set.issubset(set(seq_norm)):
                order_dict = {}
                for v_orig in unique_vals:
                    nv = _normalize_str(v_orig)
                    order_dict[v_orig] = seq_norm.index(nv)
                sorted_by_rank = sorted(order_dict.items(), key=lambda x: x[1])
                return {k: i for i, (k, _) in enumerate(sorted_by_rank)}

        return None

    @staticmethod
    def _get_ordinal_mapping(series: pd.Series) -> Dict[str, int]:
        """Retourne le mapping ordinal naturel ou un fallback alphabétique ordonné."""
        detected = EncodingService._detect_ordinal_mapping(series)
        if detected is not None:
            return detected
        clean = [c for c in series.dropna().unique()]
        try:
            sorted_cats = sorted(clean)
        except TypeError:
            sorted_cats = sorted(clean, key=str)
        return {cat: idx for idx, cat in enumerate(sorted_cats)}

    @staticmethod
    def _apply_binary_encoding(s: pd.Series, prefix: str) -> pd.DataFrame:
        """
        Encode une variable catégorielle en colonnes binaires (base 2) avec préservation exacte de l'index.
        - Catégories non-nulles mappées aux entiers 1..N (0 réservé aux valeurs manquantes / inconnues).
        - Largeur binaire exacte : ceil(log2(N + 1)).
        - Extraction vectorisée par décalage de bits : ((codes >> bit) & 1).
        """
        raw_cats = [c for c in s.dropna().unique()]
        try:
            cats = sorted(raw_cats)
        except TypeError:
            cats = sorted(raw_cats, key=str)

        n_cats = len(cats)
        num_bits = max(1, int(np.ceil(np.log2(max(1, n_cats + 1)))))

        cat_to_id = {cat: i + 1 for i, cat in enumerate(cats)}
        codes_arr = s.map(cat_to_id).fillna(0).astype(int).to_numpy()

        bit_dict = {}
        for k in range(num_bits):
            col_name = f"{prefix}_bin_{k}"
            bit_dict[col_name] = ((codes_arr >> k) & 1).astype(int)

        return pd.DataFrame(bit_dict, index=s.index)

    @staticmethod
    def _apply_target_encoding(df: pd.DataFrame, feature: str, target_col: str, m: float = 10.0) -> pd.DataFrame:
        """Target Encoding lissé (Bayesian smoothing / m-estimate) préservant strictement l'index."""
        df_out = df.copy()
        if not target_col or target_col not in df.columns:
            return df_out

        y_raw = df[target_col]
        if pd.api.types.is_numeric_dtype(y_raw):
            y = y_raw.astype(float)
        else:
            classes = sorted([str(c) for c in y_raw.dropna().unique()])
            cls_map = {c: float(idx) for idx, c in enumerate(classes)}
            y = y_raw.astype(str).map(cls_map)

        valid_mask = df[feature].notna() & y.notna()
        if valid_mask.sum() == 0:
            return df_out

        global_mean = float(y[valid_mask].mean()) if not np.isnan(y[valid_mask].mean()) else 0.0

        stats = pd.DataFrame({
            "feat": df.loc[valid_mask, feature],
            "y": y[valid_mask]
        }, index=df.index[valid_mask])

        grouped = stats.groupby("feat")["y"].agg(["count", "mean"])
        smoothed_map = {}
        for cat, row in grouped.iterrows():
            n_c = row["count"]
            y_c = row["mean"]
            smoothed = (n_c * y_c + m * global_mean) / (n_c + m)
            smoothed_map[cat] = round(float(smoothed), 4)

        mapped = df[feature].map(smoothed_map)
        df_out[feature] = np.where(df[feature].isna(), np.nan, mapped.fillna(round(global_mean, 4)))
        df_out[feature] = df_out[feature].astype(float)
        df_out.index = df.index
        return df_out

    @staticmethod
    def recommend_encoding(
        series: pd.Series,
        col_name: str,
        total_rows: int,
        target_col: Optional[str] = None,
        is_supervised: bool = False,
        semantic_type: str = "",
    ) -> tuple:
        """Règles dynamiques de recommandation post-nettoyage."""
        unique_count = int(series.nunique(dropna=True))
        uniq_ratio = unique_count / total_rows if total_rows > 0 else 0.0

        # 1. Identifiant, constant (n_unique <= 1), ou uniqueness > 95% -> DROP
        if semantic_type == "Identifiant" or unique_count <= 1 or (uniq_ratio > 0.95 and total_rows > 10):
            return "drop_column", "Identifiant unique ou colonne constante — suppression recommandée pour éviter le surapprentissage ou les fuites de données."

        # 2. Modalités ordonnées naturelles détectées -> ORDINAL
        ord_mapping = EncodingService._detect_ordinal_mapping(series)
        if ord_mapping is not None or semantic_type == "Catégorielle ordinale":
            return "ordinal", "Modalités ordonnées détectées — l'encodage ordinal préserve la hiérarchie naturelle des données."

        # 3. Faible cardinalité (2 à 10 modalités sans ordre) -> ONE_HOT
        if 2 <= unique_count <= 10:
            return "one_hot", f"Faible cardinalité ({unique_count} modalités sans ordre) — l'encodage One-Hot génère des indicatrices orthogonales optimales."

        # 4. Forte cardinalité (> 10)
        # Si Supervised + variable cible valide active -> TARGET
        if is_supervised and target_col and target_col != col_name:
            return "target", f"Forte cardinalité ({unique_count} modalités) — l'encodage par la cible (Target Encoding lissé) exploite le signal prédictif sans explosion dimensionnelle."

        # Sinon si 10 < unique_count <= 100 -> BINARY
        if unique_count <= 100:
            return "binary", f"Cardinalité modérée ({unique_count} modalités) — l'encodage binaire réduit la dimensionnalité en log2(N) colonnes binaires."

        # Sinon (> 100) -> FREQUENCY
        return "frequency", f"Très forte cardinalité ({unique_count} modalités) — l'encodage par fréquence capture la prévalence statistique en 1 seule colonne."

    @staticmethod
    def inspect_categorical_features(
        df: pd.DataFrame,
        target_col: Optional[str] = None,
        semantic_overrides: Optional[Dict[str, str]] = None,
        task_type: Optional[str] = "supervised",
    ) -> List[Dict[str, Any]]:
        """
        Analyse les variables du DataFrame nettoyé et recommande les techniques d'encodage adaptées.
        Exclut strictement la Variable Cible et les colonnes numériques (0/1 ou continues).
        """
        cat_features = []
        sem_results = detect_all_columns(df, target_col=target_col, overrides=semantic_overrides)
        is_supervised = task_type == "supervised" and bool(target_col and target_col in df.columns)
        total_rows = len(df)

        for col in df.columns:
            # 1. Protection absolue : la variable cible ne doit JAMAIS apparaître dans les encodages
            if target_col and col == target_col:
                continue

            s = df[col]
            is_num = pd.api.types.is_numeric_dtype(s)
            unique_count = int(s.nunique(dropna=True))
            missing_count = int(s.isna().sum())
            sem = sem_results.get(col, {})
            sem_type = sem.get("semantic_type", "")

            # 2. Exclure temporelles, textuelles, multimédia, ou colonnes constantes
            if sem_type in ("Temporelle", "Textuelle", "Multimédia") or unique_count <= 1:
                continue

            # 3. Identifiant unique
            if sem_type == "Identifiant":
                cat_features.append({
                    "feature": col,
                    "dtype": str(s.dtype),
                    "unique_count": unique_count,
                    "missing_count": missing_count,
                    "is_numeric": is_num,
                    "is_target": False,
                    "is_identifier": True,
                    "semantic_type": sem_type,
                    "recommended_method": "drop_column",
                    "justification": "Identifiant unique — suppression recommandée pour éviter les fuites de données ou le surapprentissage.",
                    "available_methods": ["drop_column"],
                    "top_categories": [
                        {"category": str(k), "count": int(v)}
                        for k, v in s.value_counts(dropna=False).head(5).items()
                    ]
                })
                continue

            # 4. Protection numérique : les variables numériques (discret ou continu, ex. 0/1) ne doivent JAMAIS être encodées
            # sauf si l'utilisateur a expressément surchargé leur type sémantique en 'Catégorielle nominale' ou 'Catégorielle ordinale'
            is_override_categorical = sem_type in ("Catégorielle nominale", "Catégorielle ordinale")
            if (is_num and not is_override_categorical) or sem_type in ("Numérique continu", "Numérique discret"):
                continue

            # 5. Recommandation dynamique pour variable catégorielle authentique
            recommended, justification = EncodingService.recommend_encoding(
                series=s,
                col_name=col,
                total_rows=total_rows,
                target_col=target_col,
                is_supervised=is_supervised,
                semantic_type=sem_type,
            )

            available_methods = ["one_hot", "ordinal", "binary", "frequency", "target", "drop_column", "keep"]

            cat_features.append({
                "feature": col,
                "dtype": str(s.dtype),
                "unique_count": unique_count,
                "missing_count": missing_count,
                "is_numeric": is_num,
                "is_target": False,
                "is_identifier": False,
                "semantic_type": sem_type or ("Catégorielle nominale" if not is_num else "Numérique discret"),
                "recommended_method": recommended,
                "justification": justification,
                "available_methods": available_methods,
                "top_categories": [
                    {"category": str(k), "count": int(v)}
                    for k, v in s.value_counts(dropna=False).head(5).items()
                ]
            })

        return cat_features

    @staticmethod
    def preview_encoding(
        df: pd.DataFrame,
        feature: str,
        method: str,
        target_col: Optional[str] = None,
        drop_first: bool = False,
        semantic_overrides: Optional[Dict[str, str]] = None,
    ) -> Dict[str, Any]:
        """Aperçu des nouvelles colonnes et lignes transformées avant application."""
        if feature not in df.columns:
            return {"error": f"Variable '{feature}' introuvable dans le jeu de données"}

        # 1. Protection absolue : la variable cible ne peut pas être encodée directement
        if target_col and feature == target_col:
            return {"error": "Impossible d'encoder la variable cible directement."}

        # 2. Protection numérique : les colonnes numériques ne doivent pas être encodées
        sem_results = detect_all_columns(df, target_col=target_col, overrides=semantic_overrides)
        sem_type = sem_results.get(feature, {}).get("semantic_type", "")
        is_num = pd.api.types.is_numeric_dtype(df[feature])
        is_override_categorical = sem_type in ("Catégorielle nominale", "Catégorielle ordinale")
        if (is_num and not is_override_categorical) or sem_type in ("Numérique continu", "Numérique discret"):
            return {"error": f"Impossible d'encoder la variable '{feature}' : elle est de type {sem_type} (valeurs numériques)."}

        df_copy = df.copy()
        cols_before = list(df_copy.columns)
        new_cols_added = []
        method_norm = method.lower()

        if method_norm == "one_hot":
            # Ne JAMAIS convertir NaN en chaîne 'nan' -> dummy_na=False
            s = df_copy[feature]
            dummies = pd.get_dummies(s, prefix=feature, drop_first=drop_first, dummy_na=False, dtype=int)
            dummies.index = df_copy.index
            new_cols_added = list(dummies.columns)
            df_copy = pd.concat([df_copy.drop(columns=[feature]), dummies], axis=1)
        elif method_norm in ("ordinal", "label"):
            ord_map = EncodingService._get_ordinal_mapping(df_copy[feature])
            mapped = df_copy[feature].map(ord_map)
            df_copy[feature] = mapped.astype(float) if mapped.isna().any() else mapped.astype(int)
            df_copy[feature].index = df_copy.index
            new_cols_added = [feature]
        elif method_norm == "binary":
            bin_df = EncodingService._apply_binary_encoding(df_copy[feature], feature)
            new_cols_added = list(bin_df.columns)
            df_copy = pd.concat([df_copy.drop(columns=[feature]), bin_df], axis=1)
        elif method_norm == "frequency":
            freq_map = df_copy[feature].dropna().value_counts(normalize=True).to_dict()
            df_copy[feature] = df_copy[feature].map(freq_map).astype(float)
            df_copy[feature].index = df_copy.index
            new_cols_added = [feature]
        elif method_norm == "target":
            if not target_col or target_col not in df.columns:
                return {"error": "Variable cible requise pour l'encodage par la cible"}
            df_copy = EncodingService._apply_target_encoding(df_copy, feature, target_col)
            new_cols_added = [feature]
        elif method_norm in ("drop_column", "drop"):
            df_copy = df_copy.drop(columns=[feature])
            new_cols_added = []
        elif method_norm == "keep":
            new_cols_added = [feature]

        cols_after = list(df_copy.columns)
        sample_before = df[[feature]].head(8).replace({np.nan: None}).to_dict(orient="records")
        preview_cols = new_cols_added if new_cols_added else [c for c in cols_after[:5]]
        sample_after = df_copy[preview_cols].head(8).replace({np.nan: None}).to_dict(orient="records")

        return {
            "feature": feature,
            "method": method,
            "columns_before_count": len(cols_before),
            "columns_after_count": len(cols_after),
            "new_columns_added": new_cols_added,
            "sample_before": sample_before,
            "sample_after": sample_after
        }

    @staticmethod
    def apply_encoding(
        df: pd.DataFrame,
        feature: str,
        method: str,
        target_col: Optional[str] = None,
        drop_first: bool = False,
        semantic_overrides: Optional[Dict[str, str]] = None,
    ) -> Tuple[pd.DataFrame, str]:
        """Applique l'encodage catégoriel et retourne le DataFrame transformé avec garantie d'alignement d'index."""
        if feature not in df.columns:
            return df, f"Erreur : variable '{feature}' introuvable dans le jeu de données"

        # 1. Protection absolue : la variable cible ne peut pas être encodée directement
        if target_col and feature == target_col:
            return df, "Impossible d'encoder la variable cible directement."

        # 2. Protection numérique : les colonnes numériques ne doivent pas être encodées
        sem_results = detect_all_columns(df, target_col=target_col, overrides=semantic_overrides)
        sem_type = sem_results.get(feature, {}).get("semantic_type", "")
        is_num = pd.api.types.is_numeric_dtype(df[feature])
        is_override_categorical = sem_type in ("Catégorielle nominale", "Catégorielle ordinale")
        if (is_num and not is_override_categorical) or sem_type in ("Numérique continu", "Numérique discret"):
            return df, f"Impossible d'encoder la variable '{feature}' : elle est de type {sem_type} (valeurs numériques)."

        df_out = df.copy()
        method_norm = method.lower()

        if method_norm == "one_hot":
            # Ne JAMAIS convertir NaN en chaîne 'nan' -> dummy_na=False
            s = df_out[feature]
            dummies = pd.get_dummies(s, prefix=feature, drop_first=drop_first, dummy_na=False, dtype=int)
            dummies.index = df_out.index
            cols_generated = list(dummies.columns)
            df_out = pd.concat([df_out.drop(columns=[feature]), dummies], axis=1)
            desc = f"Encodage One-Hot de '{feature}' en {len(cols_generated)} colonnes binaires ({', '.join(cols_generated[:3])}...)"
        elif method_norm in ("ordinal", "label"):
            ord_map = EncodingService._get_ordinal_mapping(df_out[feature])
            mapped = df_out[feature].map(ord_map)
            df_out[feature] = mapped.astype(float) if mapped.isna().any() else mapped.astype(int)
            df_out[feature].index = df_out.index
            desc = f"Encodage Ordinal de '{feature}' préservant l'ordre naturel des modalités (0 à {len(ord_map)-1})"
        elif method_norm == "binary":
            bin_df = EncodingService._apply_binary_encoding(df_out[feature], feature)
            bin_cols = list(bin_df.columns)
            df_out = pd.concat([df_out.drop(columns=[feature]), bin_df], axis=1)
            desc = f"Encodage Binaire de '{feature}' en {len(bin_cols)} colonnes binaires (log2)"
        elif method_norm == "frequency":
            freq_map = df_out[feature].dropna().value_counts(normalize=True).to_dict()
            df_out[feature] = df_out[feature].map(freq_map).astype(float)
            df_out[feature].index = df_out.index
            desc = f"Encodage par fréquence de '{feature}' basé sur les proportions empiriques relatives"
        elif method_norm == "target":
            if not target_col or target_col not in df.columns:
                return df, "Variable cible requise pour l'encodage par la cible"
            df_out = EncodingService._apply_target_encoding(df_out, feature, target_col)
            desc = f"Encodage par la cible (Target Encoding lissé m=10) de '{feature}' projeté sur '{target_col}'"
        elif method_norm in ("drop_column", "drop"):
            df_out = df_out.drop(columns=[feature])
            desc = f"Suppression de la colonne '{feature}' du jeu de données"
        elif method_norm == "keep":
            desc = f"Conservation sans encodage de la variable '{feature}'"
        else:
            desc = f"Méthode d'encodage inconnue : {method}"

        return df_out, desc
