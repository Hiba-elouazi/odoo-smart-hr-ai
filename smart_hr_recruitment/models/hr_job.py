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
# --- NOUVEAU : Ajout des nouvelles fonctions ---
get_missing_skills_for_offer = stats_engine.get_missing_skills_for_offer
compute_diversity_score_for_job = stats_engine.compute_diversity_score_for_job


# ==========================================================
#              EXTENSION DU MODELE HR.JOB (PREMIERE CLASSE)
# ==========================================================
class HrJob(models.Model):
    _inherit = 'hr.job'

    required_skills = fields.Char(
        string="Compétences requises",
        help="Séparez les compétences par des virgules. Ex: python, odoo, gestion de projet"
    )
    state = fields.Selection([
        ('draft', 'Draft'),
        ('open', 'Open'),
        ('closed', 'Closed'),
    ], default='draft', string="Status")

    # === Champs de statistiques RH (affichés dans l'onglet Statistiques) ===
    stat_total_candidates = fields.Integer(string="Total Candidats", readonly=True)
    stat_high_priority = fields.Integer(string="Candidats High", readonly=True)
    stat_medium_priority = fields.Integer(string="Candidats Medium", readonly=True)
    stat_low_priority = fields.Integer(string="Candidats Low", readonly=True)
    stat_avg_score = fields.Float(string="Score Moyen", readonly=True, digits=(5, 2))
    stat_rare_skills = fields.Char(string="Compétences Rares", readonly=True, help="Compétences les moins fréquentes")

    # === Champ pour le filtre "Offres sans statistiques" ===
    no_stats = fields.Boolean(
        string="Sans Statistiques",
        compute='_compute_no_stats',
        search='_search_no_stats',  # Permet le filtrage dans la vue
        store=False  # Pas besoin de stocker, calculé dynamiquement
    )

    def _compute_no_stats(self):
        """Détermine si une offre n'a aucune statistique (aucun candidat analysé)"""
        for job in self:
            # On considère "sans stats" si le total est 0 (donc aucun candidat traité)
            job.no_stats = (job.stat_total_candidates == 0)

    def _search_no_stats(self, operator, value):
        """
        Fonction pour permettre le filtrage via la recherche.
        operator: '=', '!=', etc.
        value: True/False
        """
        if operator not in ['=', '!=']:
            raise ValueError("Opérateur non supporté")

        # On cherche les offres où stat_total_candidates = 0 (ou != 0)
        if (operator == '=' and value) or (operator == '!=' and not value):
            # On veut les offres avec 0 candidats
            domain = [('stat_total_candidates', '=', 0)]
        else:
            # On veut les offres avec plus de 0 candidats
            domain = [('stat_total_candidates', '>', 0)]

        # Retourne les IDs correspondant au domaine
        job_ids = self.search(domain).ids
        return [('id', 'in', job_ids)]

    def action_recommend_candidates(self):
        """
        Déclenchement via le bouton 'Recommander candidats'.
        Analyse les candidats ayant des compétences extraites par l’IA.
        Met à jour les statistiques RH de l'offre.
        """
        self.ensure_one()

        # Récupérer tous les candidats ayant déjà des compétences extraites
        applicants = self.env['hr.applicant'].search([
            ('extracted_skills', '!=', False),
            ('extracted_skills', '!=', '')
        ])

        if not applicants:
            self._clear_stats()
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
            # extracted_skills est une chaîne : "python, odoo, git"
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
                'matching_priority': cand['matching_priority'],
            })

        # -------------------------
        #  STATISTIQUES IA → MISE À JOUR DES CHAMPS
        # -------------------------
        stats = compute_diversity_stats(ranked)

        # Extraire les compétences rares sous forme de chaîne
        rare_skills_str = ", ".join(stats.get('rare_skills', [])) if stats.get('rare_skills') else "Aucune"

        self.write({
            'stat_total_candidates': stats['total_candidates'],
            'stat_high_priority': stats['high_priority'],
            'stat_medium_priority': stats['medium_priority'],
            'stat_low_priority': stats['low_priority'],
            'stat_avg_score': stats['avg_score'],
            'stat_rare_skills': rare_skills_str,
        })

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

    def _clear_stats(self):
        """Réinitialise les stats si aucun candidat"""
        self.write({
            'stat_total_candidates': 0,
            'stat_high_priority': 0,
            'stat_medium_priority': 0,
            'stat_low_priority': 0,
            'stat_avg_score': 0.0,
            'stat_rare_skills': "Aucun candidat analysé",
        })



# ==========================================================
#              EXTENSION DU MODELE HR.JOB (DEUXIEME CLASSE)
# ==========================================================
class HrJob(models.Model):
    _inherit = 'hr.job'

    required_skills = fields.Char(
        string="Compétences requises",
        help="Séparez les compétences par des virgules. Ex: python, odoo, gestion de projet"
    )

    # === Champs de statistiques RH (affichés dans l'onglet Statistiques) ===
    stat_total_candidates = fields.Integer(string="Total Candidats", readonly=True)
    stat_high_priority = fields.Integer(string="Candidats High", readonly=True)
    stat_medium_priority = fields.Integer(string="Candidats Medium", readonly=True)
    stat_low_priority = fields.Integer(string="Candidats Low", readonly=True)
    stat_avg_score = fields.Float(string="Score Moyen", readonly=True, digits=(5, 2))
    stat_rare_skills = fields.Char(string="Compétences Rares", readonly=True, help="Compétences les moins fréquentes")
    # --- NOUVEAU : Ajout du champ pour les compétences manquantes critiques ---
    stat_critical_missing_skills = fields.Char(string="Compétences Manquantes Critiques", readonly=True, help="Compétences requises souvent absentes")
    # --- NOUVEAU : Ajout du champ pour le score de diversité ---
    stat_diversity_score = fields.Float(string="Score de Diversité", readonly=True, digits=(5, 2), help="Score de diversité des candidats (0-100)")

    # === Champ pour le filtre "Offres sans statistiques" ===
    no_stats = fields.Boolean(
        string="Sans Statistiques",
        compute='_compute_no_stats',
        search='_search_no_stats',
        store=False
    )

    def _compute_no_stats(self):
        """Détermine si une offre n'a aucune statistique (aucun candidat analysé)"""
        for job in self:
            job.no_stats = (job.stat_total_candidates == 0)

    def _search_no_stats(self, operator, value):
        """
        Fonction pour permettre le filtrage via la recherche.
        """
        if operator not in ['=', '!=']:
            raise ValueError("Opérateur non supporté")

        if (operator == '=' and value) or (operator == '!=' and not value):
            domain = [('stat_total_candidates', '=', 0)]
        else:
            domain = [('stat_total_candidates', '>', 0)]

        job_ids = self.search(domain).ids
        return [('id', 'in', job_ids)]

    def action_recommend_candidates(self):
        """
        Déclenchement via le bouton 'Recommander candidats'.
        Analyse les candidats ayant des compétences extraites par l’IA.
        Met à jour les statistiques RH de l'offre.
        """
        self.ensure_one()

        # Récupérer tous les candidats ayant déjà des compétences extraites
        applicants = self.env['hr.applicant'].search([
            ('extracted_skills', '!=', False),
            ('extracted_skills', '!=', ''),
            ('job_id', '=', self.id)  # Filtrer par cette offre
        ])

        if not applicants:
            self._clear_stats()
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
                'matching_priority': cand['matching_priority'],
            })

        # -------------------------
        #  STATISTIQUES IA → MISE À JOUR DES CHAMPS
        # -------------------------
        stats = compute_diversity_stats(ranked)

        # Extraire les compétences rares sous forme de chaîne
        rare_skills_str = ", ".join(stats.get('rare_skills', [])) if stats.get('rare_skills') else "Aucune"

        # --- NOUVEAU : Compétences manquantes critiques ---
        critical_missing_skills_list = get_missing_skills_for_offer(self.id, self.env)
        critical_missing_skills_str = ", ".join(critical_missing_skills_list) if critical_missing_skills_list else "Aucune compétence manquante critique"

        # --- NOUVEAU : Score de diversité ---
        diversity_score = compute_diversity_score_for_job(self.id, self.env)

        self.write({
            'stat_total_candidates': stats['total_candidates'],
            'stat_high_priority': stats['high_priority'],
            'stat_medium_priority': stats['medium_priority'],
            'stat_low_priority': stats['low_priority'],
            'stat_avg_score': stats['avg_score'],
            'stat_rare_skills': rare_skills_str,
            'stat_critical_missing_skills': critical_missing_skills_str,  # <- Nouveau champ
            'stat_diversity_score': diversity_score,  # <- Nouveau champ
        })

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

    def _clear_stats(self):
        """Réinitialise les stats si aucun candidat"""
        self.write({
            'stat_total_candidates': 0,
            'stat_high_priority': 0,
            'stat_medium_priority': 0,
            'stat_low_priority': 0,
            'stat_avg_score': 0.0,
            'stat_rare_skills': "Aucun candidat analysé",
            'stat_critical_missing_skills': "Aucune compétence manquante critique",  # <- Ajouté
            'stat_diversity_score': 0.0,  # <- Ajouté
        })