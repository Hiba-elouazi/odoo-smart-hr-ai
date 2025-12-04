# smart_hr_recruitment/models/hr_dashboard.py

from odoo import models, fields, api
from datetime import datetime, timedelta


class HrDashboard(models.AbstractModel):
    _name = 'hr.dashboard'
    _description = 'Dashboard RH'

    # Ces champs ne sont pas stockés, mais servent à alimenter la vue graphique
    job_state_count = fields.Integer(string="Nombre d'offres", compute='_compute_job_state_count')
    avg_processing_time = fields.Float(string="Temps moyen de traitement (jours)", compute='_compute_avg_processing_time')
    avg_matching_score = fields.Float(string="Score moyen", compute='_compute_avg_matching_score')

    def _compute_job_state_count(self):
        """Calcule le nombre d'offres ouvertes vs fermées"""
        for record in self:
            open_count = self.env['hr.job'].search_count([('state', '=', 'open')])
            closed_count = self.env['hr.job'].search_count([('state', '=', 'closed')])
            record.job_state_count = open_count + closed_count  # ou autre logique

    def _compute_avg_processing_time(self):
        """Calcule le temps moyen de traitement des candidatures (en jours)"""
        for record in self:
            applicants = self.env['hr.applicant'].search([('date_closed', '!=', False)])
            if not applicants:
                record.avg_processing_time = 0.0
                continue

            total_days = 0
            count = 0
            for app in applicants:
                if app.create_date and app.date_closed:
                    delta = app.date_closed - app.create_date
                    total_days += delta.days
                    count += 1

            record.avg_processing_time = round(total_days / count, 2) if count > 0 else 0.0

    def _compute_avg_matching_score(self):
        """Calcule le score moyen des candidatures"""
        for record in self:
            avg_score = self.env['hr.applicant'].search([('matching_score', '>', 0)]).mapped('matching_score')
            if avg_score:
                record.avg_matching_score = round(sum(avg_score) / len(avg_score), 2)
            else:
                record.avg_matching_score = 0.0