# smart_hr_recruitment/models/hr_job.py

from odoo import models, fields, api
import importlib.util
from pathlib import Path


# ----------------------------------------------------------
# DYNAMICALLY LOAD AI MODULES FROM smart_hr_recruitment/ai
# ----------------------------------------------------------
def _load_ai_module(name):
    """
    Charge dynamiquement un module Python depuis le dossier /ai du module.
    Ex: load_module("candidate_ranker") → candidate_ranker.py
    """
    base_dir = Path(__file__).parent.parent / "ai"
    file_path = base_dir / f"{name}.py"

    spec = importlib.util.spec_from_file_location(name, file_path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


# Charger les modules IA
candidate_ranker = _load_ai_module("candidate_ranker")
stats_engine = _load_ai_module("stats_engine")

# Fonctions utilisées
rank_candidates_for_job = candidate_ranker.rank_candidates_for_job
compute_diversity_stats = stats_engine.compute_diversity_stats


# ==========================================================
#              EXTENSION DU MODELE HR.JOB
# ==========================================================
class HrJob(models.Model):
    _inherit = 'hr.job'

    required_skills = fields.Char(
        string="Compétences requises",
        help="Séparez les compétences par des virgules. Ex: python, odoo, gestion de projet"
    )

    def action_recommend_candidates(self):
        """
        Déclenchement via le bouton 'Recommander candidats'.
        Analyse les candidats ayant des compétences extraites par l’IA.
        """
        self.ensure_one()

        # Récupérer tous les candidats ayant déjà des compétences extraites
        applicants = self.env['hr.applicant'].search([
            ('extracted_skills', '!=', False),
            ('extracted_skills', '!=', '')
        ])

        if not applicants:
            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': 'Aucun candidat à analyser',
                    'message': 'Aucun candidat n’a de CV analysé. Veuillez d’abord uploader et analyser des CVs.',
                    'type': 'warning',
                    'sticky': False,
                }
            }

        # Préparer dataset IA
        candidates_data = []
        for app in applicants:
            candidates_data.append({
                'id': app.id,
                'name': app.partner_name or app.name or f"Candidat {app.id}",
                'extracted_skills': app.extracted_skills,
            })

        # Compétences requises formatées proprement
        job_skills = []
        if self.required_skills:
            job_skills = [s.strip().lower() for s in self.required_skills.split(',') if s.strip()]

        # -------------------------
        #  RANKING VIA IA
        # -------------------------
        ranked = rank_candidates_for_job(
            job_description=self.description or "",
            job_required_skills=job_skills,
            candidates=candidates_data
        )

        # Mise à jour des scores dans Odoo
        for cand in ranked:
            applicant = self.env['hr.applicant'].browse(cand['id'])
            applicant.write({
                'matching_score': cand['matching_score'],
                'matching_priority': cand['matching_priority'],  # champ déjà défini dans hr_applicant.py
            })

        # -------------------------
        #  STATISTIQUES IA
        # -------------------------
        stats = compute_diversity_stats(ranked)
        self.env.cr.execute("SELECT 1")  # éviter warnings odoo.log

        # -------------------------
        # RETOURNER LA VUE LISTE
        # -------------------------
        return {
            'name': f'Candidats recommandés ({len(ranked)})',
            'type': 'ir.actions.act_window',
            'res_model': 'hr.applicant',
            'view_mode': 'tree,form',
            'domain': [('id', 'in', [c['id'] for c in ranked])],
            'context': {'create': False},
            'target': 'current',
        }
