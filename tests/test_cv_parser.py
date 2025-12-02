"""
Tests unitaires pour le CV Parser
"""

import sys
from pathlib import Path

# Ajouter le chemin du projet
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from ai.cv_parser import CVParser
from ai.matcher import compute_match_score, get_priority_level

def test_cv_parser():
    """Test basique du parser"""
    print("🧪 Test 1: Initialisation du parser")
    parser = CVParser()
    print(f"✅ Parser initialisé avec {len(parser.skills)} compétences")
    
    print("\n🧪 Test 2: Nettoyage de texte")
    text = "Python   DJANGO   machine-learning  SQL"
    cleaned = parser.clean_text(text)
    print(f"Texte original: {text}")
    print(f"Texte nettoyé: {cleaned}")
    
    print("\n🧪 Test 3: Extraction de compétences")
    sample_text = """
    Développeur Full Stack avec 5 ans d'expérience.
    Compétences: Python, Django, React, JavaScript, SQL, PostgreSQL, Docker, Git
    Expérience en Machine Learning et NLP.
    """
    skills = parser.extract_skills(sample_text)
    print(f"Compétences extraites: {skills}")
    print(f"✅ {len(skills)} compétences trouvées")
    
    print("\n🧪 Test 4: Calcul de score de matching")
    cv_skills = ['python', 'django', 'sql', 'docker', 'git']
    job_desc = "Recherche développeur Python avec expérience Django et Docker"
    job_skills = ['python', 'django', 'docker', 'kubernetes']
    
    score = compute_match_score(cv_skills, job_desc, job_skills)
    priority = get_priority_level(score)
    
    print(f"CV Skills: {cv_skills}")
    print(f"Job Skills: {job_skills}")
    print(f"Score: {score}/100")
    print(f"Priorité: {priority}")
    
    print("\n✅ Tous les tests sont passés!")

if __name__ == "__main__":
    test_cv_parser()