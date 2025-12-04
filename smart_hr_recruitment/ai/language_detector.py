# smart_hr_recruitment/ai/language_detector.py
"""
Module de détection de langue pour CVs
"""

import re

# Essayer d'importer langdetect
try:
    from langdetect import detect, DetectorFactory
    # Fixer la seed pour avoir des résultats consistants
    DetectorFactory.seed = 0
    LANGDETECT_AVAILABLE = True
except ImportError:
    print("⚠️ langdetect non installé. Utilisation de la détection basique.")
    LANGDETECT_AVAILABLE = False

# Essayer d'importer spaCy
try:
    import spacy
    SPACY_AVAILABLE = True
    
    # Charger les modèles disponibles
    AVAILABLE_MODELS = {}
    try:
        AVAILABLE_MODELS['fr'] = spacy.load("fr_core_news_sm")
    except OSError:
        print("⚠️ Modèle spaCy français non trouvé")
    
    try:
        AVAILABLE_MODELS['en'] = spacy.load("en_core_web_sm")
    except OSError:
        print("⚠️ Modèle spaCy anglais non trouvé")
    
except ImportError:
    SPACY_AVAILABLE = False
    AVAILABLE_MODELS = {}


# Mots-clés courants par langue
LANGUAGE_KEYWORDS = {
    'fr': [
        'expérience', 'compétences', 'formation', 'diplôme', 'stage',
        'entreprise', 'projet', 'équipe', 'gestion', 'développement',
        'langues', 'maîtrise', 'connaissance', 'niveau', 'responsable'
    ],
    'en': [
        'experience', 'skills', 'education', 'degree', 'internship',
        'company', 'project', 'team', 'management', 'development',
        'languages', 'proficiency', 'knowledge', 'level', 'responsible'
    ],
}


def detect_language_basic(text):
    """
    Détection basique de langue via mots-clés
    
    Args:
        text (str): Texte à analyser
        
    Returns:
        str: Code langue ('fr' ou 'en')
    """
    if not text:
        return 'fr'  # Par défaut français
    
    text_lower = text.lower()
    
    # Compter les mots-clés par langue
    scores = {}
    for lang, keywords in LANGUAGE_KEYWORDS.items():
        score = sum(1 for keyword in keywords if keyword in text_lower)
        scores[lang] = score
    
    # Retourner la langue avec le plus de mots-clés
    detected_lang = max(scores, key=scores.get)
    
    # Si aucun mot-clé trouvé, par défaut français
    if scores[detected_lang] == 0:
        return 'fr'
    
    return detected_lang


def detect_language_advanced(text):
    """
    Détection avancée avec langdetect
    
    Args:
        text (str): Texte à analyser
        
    Returns:
        str: Code langue ('fr' ou 'en')
    """
    if not LANGDETECT_AVAILABLE:
        return detect_language_basic(text)
    
    try:
        # Utiliser langdetect pour une meilleure précision
        detected = detect(text[:5000])  # Limiter pour performance
        
        # Normaliser les codes langue
        if detected.startswith('fr'):
            return 'fr'
        elif detected.startswith('en'):
            return 'en'
        else:
            # Langue non supportée, fallback
            return detect_language_basic(text)
    
    except Exception as e:
        print(f"⚠️ Erreur détection langue : {e}")
        return detect_language_basic(text)


def detect_language(text):
    """
    Détecte la langue d'un texte (choisit automatiquement la meilleure méthode)
    
    Args:
        text (str): Texte du CV
        
    Returns:
        str: Code langue ('fr' ou 'en')
    """
    if LANGDETECT_AVAILABLE:
        return detect_language_advanced(text)
    else:
        return detect_language_basic(text)


def get_spacy_model(language_code):
    """
    Récupère le modèle spaCy approprié
    
    Args:
        language_code (str): Code langue ('fr' ou 'en')
        
    Returns:
        spacy.Language or None: Modèle spaCy chargé
    """
    if not SPACY_AVAILABLE:
        return None
    
    # Retourner le modèle disponible
    if language_code in AVAILABLE_MODELS:
        return AVAILABLE_MODELS[language_code]
    
    # Fallback : essayer français puis anglais
    if 'fr' in AVAILABLE_MODELS:
        return AVAILABLE_MODELS['fr']
    elif 'en' in AVAILABLE_MODELS:
        return AVAILABLE_MODELS['en']
    
    return None


def get_language_name(language_code):
    """
    Retourne le nom complet de la langue
    
    Args:
        language_code (str): Code langue
        
    Returns:
        str: Nom de la langue avec emoji
    """
    names = {
        'fr': '🇫🇷 Français',
        'en': '🇬🇧 English',
    }
    return names.get(language_code, f'🌐 {language_code}')