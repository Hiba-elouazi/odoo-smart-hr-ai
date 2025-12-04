# smart_hr_recruitment/ai/cv_parser.py
"""
Module d'extraction et d'analyse de CV en PDF
Personne 1 : Analyse individuelle du CV
"""

import pdfplumber
import PyPDF2
import re
import os
from pathlib import Path


import importlib.util
from pathlib import Path

# --- Dynamically load AI modules from the module's ai/ folder ---
_ai_dir = Path(__file__).parent.parent / 'ai'
# Load language_detector.py
_lang_spec = importlib.util.spec_from_file_location("language_detector", _ai_dir / "language_detector.py")
_lang_mod = importlib.util.module_from_spec(_lang_spec)
_lang_spec.loader.exec_module(_lang_mod)
detect_language = _lang_mod.detect_language
get_language_name = _lang_mod.get_language_name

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
        Extrait le texte d'un fichier PDF avec messages d'erreur clairs
        
        Args:
            pdf_path (str): Chemin vers le fichier PDF
            
        Returns:
            str: Texte extrait
            
        Raises:
            FileNotFoundError: Si le fichier n'existe pas
            ValueError: Si le PDF est illisible
        """
        text = ""
        
        # Vérifier que le fichier existe
        if not os.path.exists(pdf_path):
            raise FileNotFoundError(f"❌ Le fichier n'existe pas : {pdf_path}")
        
        # Vérifier la taille du fichier
        file_size = os.path.getsize(pdf_path)
        if file_size == 0:
            raise ValueError("❌ Le fichier PDF est vide (0 bytes). Veuillez uploader un fichier valide.")
        
        if file_size < 100:
            raise ValueError("❌ Le fichier est trop petit pour être un PDF valide. Vérifiez que le fichier n'est pas corrompu.")
        
        # Essayer avec pdfplumber (meilleur pour le texte)
        pdfplumber_error = None
        try:
            with pdfplumber.open(pdf_path) as pdf:
                if len(pdf.pages) == 0:
                    raise ValueError("❌ Le PDF ne contient aucune page.")
                
                for page in pdf.pages:
                    page_text = page.extract_text()
                    if page_text:
                        text += page_text + "\n"
            
            if text.strip():
                return text
        except Exception as e:
            pdfplumber_error = str(e)
            print(f"⚠️ Erreur pdfplumber : {e}")
        
        # Fallback : essayer avec PyPDF2
        pypdf_error = None
        try:
            with open(pdf_path, 'rb') as file:
                pdf_reader = PyPDF2.PdfReader(file)
                
                # Vérifier si le PDF est chiffré
                if pdf_reader.is_encrypted:
                    raise ValueError("🔒 Le PDF est protégé par mot de passe. Veuillez fournir un PDF non protégé.")
                
                if len(pdf_reader.pages) == 0:
                    raise ValueError("❌ Le PDF ne contient aucune page.")
                
                for page in pdf_reader.pages:
                    page_text = page.extract_text()
                    if page_text:
                        text += page_text + "\n"
            
            if text.strip():
                return text
        except ValueError as ve:
            # Propager les ValueError (messages clairs)
            raise ve
        except Exception as e:
            pypdf_error = str(e)
            print(f"⚠️ Erreur PyPDF2 : {e}")
        
        # Si aucune méthode n'a fonctionné
        if not text.strip():
            if "password" in str(pdfplumber_error).lower() or "encrypted" in str(pdfplumber_error).lower():
                raise ValueError("🔒 Le PDF est protégé par mot de passe. Impossible de l'analyser.")
            elif "image" in str(pdfplumber_error).lower() or pdfplumber_error and pypdf_error:
                raise ValueError(
                    "📷 Ce PDF semble être une image scannée sans texte extractible. "
                    "L'analyse par IA nécessite un PDF contenant du texte. "
                    "Conseil : Utilisez un logiciel OCR pour convertir l'image en texte."
                )
            else:
                raise ValueError(
                    f"❌ Impossible de lire le PDF. Le fichier est peut-être corrompu ou dans un format non supporté. "
                    f"Erreur technique : {pdfplumber_error or pypdf_error}"
                )
        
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
                'detected_language': str,
                'language_name': str,
                'success': bool,
                'error': str or None
            }
        """
        result = {
            'text': '',
            'skills': [],
            'detected_language': '',
            'language_name': '',
            'success': False,
            'error': None
        }
        
        try:
            # Extraire le texte
            text = self.extract_text_from_pdf(pdf_path)
            result['text'] = text
            
            # Détecter la langue du CV
            detected_lang = detect_language(text)
            result['detected_language'] = detected_lang
            result['language_name'] = get_language_name(detected_lang)
            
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