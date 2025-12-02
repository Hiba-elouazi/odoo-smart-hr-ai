"""
Module d'extraction et d'analyse de CV en PDF
Personne 1 : Analyse individuelle du CV
"""

import pdfplumber
import PyPDF2
import re
import os
from pathlib import Path


class CVParser:
    """Classe pour extraire du texte et des compétences d'un CV PDF"""
    
    def __init__(self, skills_file=None):
        """
        Initialise le parser avec une liste de compétences
        
        Args:
            skills_file (str): Chemin vers le fichier de compétences
        """
        self.skills = self._load_skills(skills_file)
    
    def _load_skills(self, skills_file):
        """Charge la liste des compétences depuis un fichier"""
        if not skills_file:
            # Chemin par défaut
            current_dir = Path(__file__).parent
            skills_file = current_dir / 'skills' / 'it_skills.txt'
        
        skills = []
        try:
            with open(skills_file, 'r', encoding='utf-8') as f:
                skills = [line.strip().lower() for line in f if line.strip()]
        except FileNotFoundError:
            print(f"⚠️ Fichier de compétences non trouvé : {skills_file}")
        
        return skills
    
    def extract_text_from_pdf(self, pdf_path):
        """
        Extrait le texte d'un fichier PDF
        
        Args:
            pdf_path (str): Chemin vers le fichier PDF
            
        Returns:
            str: Texte extrait ou None si erreur
        """
        text = ""
        
        # Vérifier que le fichier existe
        if not os.path.exists(pdf_path):
            raise FileNotFoundError(f"Fichier introuvable : {pdf_path}")
        
        # Essayer avec pdfplumber (meilleur pour le texte)
        try:
            with pdfplumber.open(pdf_path) as pdf:
                for page in pdf.pages:
                    page_text = page.extract_text()
                    if page_text:
                        text += page_text + "\n"
            
            if text.strip():
                return text
        except Exception as e:
            print(f"⚠️ Erreur pdfplumber : {e}")
        
        # Fallback : essayer avec PyPDF2
        try:
            with open(pdf_path, 'rb') as file:
                pdf_reader = PyPDF2.PdfReader(file)
                for page in pdf_reader.pages:
                    page_text = page.extract_text()
                    if page_text:
                        text += page_text + "\n"
            
            if text.strip():
                return text
        except Exception as e:
            print(f"⚠️ Erreur PyPDF2 : {e}")
            raise ValueError("Impossible de lire le PDF. Format invalide ou protégé.")
        
        if not text.strip():
            raise ValueError("Le PDF est vide ou illisible.")
        
        return text
    
    def clean_text(self, text):
        """
        Nettoie le texte extrait
        
        Args:
            text (str): Texte brut
            
        Returns:
            str: Texte nettoyé
        """
        if not text:
            return ""
        
        # Minuscules
        text = text.lower()
        
        # Supprimer les caractères spéciaux multiples
        text = re.sub(r'[^\w\s\-\+\#]', ' ', text)
        
        # Supprimer les espaces multiples
        text = re.sub(r'\s+', ' ', text)
        
        return text.strip()
    
    def extract_skills(self, text):
        """
        Extrait les compétences d'un texte
        
        Args:
            text (str): Texte du CV
            
        Returns:
            list: Liste des compétences trouvées
        """
        if not text:
            return []
        
        text_clean = self.clean_text(text)
        found_skills = []
        
        for skill in self.skills:
            # Recherche par mot entier (word boundary)
            pattern = r'\b' + re.escape(skill) + r'\b'
            if re.search(pattern, text_clean):
                found_skills.append(skill)
        
        # Retourner les compétences uniques
        return list(set(found_skills))
    
    def parse_cv(self, pdf_path):
        """
        Pipeline complet : extraction + nettoyage + extraction de compétences
        
        Args:
            pdf_path (str): Chemin vers le CV PDF
            
        Returns:
            dict: {
                'text': str,
                'skills': list,
                'success': bool,
                'error': str or None
            }
        """
        result = {
            'text': '',
            'skills': [],
            'success': False,
            'error': None
        }
        
        try:
            # Extraire le texte
            text = self.extract_text_from_pdf(pdf_path)
            result['text'] = text
            
            # Extraire les compétences
            skills = self.extract_skills(text)
            result['skills'] = skills
            result['success'] = True
            
        except Exception as e:
            result['error'] = str(e)
            result['success'] = False
        
        return result


# Fonction utilitaire pour un usage direct
def parse_cv_simple(pdf_path, skills_file=None):
    """
    Fonction simplifiée pour parser un CV
    
    Args:
        pdf_path (str): Chemin vers le CV
        skills_file (str): Fichier de compétences (optionnel)
        
    Returns:
        dict: Résultat de l'analyse
    """
    parser = CVParser(skills_file)
    return parser.parse_cv(pdf_path)