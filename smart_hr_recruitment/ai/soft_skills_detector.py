"""
Module de détection des soft skills avec spaCy
"""

import re
from pathlib import Path

try:
    import spacy
    SPACY_AVAILABLE = True
    try:
        nlp = spacy.load("fr_core_news_sm")
    except OSError:
        print("⚠️ Modèle spaCy français non trouvé. Utilisation du mode basique.")
        SPACY_AVAILABLE = False
        nlp = None
except ImportError:
    print("⚠️ spaCy non installé. Utilisation du mode basique.")
    SPACY_AVAILABLE = False
    nlp = None


class SoftSkillsDetector:
    """Détecte les soft skills dans un texte"""
    
    # Verbes d'action associés aux soft skills
    ACTION_VERBS = {
        'leadership': ['diriger', 'gérer', 'superviser', 'coordonner', 'encadrer', 'manager', 'piloter'],
        'communication': ['communiquer', 'présenter', 'expliquer', 'rédiger', 'écrire', 'parler'],
        'teamwork': ['collaborer', 'coopérer', 'travailler en équipe', 'participer'],
        'problem solving': ['résoudre', 'analyser', 'diagnostiquer', 'identifier', 'troubleshoot'],
        'organization': ['organiser', 'planifier', 'structurer', 'prioriser', 'scheduler'],
        'adaptability': ['adapter', 's\'adapter', 'ajuster', 'évoluer', 'flexible'],
        'creativity': ['créer', 'innover', 'concevoir', 'imaginer', 'développer'],
        'analytical': ['analyser', 'étudier', 'évaluer', 'examiner', 'investiguer'],
        'project management': ['gérer', 'planifier', 'coordonner', 'superviser', 'livrer'],
        'mentoring': ['former', 'encadrer', 'coacher', 'guider', 'accompagner'],
    }
    
    def __init__(self, soft_skills_file=None):
        """
        Initialise le détecteur
        
        Args:
            soft_skills_file (str): Chemin vers le fichier de soft skills
        """
        self.soft_skills = self._load_soft_skills(soft_skills_file)
        self.nlp = nlp if SPACY_AVAILABLE else None
    
    def _load_soft_skills(self, skills_file):
        """Charge la liste des soft skills depuis un fichier"""
        if not skills_file:
            current_dir = Path(__file__).parent
            skills_file = current_dir / 'skills' / 'soft_skills.txt'
        
        skills = []
        try:
            with open(skills_file, 'r', encoding='utf-8') as f:
                skills = [line.strip().lower() for line in f if line.strip()]
        except FileNotFoundError:
            print(f"⚠️ Fichier de soft skills non trouvé : {skills_file}")
            # Utiliser une liste par défaut
            skills = list(self.ACTION_VERBS.keys())
        
        return skills
    
    def extract_soft_skills_basic(self, text):
        """
        Méthode basique : recherche de mots-clés
        
        Args:
            text (str): Texte du CV
            
        Returns:
            list: Liste des soft skills trouvées
        """
        if not text:
            return []
        
        text_lower = text.lower()
        found_skills = set()
        
        # Recherche directe des soft skills
        for skill in self.soft_skills:
            pattern = r'\b' + re.escape(skill) + r'\b'
            if re.search(pattern, text_lower):
                found_skills.add(skill)
        
        # Recherche via verbes d'action
        for skill, verbs in self.ACTION_VERBS.items():
            for verb in verbs:
                pattern = r'\b' + re.escape(verb) + r'\w*\b'  # Match conjugaisons
                if re.search(pattern, text_lower):
                    found_skills.add(skill)
                    break
        
        return sorted(list(found_skills))
    
    def extract_soft_skills_spacy(self, text):
        """
        Méthode avancée avec spaCy : analyse des verbes
        
        Args:
            text (str): Texte du CV
            
        Returns:
            list: Liste des soft skills trouvées
        """
        if not self.nlp:
            return self.extract_soft_skills_basic(text)
        
        found_skills = set()
        
        # Analyse avec spaCy
        doc = self.nlp(text[:10000])  # Limiter pour performance
        
        # Extraire les verbes
        verbs = [token.lemma_.lower() for token in doc if token.pos_ == 'VERB']
        
        # Mapper les verbes aux soft skills
        for skill, action_verbs in self.ACTION_VERBS.items():
            for verb in verbs:
                if any(av in verb or verb in av for av in action_verbs):
                    found_skills.add(skill)
                    break
        
        # Ajouter les soft skills mentionnées directement
        text_lower = text.lower()
        for skill in self.soft_skills:
            pattern = r'\b' + re.escape(skill) + r'\b'
            if re.search(pattern, text_lower):
                found_skills.add(skill)
        
        return sorted(list(found_skills))
    
    def extract_soft_skills(self, text):
        """
        Extrait les soft skills (choisit automatiquement la meilleure méthode)
        
        Args:
            text (str): Texte du CV
            
        Returns:
            list: Liste des soft skills trouvées
        """
        if SPACY_AVAILABLE and self.nlp:
            return self.extract_soft_skills_spacy(text)
        else:
            return self.extract_soft_skills_basic(text)


# Fonction utilitaire
def detect_soft_skills(text, skills_file=None):
    """
    Fonction simplifiée pour détecter les soft skills
    
    Args:
        text (str): Texte du CV
        skills_file (str): Fichier de compétences (optionnel)
        
    Returns:
        list: Liste des soft skills
    """
    detector = SoftSkillsDetector(skills_file)
    return detector.extract_soft_skills(text)