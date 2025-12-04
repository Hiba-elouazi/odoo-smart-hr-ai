# smart_hr_recruitment/models/hr_applicant.py
from odoo import models, fields, api
from odoo.exceptions import UserError
import base64
import tempfile
import os
import sys
from pathlib import Path


import importlib.util
from pathlib import Path

# --- Dynamically load AI modules from the module's ai/ folder ---
_ai_dir = Path(__file__).parent.parent / 'ai'

# Load cv_parser.py
_cv_spec = importlib.util.spec_from_file_location("cv_parser", _ai_dir / "cv_parser.py")
_cv_mod = importlib.util.module_from_spec(_cv_spec)
_cv_spec.loader.exec_module(_cv_mod)
CVParser = _cv_mod.CVParser

# Load matcher.py
_matcher_spec = importlib.util.spec_from_file_location("matcher", _ai_dir / "matcher.py")
_matcher_mod = importlib.util.module_from_spec(_matcher_spec)
_matcher_spec.loader.exec_module(_matcher_mod)
compute_match_score = _matcher_mod.compute_match_score
get_priority_level = _matcher_mod.get_priority_level

# Load soft_skills_detector.py
_soft_spec = importlib.util.spec_from_file_location("soft_skills_detector", _ai_dir / "soft_skills_detector.py")
_soft_mod = importlib.util.module_from_spec(_soft_spec)
_soft_spec.loader.exec_module(_soft_mod)
detect_soft_skills = _soft_mod.detect_soft_skills

# Load auto_recommender.py
_auto_spec = importlib.util.spec_from_file_location("auto_recommender", _ai_dir / "auto_recommender.py")
_auto_mod = importlib.util.module_from_spec(_auto_spec)
_auto_spec.loader.exec_module(_auto_mod)
rank_new_candidates = _auto_mod.rank_new_candidates
format_recommendation_email = _auto_mod.format_recommendation_email

# Load language_detector.py
_lang_spec = importlib.util.spec_from_file_location("language_detector", _ai_dir / "language_detector.py")
_lang_mod = importlib.util.module_from_spec(_lang_spec)
_lang_spec.loader.exec_module(_lang_mod)
detect_language = _lang_mod.detect_language
get_language_name = _lang_mod.get_language_name

class HrApplicant(models.Model):
    _inherit = 'hr.applicant'
    
    # Nouveaux champs pour l'analyse IA
    cv_file = fields.Binary(
        string='CV File (PDF)',
        help='Upload the candidate CV in PDF format',
        attachment=True
    )
    cv_filename = fields.Char(string='CV Filename')
    
    extracted_skills = fields.Text(
        string='Extracted Skills',
        readonly=True,
        help='Skills automatically extracted from the CV'
    )
    
    extracted_soft_skills = fields.Text(
        string='Extracted Soft Skills',
        readonly=True,
        help='Soft skills automatically detected from the CV'
    )

    matching_score = fields.Float(
        string='Matching Score',
        readonly=True,
        help='AI-calculated score between CV and job offer (0-100)'
    )
    
    matching_priority = fields.Selection([
        ('low', 'Low Priority'),
        ('medium', 'Medium Priority'),
        ('high', 'High Priority')
    ], string='Priority', readonly=True, compute='_compute_priority', store=True)
    
    cv_analysis_status = fields.Selection([
        ('not_analyzed', 'Not Analyzed'),
        ('analyzing', 'Analyzing...'),
        ('analyzed', 'Analyzed'),
        ('error', 'Error')
    ], string='Analysis Status', default='not_analyzed', readonly=True)
    
    cv_analysis_error = fields.Text(string='Analysis Error', readonly=True)
    
    detected_language = fields.Char(
        string='Langue détectée',
        readonly=True,
        help='Langue du CV détectée automatiquement'
    )

    last_recommendation_date = fields.Datetime(
        string='Dernière recommandation',
        readonly=True,
        help='Date de la dernière recommandation automatique'
    )
    # Feedback humain pour amélioration IA
    ai_feedback = fields.Selection([
        ('relevant', 'Pertinent ✅'),
        ('not_relevant', 'Non pertinent ❌'),
        ('maybe', 'Peut-être 🤔'),
    ], string='Feedback IA', help='Votre avis sur la pertinence de ce candidat')
    
    feedback_comment = fields.Text(
        string='Commentaire feedback',
        help='Expliquez pourquoi ce candidat est pertinent ou non'
    )
    
    feedback_date = fields.Datetime(
        string='Date du feedback',
        readonly=True
    )

    # Champs de diversité
    gender = fields.Selection([
        ('male', 'Homme'),
        ('female', 'Femme'),
        ('other', 'Autre'),
        ('prefer_not_say', 'Préfère ne pas répondre')
    ], string='Genre')
    
    
    age = fields.Integer(string='Âge')
    
    diversity_score = fields.Float(
        string='Score de diversité',
        compute='_compute_diversity_score',
        store=True,
        help='Indicateur de diversité (calculé automatiquement)'
    )

    @api.depends('matching_score')
    def _compute_priority(self):
        """Calcule automatiquement la priorité basée sur le score"""
        for record in self:
            if record.matching_score > 0:
                record.matching_priority = get_priority_level(record.matching_score)
            else:
                record.matching_priority = 'low'
    
    @api.depends('gender', 'age')
    def _compute_diversity_score(self):
        """Calcule un score de diversité simple"""
        for record in self:
            score = 0.0
            
            # Bonus si les infos sont renseignées (transparence)
            if record.gender:
                score += 30
            if record.age:
                score += 20
            
            # Bonus diversité genre (exemple simple)
            if record.gender in ['female', 'other']:
                score += 30
            
            # Bonus diversité d'âge (profils juniors ou seniors)
            if record.age:
                if record.age < 25:  # Junior
                    score += 20
                elif record.age > 45:  # Senior
                    score += 20
            
            record.diversity_score = min(score, 100)
            
    @api.onchange('cv_file')
    def _onchange_cv_file(self):
        """Déclenche l'analyse automatiquement quand un CV est uploadé"""
        if self.cv_file and self.job_id:
            self.analyze_cv()
    
    def action_mark_relevant(self):
        """Marque le candidat comme pertinent"""
        from datetime import datetime
        for record in self:
            record.ai_feedback = 'relevant'
            record.feedback_date = datetime.now()
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': '✅ Feedback enregistré',
                'message': 'Candidat marqué comme pertinent',
                'type': 'success',
                'sticky': False,
            }
        }
    
    def action_mark_not_relevant(self):
        """Marque le candidat comme non pertinent"""
        from datetime import datetime
        for record in self:
            record.ai_feedback = 'not_relevant'
            record.feedback_date = datetime.now()
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': '❌ Feedback enregistré',
                'message': 'Candidat marqué comme non pertinent',
                'type': 'warning',
                'sticky': False,
            }
        }
    
    def analyze_cv(self):
        """
        Méthode principale pour analyser un CV
        Appelée automatiquement lors de l'upload ou manuellement via un bouton
        """
        for record in self:
            # Vérifications préliminaires
            if not record.cv_file:
                raise UserError("Please upload a CV file first.")
            
            if not record.job_id:
                raise UserError("Please assign this candidate to a job position first.")
            
            # Statut en cours d'analyse
            record.cv_analysis_status = 'analyzing'
            
            # Créer un fichier temporaire pour le PDF
            try:
                # Décoder le fichier binaire
                pdf_content = base64.b64decode(record.cv_file)
                
                # Créer un fichier temporaire
                with tempfile.NamedTemporaryFile(delete=False, suffix='.pdf') as tmp_file:
                    tmp_file.write(pdf_content)
                    tmp_file_path = tmp_file.name
                
                # Initialiser le parser
                skills_file = Path(__file__).parent.parent / 'ai' / 'skills' / 'it_skills.txt'
                parser = CVParser(skills_file=str(skills_file))
                
                # Parser le CV
                result = parser.parse_cv(tmp_file_path)
                
                # Nettoyer le fichier temporaire
                os.unlink(tmp_file_path)
                
                if not result['success']:
                    record.cv_analysis_status = 'error'
                    record.cv_analysis_error = result['error']
                    raise UserError(f"Error analyzing CV: {result['error']}")
                
                # Extraire les compétences
                skills = result['skills']
                record.extracted_skills = ', '.join(skills) if skills else 'No skills detected'
                
                # Sauvegarder la langue détectée
                record.detected_language = result.get('language_name', '')
                
                # Extraire les soft skills
                soft_skills = detect_soft_skills(result['text'])
                record.extracted_soft_skills = ', '.join(soft_skills) if soft_skills else 'No soft skills detected'

                # Calculer le score de matching avec l'offre
                job_description = record.job_id.description or ""
                job_skills = []  # Peut être étendu plus tard avec des compétences spécifiques au job
                
                score = compute_match_score(skills, job_description, job_skills)
                record.matching_score = score
                
                # Succès
                record.cv_analysis_status = 'analyzed'
                record.cv_analysis_error = False
                
                return {
                    'type': 'ir.actions.client',
                    'tag': 'display_notification',
                    'params': {
                        'title': 'Success!',
                        'message': f'CV analyzed successfully. Score: {score}/100',
                        'type': 'success',
                        'sticky': False,
                    }
                }
                
            except Exception as e:
                record.cv_analysis_status = 'error'
                record.cv_analysis_error = str(e)
                
                # Nettoyer le fichier temporaire en cas d'erreur
                if 'tmp_file_path' in locals() and os.path.exists(tmp_file_path):
                    os.unlink(tmp_file_path)
                
                raise UserError(f"Error during CV analysis: {str(e)}")
    
    def action_reanalyze_cv(self):
        """Bouton pour relancer l'analyse manuellement"""
        return self.analyze_cv()
    
    def cron_recommend_new_candidates(self):
        """
        Méthode CRON : Recommande automatiquement les meilleurs nouveaux candidats
        Appelée quotidiennement
        """
        # Date limite (candidats des dernières 24h)
        from datetime import datetime, timedelta
        yesterday = datetime.now() - timedelta(days=1)
        
        # Récupérer toutes les offres actives
        jobs = self.env['hr.job'].search([('state', '=', 'recruit')])
        
        for job in jobs:
            # Trouver les nouveaux candidats analysés (non encore recommandés)
            new_applicants = self.search([
                ('job_id', '=', job.id),
                ('cv_analysis_status', '=', 'analyzed'),
                ('matching_score', '>', 0),
                '|',
                ('last_recommendation_date', '=', False),
                ('last_recommendation_date', '<', yesterday)
            ])
            
            if not new_applicants:
                continue
            
            # Préparer les données
            candidates_data = []
            for app in new_applicants:
                candidates_data.append({
                    'id': app.id,
                    'name': app.partner_name or app.name or f"Candidat {app.id}",
                    'email': app.email_from or '',
                    'extracted_skills': app.extracted_skills or '',
                })
            
            # Récupérer les compétences requises
            job_skills = []
            if hasattr(job, 'required_skills') and job.required_skills:
                job_skills = [s.strip().lower() for s in job.required_skills.split(',')]
            
            # Recommandation IA
            top_3 = rank_new_candidates(
                candidates_data,
                job.description or "",
                job_skills
            )
            
            if not top_3:
                continue
            
            # Formater l'email
            email_body = format_recommendation_email(job.name, top_3)
            
            # Trouver le recruteur responsable
            recipient_email = False
            if job.user_id and job.user_id.email:
                recipient_email = job.user_id.email
            elif job.hr_responsible_id and job.hr_responsible_id.email:
                recipient_email = job.hr_responsible_id.email
            
            # Envoyer l'email
            if recipient_email:
                mail_values = {
                    'subject': f'🎯 Top 3 nouveaux candidats pour {job.name}',
                    'body_html': email_body,
                    'email_to': recipient_email,
                    'auto_delete': False,
                }
                
                mail = self.env['mail.mail'].create(mail_values)
                mail.send()
            
            # Marquer les candidats comme recommandés
            for app in new_applicants:
                app.last_recommendation_date = datetime.now()