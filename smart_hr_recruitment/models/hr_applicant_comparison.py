# smart_hr_recruitment/models/hr_applicant_comparison.py

from odoo import models, fields, api


class HrApplicantComparison(models.TransientModel):
    _name = 'hr.applicant.comparison'
    _description = 'Comparaison Candidat vs Offre'

    applicant_id = fields.Many2one('hr.applicant', string="Candidat", required=True)
    job_id = fields.Many2one('hr.job', string="Offre d'emploi", required=True)

    # Champs pour afficher les résultats
    applicant_skills = fields.Char(string="Compétences du candidat", readonly=True)
    job_required_skills = fields.Char(string="Compétences requises", readonly=True)
    missing_skills = fields.Char(string="Compétences manquantes", readonly=True)
    matching_skills = fields.Char(string="Compétences présentes", readonly=True)

    def action_compare(self):
        """Lancé automatiquement à l'ouverture du wizard"""
        self.ensure_one()

        # Récupérer les compétences du candidat
        applicant_skills = self.applicant_id.extracted_skills or ""
        job_required_skills = self.job_id.required_skills or ""

        # Convertir en listes
        applicant_list = [s.strip().lower() for s in applicant_skills.split(',') if s.strip()]
        job_list = [s.strip().lower() for s in job_required_skills.split(',') if s.strip()]

        # Calculer les différences
        matching = list(set(applicant_list) & set(job_list))
        missing = list(set(job_list) - set(applicant_list))

        # Mettre à jour les champs
        self.write({
            'applicant_skills': applicant_skills,
            'job_required_skills': job_required_skills,
            'missing_skills': ', '.join(missing),
            'matching_skills': ', '.join(matching),
        })

    @api.model
    def default_get(self, fields):
        res = super().default_get(fields)
        applicant_id = self.env.context.get('active_id')
        model = self.env.context.get('active_model')

        if model == 'hr.applicant' and applicant_id:
            applicant = self.env['hr.applicant'].browse(applicant_id)
            res['applicant_id'] = applicant.id
            res['job_id'] = applicant.job_id.id  # Offre associée par défaut

        return res