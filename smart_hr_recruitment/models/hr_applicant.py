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
