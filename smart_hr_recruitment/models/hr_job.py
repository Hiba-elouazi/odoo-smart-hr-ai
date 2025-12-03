# smart_hr_recruitment/models/hr_job.py

from odoo import models, fields, api
from ai.candidate_ranker import rank_candidates_for_job
from ai.stats_engine import compute_diversity_stats


class HrJob(models.Model):
    _inherit = 'hr.job'

    required_skills = fields.Char(
        string="Compétences requises",
        help="Séparez les compétences par des virgules. Ex: python, odoo, gestion de projet"
    )

    def action_recommend_candidates(self):
        """
        Action déclenchée par le bouton 'Recommander candidats'.
        Analyse tous les candidats existants et les classe par pertinence.
        """
        self.ensure_one()

        # Récupérer tous les candidats ayant des compétences extraites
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

        # Préparer les données pour l'IA
        candidates_data = []
        for app in applicants:
            # extracted_skills est stocké comme chaîne : "python, sql, ..."
            candidates_data.append({
                'id': app.id,
                'name': app.partner_name or app.name or f"Candidat {app.id}",
                'extracted_skills': app.extracted_skills  # str
            })

        # Extraire les compétences requises (liste propre)
        job_skills = []
        if self.required_skills:
            job_skills = [s.strip().lower() for s in self.required_skills.split(',') if s.strip()]

        # Classement via l'IA (utilise matcher.py existant)
        ranked = rank_candidates_for_job(
            job_description=self.description or "",
            job_required_skills=job_skills,
            candidates=candidates_data
        )

        # Mettre à jour les champs dans Odoo pour chaque candidat
        for cand in ranked:
            applicant = self.env['hr.applicant'].browse(cand['id'])
            applicant.write({
                'matching_score': cand['matching_score'],
                'matching_priority': cand['matching_priority']  # ← NOM CORRECT (cohérent avec hr_applicant.py)
            })

        # Calcul des statistiques (optionnel : affichable plus tard)
        stats = compute_diversity_stats(ranked)
        self.env.cr.execute("SELECT 1")  # Pour éviter les warnings dans les logs
        # Note : tu pourrais stocker ces stats dans des champs temporaires si besoin

        # Retourner la vue liste des candidats recommandés
        return {
            'name': f'Candidats recommandés ({len(ranked)})',
            'type': 'ir.actions.act_window',
            'res_model': 'hr.applicant',
            'view_mode': 'tree,form',
            'view_id': self.env.ref('smart_hr_recruitment.view_hr_applicant_tree_inherit').id,
            'domain': [('id', 'in', [c['id'] for c in ranked])],
            'context': {'create': False},
            'target': 'current',
        }