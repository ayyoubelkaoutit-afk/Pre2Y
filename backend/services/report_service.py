import io
import os
from datetime import datetime
from typing import Dict, Any, List, Optional
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
import pandas as pd

from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, KeepTogether
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.pdfgen import canvas


class NumberedCanvas(canvas.Canvas):
    """Canvas à deux passes pour ajouter automatiquement les numéros de page et en-têtes récurrents."""
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._saved_page_states = []

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        num_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self.draw_page_decorations(num_pages)
            super().showPage()
        super().save()

    def draw_page_decorations(self, page_count):
        self.saveState()
        # Top running header (pages > 1)
        if self._pageNumber > 1:
            self.setFont("Helvetica-Bold", 8)
            self.setFillColor(colors.HexColor("#0A2472"))
            self.drawString(36, 810, "Pre2Y")
            self.setFont("Helvetica", 8)
            self.setFillColor(colors.HexColor("#64748B"))
            self.drawString(64, 810, "•   Rapport d'Audit & Prétraitement Automatisé")
            self.setStrokeColor(colors.HexColor("#CBD5E1"))
            self.setLineWidth(0.5)
            self.line(36, 804, 559, 804)

        # Bottom footer (all pages)
        self.setStrokeColor(colors.HexColor("#CBD5E1"))
        self.setLineWidth(0.5)
        self.line(36, 36, 559, 36)
        self.setFont("Helvetica", 8)
        self.setFillColor(colors.HexColor("#64748B"))
        self.drawString(36, 24, "Pre2Y — Système Intelligent de Prétraitement des Données")
        self.drawRightString(559, 24, f"Page {self._pageNumber} sur {page_count}")
        self.restoreState()


class ReportService:
    @staticmethod
    def _collect_audit_report_payload(session) -> Dict[str, Any]:
        """Collecte et unifie les métriques, schémas, recommandations et historique pour l'export Excel & PDF."""
        original_df = session.original_df if session.original_df is not None else pd.DataFrame()
        current_df = session.current_df if session.current_df is not None else pd.DataFrame()

        # Semantic types map
        semantic_map: Dict[str, str] = {}
        if current_df is not None and len(current_df) > 0:
            try:
                from services.semantic_type_detector import detect_all_columns
                detected = detect_all_columns(current_df, target_col=session.target_column, overrides=session.semantic_overrides)
                for c, info in detected.items():
                    semantic_map[c] = info.get("semantic_type", "Catégorielle nominale")
            except Exception:
                pass

        # Check any dropped or original columns
        all_feature_names = list(session.initial_column_stats.keys()) if session.initial_column_stats else list(original_df.columns)
        for c in all_feature_names:
            if c not in semantic_map:
                semantic_map[c] = session.semantic_overrides.get(c, "Catégorielle nominale")

        init_missing_total = sum(v.get("missing_count", 0) for v in session.initial_column_stats.values()) if session.initial_column_stats else 0
        final_missing_total = int(current_df.isna().sum().sum()) if current_df is not None and len(current_df) > 0 else 0
        missing_reduction = max(0, init_missing_total - final_missing_total)
        missing_reduction_pct = round(float(missing_reduction / init_missing_total * 100), 1) if init_missing_total > 0 else 100.0

        task_fr = "Supervisé" if session.task_type == "supervised" else "Non supervisé"
        target_display = session.target_column if session.target_column else "Aucune (Non supervisé / Non définie)"

        # Specifications
        specs = {
            "dataset_name": session.filename or "Fichier importé",
            "initial_rows": session.initial_shape[0] if session.initial_shape else len(original_df),
            "initial_cols": session.initial_shape[1] if session.initial_shape else len(original_df.columns),
            "final_rows": len(current_df),
            "final_cols": len(current_df.columns),
            "task_type": session.task_type,
            "task_type_fr": task_fr,
            "target_column": target_display,
            "initial_missing": init_missing_total,
            "final_missing": final_missing_total,
            "missing_reduction": missing_reduction,
            "missing_reduction_pct": missing_reduction_pct,
            "total_transformations": len(session.history),
            "generated_at": datetime.now().strftime("%d/%m/%Y à %H:%M:%S"),
        }

        # History items
        history_items = []
        for step in (session.history or []):
            feat_val = step.get("feature", "Ensemble")
            feat_str = ", ".join(feat_val) if isinstance(feat_val, list) else str(feat_val)
            sb = step.get("stats_before", {})
            sa = step.get("stats_after", {})
            rows_chg = f"{sb.get('rows', '-')} -> {sa.get('rows', '-')}"
            cols_chg = f"{sb.get('cols', '-')} -> {sa.get('cols', '-')}"
            history_items.append({
                "step_id": str(step.get("step_id", "")),
                "timestamp": str(step.get("timestamp", "")),
                "action": str(step.get("action", "")),
                "feature": feat_str,
                "method": str(step.get("method", "")),
                "description": str(step.get("description", "")),
                "rows_change": rows_chg,
                "cols_change": cols_chg,
            })

        # Recommendations items
        recommendations_items = []
        for key, rec in (session.recommendations or {}).items():
            status = rec.get("status", "pending")
            status_lbl = "APPLIQUÉ" if status == "applied" else "REJETÉ" if status == "rejected" else "EN ATTENTE"
            cat_raw = rec.get("category", "")
            cat_fr = "Valeurs manquantes" if cat_raw == "missing" else "Valeurs aberrantes" if cat_raw == "outlier" else "Encodage"
            recommendations_items.append({
                "feature": str(rec.get("feature", "")),
                "category": cat_fr,
                "recommended_method": str(rec.get("recommended_method", "")),
                "justification": str(rec.get("justification", "")),
                "status": status,
                "status_label": status_lbl,
                "applied_method": str(rec.get("applied_method") or "-")
            })

        # Column summaries
        columns_summary = []
        for feat in all_feature_names:
            init_stat = session.initial_column_stats.get(feat, {})
            is_present = feat in current_df.columns
            is_numeric = init_stat.get("is_numeric", False)
            sem_type = semantic_map.get(feat, "Catégorielle nominale")
            curr_dtype = str(current_df[feat].dtype) if is_present else "Supprimée"

            init_missing = init_stat.get("missing_count", 0)
            init_missing_pct = init_stat.get("missing_pct", 0.0)
            final_missing = int(current_df[feat].isna().sum()) if is_present else None
            final_missing_pct = round(float(final_missing / len(current_df) * 100), 2) if is_present and len(current_df) > 0 else None

            # Stats summary string
            if is_numeric and is_present and pd.api.types.is_numeric_dtype(current_df[feat]):
                s_final = current_df[feat].dropna()
                mean_val = f"{float(s_final.mean()):.2f}" if len(s_final) > 0 else "-"
                std_val = f"{float(s_final.std()):.2f}" if len(s_final) > 1 else "-"
                stat_desc = f"Moy: {mean_val} | Éc-type: {std_val}"
            elif is_present:
                s_final = current_df[feat]
                uniq = int(s_final.nunique(dropna=True))
                stat_desc = f"Card: {uniq} val. uniques"
            else:
                stat_desc = "Supprimée du dataset"

            columns_summary.append({
                "name": feat,
                "semantic_type": sem_type,
                "initial_dtype": str(init_stat.get("dtype", "Inconnu")),
                "final_dtype": curr_dtype,
                "is_numeric": is_numeric,
                "is_present": is_present,
                "is_target": feat == session.target_column,
                "initial_missing": init_missing,
                "initial_missing_pct": init_missing_pct,
                "final_missing": final_missing,
                "final_missing_pct": final_missing_pct,
                "stat_desc": stat_desc,
                "init_stat": init_stat
            })

        return {
            "specs": specs,
            "history": history_items,
            "recommendations": recommendations_items,
            "columns": columns_summary,
            "original_df": original_df,
            "current_df": current_df
        }

    @staticmethod
    def _get_pdf_styles() -> Dict[str, ParagraphStyle]:
        """Styles ReportLab typographiques alignés avec l'identité Pre2Y."""
        base = getSampleStyleSheet()

        title_style = ParagraphStyle(
            'Pre2YDocTitle',
            parent=base['Heading1'],
            fontName='Helvetica-Bold',
            fontSize=16,
            leading=20,
            textColor=colors.HexColor('#0A2472'),
            spaceAfter=3
        )

        subtitle_style = ParagraphStyle(
            'Pre2YDocSubtitle',
            parent=base['Normal'],
            fontName='Helvetica',
            fontSize=8.5,
            leading=12,
            textColor=colors.HexColor('#475569'),
            spaceAfter=10
        )

        section_heading = ParagraphStyle(
            'Pre2YSectionHeading',
            parent=base['Heading2'],
            fontName='Helvetica-Bold',
            fontSize=10.5,
            leading=14,
            textColor=colors.HexColor('#0A2472'),
            spaceBefore=10,
            spaceAfter=5,
            keepWithNext=True
        )

        cell_body = ParagraphStyle(
            'Pre2YCellBody',
            parent=base['Normal'],
            fontName='Helvetica',
            fontSize=7.5,
            leading=10,
            textColor=colors.HexColor('#0F172A')
        )

        cell_body_center = ParagraphStyle(
            'Pre2YCellBodyCenter',
            parent=cell_body,
            alignment=1
        )

        cell_header = ParagraphStyle(
            'Pre2YCellHeader',
            parent=base['Normal'],
            fontName='Helvetica-Bold',
            fontSize=7.5,
            leading=10,
            textColor=colors.white,
            alignment=0
        )

        cell_header_center = ParagraphStyle(
            'Pre2YCellHeaderCenter',
            parent=cell_header,
            alignment=1
        )

        badge_applied = ParagraphStyle(
            'Pre2YBadgeApplied',
            parent=cell_body,
            fontName='Helvetica-Bold',
            fontSize=7,
            leading=9,
            textColor=colors.HexColor('#065F46'),
            alignment=1
        )

        badge_rejected = ParagraphStyle(
            'Pre2YBadgeRejected',
            parent=cell_body,
            fontName='Helvetica-Bold',
            fontSize=7,
            leading=9,
            textColor=colors.HexColor('#991B1B'),
            alignment=1
        )

        badge_pending = ParagraphStyle(
            'Pre2YBadgePending',
            parent=cell_body,
            fontName='Helvetica-Bold',
            fontSize=7,
            leading=9,
            textColor=colors.HexColor('#92400E'),
            alignment=1
        )

        return {
            'title': title_style,
            'subtitle': subtitle_style,
            'section': section_heading,
            'body': cell_body,
            'body_center': cell_body_center,
            'header': cell_header,
            'header_center': cell_header_center,
            'applied': badge_applied,
            'rejected': badge_rejected,
            'pending': badge_pending
        }

    @staticmethod
    def generate_pdf_report(session) -> io.BytesIO:
        """Génère un rapport d'audit PDF complet et professionnel avec ReportLab."""
        payload = ReportService._collect_audit_report_payload(session)
        specs = payload["specs"]
        history = payload["history"]
        recommendations = payload["recommendations"]
        columns = payload["columns"]

        buffer = io.BytesIO()
        doc = SimpleDocTemplate(
            buffer,
            pagesize=A4,
            leftMargin=36,
            rightMargin=36,
            topMargin=44,
            bottomMargin=44
        )

        styles = ReportService._get_pdf_styles()
        story: List[Any] = []

        # ========================================================
        # EN-TÊTE DU DOCUMENT
        # ========================================================
        story.append(Paragraph("Pre2Y • RAPPORT D'AUDIT DU PRÉTRAITEMENT", styles['title']))
        story.append(Paragraph(
            f"Généré le <b>{specs['generated_at']}</b> &nbsp;|&nbsp; "
            f"Fichier source : <b>{specs['dataset_name']}</b> &nbsp;|&nbsp; "
            f"Mode ML : <b>{specs['task_type_fr']}</b>",
            styles['subtitle']
        ))
        story.append(Spacer(1, 4))

        # ========================================================
        # 1. SPÉCIFICATIONS DU JEU DE DONNÉES & MÉTRIQUES CLÉS
        # ========================================================
        story.append(Paragraph("1. Spécifications du Jeu de Données & Métriques Clés", styles['section']))

        specs_rows = [
            [
                Paragraph("<b>Nom du dataset</b>", styles['body']),
                Paragraph(str(specs['dataset_name']), styles['body']),
                Paragraph("<b>Type d'apprentissage</b>", styles['body']),
                Paragraph(str(specs['task_type_fr']), styles['body'])
            ],
            [
                Paragraph("<b>Dimensions initiales</b>", styles['body']),
                Paragraph(f"{specs['initial_rows']} lignes × {specs['initial_cols']} colonnes", styles['body']),
                Paragraph("<b>Variable cible</b>", styles['body']),
                Paragraph(str(specs['target_column']), styles['body'])
            ],
            [
                Paragraph("<b>Dimensions traitées</b>", styles['body']),
                Paragraph(f"{specs['final_rows']} lignes × {specs['final_cols']} colonnes", styles['body']),
                Paragraph("<b>Transformations appliquées</b>", styles['body']),
                Paragraph(str(specs['total_transformations']), styles['body'])
            ],
            [
                Paragraph("<b>Cellules manquantes</b>", styles['body']),
                Paragraph(f"{specs['initial_missing']} → {specs['final_missing']} (réduction {specs['missing_reduction_pct']}%)", styles['body']),
                Paragraph("<b>Statut d'intégrité</b>", styles['body']),
                Paragraph("100% complet" if specs['final_missing'] == 0 else f"{specs['final_missing']} manquants restants", styles['body'])
            ]
        ]
        t_specs = Table(specs_rows, colWidths=[115, 145, 125, 138])
        t_specs.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (0, -1), colors.HexColor('#F8FAFC')),
            ('BACKGROUND', (2, 0), (2, -1), colors.HexColor('#F8FAFC')),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#CBD5E1')),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('TOPPADDING', (0, 0), (-1, -1), 4),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
            ('LEFTPADDING', (0, 0), (-1, -1), 6),
            ('RIGHTPADDING', (0, 0), (-1, -1), 6),
        ]))
        story.append(t_specs)
        story.append(Spacer(1, 10))

        # ========================================================
        # 2. SCHÉMA SÉMANTIQUE & STATISTIQUES DESCRIPTIVES
        # ========================================================
        story.append(Paragraph("2. Schéma Sémantique des Variables & Statistiques Descriptives", styles['section']))

        schema_headers = [
            Paragraph("<b>Variable</b>", styles['header']),
            Paragraph("<b>Type Sémantique</b>", styles['header']),
            Paragraph("<b>Dtype (Init → Fin)</b>", styles['header']),
            Paragraph("<b>Manquants (%)</b>", styles['header_center']),
            Paragraph("<b>Statistiques / Résumé</b>", styles['header'])
        ]
        schema_data = [schema_headers]
        table_styles_schema = [
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#0A2472')),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#CBD5E1')),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('TOPPADDING', (0, 0), (-1, -1), 3.5),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 3.5),
            ('LEFTPADDING', (0, 0), (-1, -1), 5),
            ('RIGHTPADDING', (0, 0), (-1, -1), 5),
        ]

        for i, col in enumerate(columns, 1):
            bg = colors.HexColor('#F8FAFC') if i % 2 == 0 else colors.white
            table_styles_schema.append(('BACKGROUND', (0, i), (-1, i), bg))

            var_name = col['name']
            if col['is_target']:
                var_name += " [Cible]"

            miss_str = f"{col['initial_missing_pct']}% → {col['final_missing_pct'] if col['final_missing_pct'] is not None else '-'}%"

            schema_data.append([
                Paragraph(f"<b>{var_name}</b>", styles['body']),
                Paragraph(col['semantic_type'], styles['body']),
                Paragraph(f"{col['initial_dtype']} → {col['final_dtype']}", styles['body']),
                Paragraph(miss_str, styles['body_center']),
                Paragraph(col['stat_desc'], styles['body'])
            ])

        t_schema = Table(schema_data, colWidths=[105, 95, 80, 85, 158])
        t_schema.setStyle(TableStyle(table_styles_schema))
        story.append(t_schema)
        story.append(Spacer(1, 10))

        # ========================================================
        # 3. JOURNAL SÉQUENTIEL D'AUDIT DES TRANSFORMATIONS
        # ========================================================
        story.append(Paragraph("3. Journal Séquentiel d'Audit des Transformations", styles['section']))

        hist_headers = [
            Paragraph("<b>#</b>", styles['header_center']),
            Paragraph("<b>Horodatage</b>", styles['header']),
            Paragraph("<b>Action</b>", styles['header']),
            Paragraph("<b>Variable(s)</b>", styles['header']),
            Paragraph("<b>Méthode</b>", styles['header']),
            Paragraph("<b>Impact Dim.</b>", styles['header_center']),
            Paragraph("<b>Description</b>", styles['header'])
        ]
        hist_data = [hist_headers]
        table_styles_hist = [
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#0A2472')),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#CBD5E1')),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('TOPPADDING', (0, 0), (-1, -1), 3.5),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 3.5),
            ('LEFTPADDING', (0, 0), (-1, -1), 4),
            ('RIGHTPADDING', (0, 0), (-1, -1), 4),
        ]

        if history:
            for i, h in enumerate(history, 1):
                bg = colors.HexColor('#F8FAFC') if i % 2 == 0 else colors.white
                table_styles_hist.append(('BACKGROUND', (0, i), (-1, i), bg))
                hist_data.append([
                    Paragraph(str(h['step_id']), styles['body_center']),
                    Paragraph(h['timestamp'], styles['body']),
                    Paragraph(h['action'], styles['body']),
                    Paragraph(h['feature'], styles['body']),
                    Paragraph(h['method'], styles['body']),
                    Paragraph(h['rows_change'], styles['body_center']),
                    Paragraph(h['description'], styles['body'])
                ])
        else:
            hist_data.append([
                Paragraph("Aucune transformation enregistrée pour cette session.", styles['body_center']),
                "", "", "", "", "", ""
            ])
            table_styles_hist.append(('SPAN', (0, 1), (-1, 1)))
            table_styles_hist.append(('BACKGROUND', (0, 1), (-1, 1), colors.white))

        t_hist = Table(hist_data, colWidths=[28, 62, 65, 85, 75, 78, 130])
        t_hist.setStyle(TableStyle(table_styles_hist))
        story.append(t_hist)
        story.append(Spacer(1, 10))

        # ========================================================
        # 4. RECOMMANDATIONS ALGORITHMIQUES & DÉCISIONS
        # ========================================================
        story.append(Paragraph("4. Recommandations Algorithmiques & Décisions Utilisateur", styles['section']))

        recom_headers = [
            Paragraph("<b>Variable</b>", styles['header']),
            Paragraph("<b>Catégorie</b>", styles['header']),
            Paragraph("<b>Méthode Recommandée</b>", styles['header']),
            Paragraph("<b>Justification Statistique</b>", styles['header']),
            Paragraph("<b>Statut</b>", styles['header_center']),
            Paragraph("<b>Méthode Appliquée</b>", styles['header'])
        ]
        recom_data = [recom_headers]
        table_styles_recom = [
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#001F54')),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#CBD5E1')),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('TOPPADDING', (0, 0), (-1, -1), 3.5),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 3.5),
            ('LEFTPADDING', (0, 0), (-1, -1), 4),
            ('RIGHTPADDING', (0, 0), (-1, -1), 4),
        ]

        if recommendations:
            for i, r in enumerate(recommendations, 1):
                bg = colors.HexColor('#F8FAFC') if i % 2 == 0 else colors.white
                table_styles_recom.append(('BACKGROUND', (0, i), (-1, i), bg))

                st = r['status']
                if st == 'applied':
                    badge_style = styles['applied']
                    badge_bg = colors.HexColor('#DCFCE7')
                elif st == 'rejected':
                    badge_style = styles['rejected']
                    badge_bg = colors.HexColor('#FEE2E2')
                else:
                    badge_style = styles['pending']
                    badge_bg = colors.HexColor('#FEF3C7')

                table_styles_recom.append(('BACKGROUND', (4, i), (4, i), badge_bg))

                recom_data.append([
                    Paragraph(r['feature'], styles['body']),
                    Paragraph(r['category'], styles['body']),
                    Paragraph(r['recommended_method'], styles['body']),
                    Paragraph(r['justification'], styles['body']),
                    Paragraph(r['status_label'], badge_style),
                    Paragraph(r['applied_method'], styles['body'])
                ])
        else:
            recom_data.append([
                Paragraph("Aucune recommandation algorithmique enregistrée.", styles['body_center']),
                "", "", "", "", ""
            ])
            table_styles_recom.append(('SPAN', (0, 1), (-1, 1)))
            table_styles_recom.append(('BACKGROUND', (0, 1), (-1, 1), colors.white))

        t_recom = Table(recom_data, colWidths=[85, 75, 95, 145, 55, 68])
        t_recom.setStyle(TableStyle(table_styles_recom))
        story.append(t_recom)

        doc.build(story, canvasmaker=NumberedCanvas)
        buffer.seek(0)
        return buffer

    @staticmethod
    def generate_excel_report(session) -> io.BytesIO:
        """Génère un rapport Excel multi-feuilles avec feuille de Synthèse et feuilles dédiées par variable."""
        payload = ReportService._collect_audit_report_payload(session)
        specs = payload["specs"]
        history_items = payload["history"]
        recommendations_items = payload["recommendations"]

        wb = openpyxl.Workbook()
        wb.remove(wb.active)

        title_font = Font(name="Calibri", size=16, bold=True, color="1E3A8A")
        subtitle_font = Font(name="Calibri", size=11, italic=True, color="475569")
        section_font = Font(name="Calibri", size=13, bold=True, color="1E293B")
        header_font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
        bold_font = Font(name="Calibri", size=11, bold=True, color="0F172A")
        regular_font = Font(name="Calibri", size=11, color="334155")

        header_fill = PatternFill(start_color="1E3A8A", end_color="1E3A8A", fill_type="solid")
        sub_header_fill = PatternFill(start_color="3B82F6", end_color="3B82F6", fill_type="solid")
        zebra_fill = PatternFill(start_color="F8FAFC", end_color="F8FAFC", fill_type="solid")
        applied_fill = PatternFill(start_color="DCFCE7", end_color="DCFCE7", fill_type="solid")
        rejected_fill = PatternFill(start_color="FEE2E2", end_color="FEE2E2", fill_type="solid")
        pending_fill = PatternFill(start_color="FEF3C7", end_color="FEF3C7", fill_type="solid")

        thin_border = Border(
            left=Side(style="thin", color="CBD5E1"),
            right=Side(style="thin", color="CBD5E1"),
            top=Side(style="thin", color="CBD5E1"),
            bottom=Side(style="thin", color="CBD5E1")
        )
        thick_bottom_border = Border(
            left=Side(style="thin", color="CBD5E1"),
            right=Side(style="thin", color="CBD5E1"),
            top=Side(style="thin", color="CBD5E1"),
            bottom=Side(style="medium", color="1E3A8A")
        )

        align_center = Alignment(horizontal="center", vertical="center", wrap_text=True)
        align_left = Alignment(horizontal="left", vertical="center", wrap_text=True)
        align_right = Alignment(horizontal="right", vertical="center")

        original_df = session.original_df if session.original_df is not None else pd.DataFrame()
        current_df = session.current_df if session.current_df is not None else pd.DataFrame()

        # ==========================================
        # FEUILLE 1 : SYNTHÈSE GÉNÉRALE
        # ==========================================
        ws_summary = wb.create_sheet(title="Synthese")
        ws_summary.views.sheetView[0].showGridLines = True

        ws_summary["A1"] = "Pre2Y - Rapport d'Audit & Prétraitement Automatisé des Données"
        ws_summary["A1"].font = title_font
        ws_summary["A2"] = f"Généré le {specs['generated_at']} | Fichier source : {specs['dataset_name']}"
        ws_summary["A2"].font = subtitle_font

        # Section 1 : Spécifications
        ws_summary["A4"] = "1. Spécifications du Jeu de Données & Configuration Machine Learning"
        ws_summary["A4"].font = section_font

        spec_data = [
            ("Nom du jeu de données", specs["dataset_name"]),
            ("Dimensions initiales", f"{specs['initial_rows']} lignes × {specs['initial_cols']} colonnes"),
            ("Dimensions nettoyées", f"{specs['final_rows']} lignes × {specs['final_cols']} colonnes"),
            ("Type d'apprentissage", specs["task_type_fr"]),
            ("Variable cible", specs["target_column"]),
            ("Cellules manquantes initiales", specs["initial_missing"]),
            ("Cellules manquantes finales", specs["final_missing"]),
            ("Total des transformations appliquées", specs["total_transformations"])
        ]

        row_idx = 5
        for label, val in spec_data:
            ws_summary.cell(row=row_idx, column=1, value=label).font = bold_font
            ws_summary.cell(row=row_idx, column=1).border = thin_border
            ws_summary.cell(row=row_idx, column=1).fill = zebra_fill
            ws_summary.cell(row=row_idx, column=2, value=str(val)).font = regular_font
            ws_summary.cell(row=row_idx, column=2).border = thin_border
            row_idx += 1

        # Section 2 : Journal d'audit
        row_idx += 2
        ws_summary.cell(row=row_idx, column=1, value="2. Journal Séquentiel d'Audit des Transformations").font = section_font
        row_idx += 1

        headers_hist = ["Étape", "Horodatage", "Action", "Variable(s) Affectée(s)", "Méthode", "Description de l'impact", "Lignes (Avant -> Après)", "Colonnes (Avant -> Après)"]
        for col_i, h in enumerate(headers_hist, 1):
            cell = ws_summary.cell(row=row_idx, column=col_i, value=h)
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = align_center
            cell.border = thick_bottom_border

        row_idx += 1
        if history_items:
            for step in history_items:
                vals = [
                    step.get("step_id", ""),
                    step.get("timestamp", ""),
                    step.get("action", ""),
                    step.get("feature", ""),
                    step.get("method", ""),
                    step.get("description", ""),
                    step.get("rows_change", ""),
                    step.get("cols_change", "")
                ]
                for col_i, val in enumerate(vals, 1):
                    cell = ws_summary.cell(row=row_idx, column=col_i, value=str(val))
                    cell.font = regular_font
                    cell.border = thin_border
                    if col_i in (1, 2, 7, 8):
                        cell.alignment = align_center
                    else:
                        cell.alignment = align_left
                row_idx += 1
        else:
            ws_summary.merge_cells(start_row=row_idx, start_column=1, end_row=row_idx, end_column=len(headers_hist))
            empty_cell = ws_summary.cell(row=row_idx, column=1, value="Aucune transformation n'a été enregistrée pour cette session.")
            empty_cell.font = regular_font
            empty_cell.alignment = align_center
            row_idx += 1

        # Section 3 : Recommandations & Décisions
        row_idx += 2
        ws_summary.cell(row=row_idx, column=1, value="3. Recommandations Algorithmiques & Décisions Utilisateur").font = section_font
        row_idx += 1

        headers_recom = ["Variable", "Catégorie", "Méthode Recommandée", "Justification Statistique", "Statut Décision", "Méthode Appliquée"]
        for col_i, h in enumerate(headers_recom, 1):
            cell = ws_summary.cell(row=row_idx, column=col_i, value=h)
            cell.font = header_font
            cell.fill = sub_header_fill
            cell.alignment = align_center
            cell.border = thick_bottom_border

        row_idx += 1
        if recommendations_items:
            for rec in recommendations_items:
                status = rec.get("status", "pending")
                status_lbl = rec.get("status_label", "EN ATTENTE")
                cat_fr = rec.get("category", "")

                vals = [
                    rec.get("feature", ""),
                    cat_fr,
                    rec.get("recommended_method", ""),
                    rec.get("justification", ""),
                    status_lbl,
                    rec.get("applied_method") or "-"
                ]
                for col_i, val in enumerate(vals, 1):
                    cell = ws_summary.cell(row=row_idx, column=col_i, value=str(val))
                    cell.font = regular_font
                    cell.border = thin_border
                    if col_i == 5:
                        cell.alignment = align_center
                        if status == "applied":
                            cell.fill = applied_fill
                            cell.font = Font(name="Calibri", size=10, bold=True, color="166534")
                        elif status == "rejected":
                            cell.fill = rejected_fill
                            cell.font = Font(name="Calibri", size=10, bold=True, color="991B1B")
                        else:
                            cell.fill = pending_fill
                            cell.font = Font(name="Calibri", size=10, bold=True, color="92400E")
                    elif col_i in (1, 2, 3, 6):
                        cell.alignment = align_left
                    else:
                        cell.alignment = align_left
                row_idx += 1
        else:
            ws_summary.merge_cells(start_row=row_idx, start_column=1, end_row=row_idx, end_column=len(headers_recom))
            empty_cell = ws_summary.cell(row=row_idx, column=1, value="Aucune recommandation enregistrée.")
            empty_cell.font = regular_font
            empty_cell.alignment = align_center
            row_idx += 1

        for col in ws_summary.columns:
            max_len = 0
            col_letter = get_column_letter(col[0].column)
            for cell in col:
                val = str(cell.value or "")
                if len(val) > max_len and len(val) < 80:
                    max_len = len(val)
            ws_summary.column_dimensions[col_letter].width = max(max_len + 3, 14)

        # ========================================================
        # FEUILLE DÉDIÉE POUR CHAQUE VARIABLE INITIALE
        # ========================================================
        all_feature_names = list(session.initial_column_stats.keys()) if session.initial_column_stats else list(original_df.columns)

        for feat_name in all_feature_names:
            sheet_title = str(feat_name).replace("/", "_").replace("\\", "_").replace("?", "").replace("*", "").replace("[", "").replace("]", "").replace(":", "")[:30]
            ws_feat = wb.create_sheet(title=sheet_title)
            ws_feat.views.sheetView[0].showGridLines = True

            init_stat = session.initial_column_stats.get(feat_name, {})
            is_numeric = init_stat.get("is_numeric", False)

            is_present_in_final = feat_name in current_df.columns
            current_dtype = str(current_df[feat_name].dtype) if is_present_in_final else "Supprimée / Transformée"

            ws_feat["A1"] = f"Rapport de Variable : {feat_name}"
            ws_feat["A1"].font = title_font
            role_str = "Variable Cible (Target)" if feat_name == session.target_column else "Variable Explicative (Feature)"
            ws_feat["A2"] = f"Rôle : {role_str} | Type de données (Initial -> Final) : {init_stat.get('dtype', 'Inconnu')} -> {current_dtype}"
            ws_feat["A2"].font = subtitle_font

            # Section 1 : Anomalies & Qualité
            ws_feat["A4"] = "1. Qualité Initiale & Anomalies Détectées"
            ws_feat["A4"].font = section_font

            anomalies = []
            missing_pct = init_stat.get("missing_pct", 0)
            if missing_pct > 0:
                anomalies.append(f"Valeurs manquantes : {init_stat.get('missing_count')} valeurs absentes ({missing_pct}%)")
            else:
                anomalies.append("Complétude : 100% complète (0 valeur manquante)")

            if is_numeric:
                skew = init_stat.get("skewness", 0)
                if skew is not None and abs(skew) > 1.0:
                    anomalies.append(f"Asymétrie de distribution : Asymétrie marquée détectée ({skew:.2f})")
                outliers = init_stat.get("outlier_count_iqr", 0)
                outlier_pct = init_stat.get("outlier_pct_iqr", 0)
                if outliers > 0:
                    anomalies.append(f"Valeurs aberrantes : {outliers} valeurs ({outlier_pct}%) en dehors des bornes IQR 1.5")
                else:
                    anomalies.append("Valeurs aberrantes : Aucune anomalie détectée selon la règle de Tukey (IQR)")
            else:
                unique_c = init_stat.get("unique_count", 0)
                anomalies.append(f"Cardinalité : {unique_c} modalités qualitatives uniques")
                if init_stat.get("top_value"):
                    anomalies.append(f"Modalité dominante : '{init_stat.get('top_value')}' ({init_stat.get('top_freq', 0)} occurrences)")

            f_row = 5
            for a_text in anomalies:
                ws_feat.cell(row=f_row, column=1, value="•").alignment = align_center
                ws_feat.cell(row=f_row, column=2, value=a_text).font = regular_font
                f_row += 1

            # Section 2 : Statistiques descriptives
            f_row += 1
            ws_feat.cell(row=f_row, column=1, value="2. Statistiques Descriptives (Initial vs. Final)").font = section_font
            f_row += 1

            stat_headers = ["Métrique", "Valeur Initiale (Import)", "Valeur Finale (Traitée)", "Écart Absolu / Impact"]
            for col_i, h in enumerate(stat_headers, 1):
                cell = ws_feat.cell(row=f_row, column=col_i, value=h)
                cell.font = header_font
                cell.fill = header_fill
                cell.alignment = align_center
                cell.border = thick_bottom_border
            f_row += 1

            if is_numeric:
                s_final = current_df[feat_name].dropna() if is_present_in_final and pd.api.types.is_numeric_dtype(current_df[feat_name]) else None
                metrics_to_compare = [
                    ("Effectif", init_stat.get("total_count", 0) - init_stat.get("missing_count", 0), len(s_final) if s_final is not None else "N/A"),
                    ("Valeurs manquantes", init_stat.get("missing_count", 0), int(current_df[feat_name].isna().sum()) if is_present_in_final else "N/A"),
                    ("Moyenne", init_stat.get("mean"), round(float(s_final.mean()), 3) if s_final is not None and len(s_final) > 0 else "N/A"),
                    ("Écart-type", init_stat.get("std"), round(float(s_final.std()), 3) if s_final is not None and len(s_final) > 1 else "N/A"),
                    ("Médiane", init_stat.get("median"), round(float(s_final.median()), 3) if s_final is not None and len(s_final) > 0 else "N/A"),
                    ("Min", init_stat.get("min"), round(float(s_final.min()), 3) if s_final is not None and len(s_final) > 0 else "N/A"),
                    ("Max", init_stat.get("max"), round(float(s_final.max()), 3) if s_final is not None and len(s_final) > 0 else "N/A"),
                    ("Asymétrie (Skewness)", init_stat.get("skewness"), round(float(s_final.skew()), 3) if s_final is not None and len(s_final) > 2 else "N/A")
                ]
            else:
                s_final = current_df[feat_name] if is_present_in_final else None
                metrics_to_compare = [
                    ("Total Observations", init_stat.get("total_count", 0), len(current_df) if is_present_in_final else "N/A"),
                    ("Valeurs manquantes", init_stat.get("missing_count", 0), int(current_df[feat_name].isna().sum()) if is_present_in_final else "N/A"),
                    ("Modalités uniques", init_stat.get("unique_count", 0), int(s_final.nunique(dropna=True)) if s_final is not None else "N/A"),
                    ("Mode (Valeur dominante)", init_stat.get("top_value", "-"), str(s_final.mode()[0]) if s_final is not None and len(s_final.mode()) > 0 else "N/A")
                ]

            for m_label, init_v, fin_v in metrics_to_compare:
                delta_str = "-"
                if isinstance(init_v, (int, float)) and isinstance(fin_v, (int, float)):
                    diff = fin_v - init_v
                    delta_str = f"{diff:+.3f}" if isinstance(diff, float) else f"{diff:+d}"
                elif not is_present_in_final:
                    delta_str = "Variable supprimée / modifiée"

                ws_feat.cell(row=f_row, column=1, value=m_label).font = bold_font
                ws_feat.cell(row=f_row, column=1).border = thin_border
                ws_feat.cell(row=f_row, column=1).fill = zebra_fill

                c_init = ws_feat.cell(row=f_row, column=2, value=str(init_v if init_v is not None else "-"))
                c_init.font = regular_font
                c_init.border = thin_border
                c_init.alignment = align_right

                c_fin = ws_feat.cell(row=f_row, column=3, value=str(fin_v if fin_v is not None else "-"))
                c_fin.font = regular_font
                c_fin.border = thin_border
                c_fin.alignment = align_right

                c_del = ws_feat.cell(row=f_row, column=4, value=delta_str)
                c_del.font = regular_font
                c_del.border = thin_border
                c_del.alignment = align_center
                f_row += 1

            # Section 3 : Recommandations vs Opérations
            f_row += 2
            ws_feat.cell(row=f_row, column=1, value="3. Recommandations Algorithmiques vs. Transformations Appliquées").font = section_font
            f_row += 1

            t_headers = ["Catégorie", "Méthode Recommandée", "Justification", "Action Utilisateur / Méthode Appliquée", "Statut"]
            for col_i, h in enumerate(t_headers, 1):
                cell = ws_feat.cell(row=f_row, column=col_i, value=h)
                cell.font = header_font
                cell.fill = sub_header_fill
                cell.alignment = align_center
                cell.border = thick_bottom_border
            f_row += 1

            matched_recs = [r for k, r in session.recommendations.items() if r.get("feature") == feat_name]
            applied_steps = [s for s in session.history if feat_name in s.get("feature", [])]

            if matched_recs:
                for rec in matched_recs:
                    st = rec.get("status", "pending")
                    st_label = "APPLIQUÉ" if st == "applied" else "REJETÉ" if st == "rejected" else "EN ATTENTE"
                    cat_fr = "Valeurs manquantes" if rec.get("category") == "missing" else "Valeurs aberrantes" if rec.get("category") == "outlier" else "Encodage"
                    applied_desc = rec.get("applied_method") or ("Aucune" if st == "rejected" else "En attente de confirmation")

                    vals = [
                        cat_fr,
                        rec.get("recommended_method", ""),
                        rec.get("justification", ""),
                        applied_desc,
                        st_label
                    ]
                    for col_i, val in enumerate(vals, 1):
                        cell = ws_feat.cell(row=f_row, column=col_i, value=str(val))
                        cell.font = regular_font
                        cell.border = thin_border
                        if col_i == 5:
                            cell.alignment = align_center
                            if st == "applied":
                                cell.fill = applied_fill
                                cell.font = Font(name="Calibri", size=10, bold=True, color="166534")
                            elif st == "rejected":
                                cell.fill = rejected_fill
                                cell.font = Font(name="Calibri", size=10, bold=True, color="991B1B")
                            else:
                                cell.fill = pending_fill
                                cell.font = Font(name="Calibri", size=10, bold=True, color="92400E")
                        else:
                            cell.alignment = align_left
                    f_row += 1
            elif applied_steps:
                for step in applied_steps:
                    vals = [
                        step.get("action", ""),
                        "-",
                        "Opération manuelle utilisateur",
                        step.get("method", ""),
                        "APPLIQUÉ"
                    ]
                    for col_i, val in enumerate(vals, 1):
                        cell = ws_feat.cell(row=f_row, column=col_i, value=str(val))
                        cell.font = regular_font
                        cell.border = thin_border
                        if col_i == 5:
                            cell.alignment = align_center
                            cell.fill = applied_fill
                            cell.font = Font(name="Calibri", size=10, bold=True, color="166534")
                        else:
                            cell.alignment = align_left
                    f_row += 1
            else:
                ws_feat.merge_cells(start_row=f_row, start_column=1, end_row=f_row, end_column=len(t_headers))
                c_none = ws_feat.cell(row=f_row, column=1, value="Aucune recommandation ni transformation n'a concerné cette variable.")
                c_none.font = regular_font
                c_none.alignment = align_center
                f_row += 1

            for col in ws_feat.columns:
                max_len = 0
                col_letter = get_column_letter(col[0].column)
                for cell in col:
                    val = str(cell.value or "")
                    if len(val) > max_len and len(val) < 80:
                        max_len = len(val)
                ws_feat.column_dimensions[col_letter].width = max(max_len + 3, 14)

        output = io.BytesIO()
        wb.save(output)
        output.seek(0)
        return output
