"""
Module de recommandation automatique des meilleurs candidats
"""

def rank_new_candidates(candidates_data, job_description, job_skills):
    """
    Classe les nouveaux candidats par score de matching
    
    Args:
        candidates_data (list): Liste de dicts avec 'id', 'name', 'extracted_skills'
        job_description (str): Description de l'offre
        job_skills (list): Compétences requises
        
    Returns:
        list: Top 3 candidats classés par score
    """
    from .matcher import compute_match_score
    
    ranked = []
    
    for candidate in candidates_data:
        # Extraire les compétences
        skills_str = candidate.get('extracted_skills', '')
        if not skills_str or skills_str == 'No skills detected':
            skills = []
        else:
            skills = [s.strip().lower() for s in skills_str.split(',')]
        
        # Calculer le score
        score = compute_match_score(skills, job_description, job_skills)
        
        ranked.append({
            'id': candidate['id'],
            'name': candidate['name'],
            'score': score,
            'skills': skills,
            'email': candidate.get('email', ''),
        })
    
    # Trier par score décroissant
    ranked.sort(key=lambda x: x['score'], reverse=True)
    
    # Retourner le top 3
    return ranked[:3]


def format_recommendation_email(job_name, top_candidates):
    """
    Formate le contenu de l'email de recommandation
    
    Args:
        job_name (str): Nom du poste
        top_candidates (list): Top 3 candidats
        
    Returns:
        str: Contenu HTML de l'email
    """
    html = f"""
    <div style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto;">
        <h2 style="color: #2c3e50;">🎯 Nouveaux candidats recommandés pour : {job_name}</h2>
        <p style="color: #7f8c8d;">Voici les 3 meilleurs profils parmi les nouveaux candidats analysés aujourd'hui :</p>
        
        <div style="margin: 20px 0;">
    """
    
    medals = ['🥇', '🥈', '🥉']
    colors = ['#FFD700', '#C0C0C0', '#CD7F32']
    
    for i, candidate in enumerate(top_candidates):
        score = candidate['score']
        name = candidate['name']
        skills = ', '.join(candidate['skills'][:5]) if candidate['skills'] else 'Aucune compétence détectée'
        
        # Barre de progression
        progress_width = int(score)
        progress_color = '#27ae60' if score >= 70 else '#f39c12' if score >= 40 else '#e74c3c'
        
        html += f"""
        <div style="background: #f8f9fa; padding: 15px; margin: 10px 0; border-left: 4px solid {colors[i]}; border-radius: 5px;">
            <div style="font-size: 18px; font-weight: bold; color: #2c3e50;">
                {medals[i]} {name}
            </div>
            <div style="margin: 10px 0;">
                <div style="color: #7f8c8d; font-size: 14px; margin-bottom: 5px;">
                    Score de matching : {score}/100
                </div>
                <div style="background: #ecf0f1; height: 20px; border-radius: 10px; overflow: hidden;">
                    <div style="background: {progress_color}; width: {progress_width}%; height: 100%; transition: width 0.3s;"></div>
                </div>
            </div>
            <div style="color: #7f8c8d; font-size: 13px; margin-top: 10px;">
                <strong>Compétences clés :</strong> {skills}
            </div>
        </div>
        """
    
    html += """
        </div>
        
        <div style="background: #e8f5e9; padding: 15px; border-radius: 5px; margin-top: 20px;">
            <p style="margin: 0; color: #2e7d32; font-size: 14px;">
                💡 <strong>Conseil :</strong> Ces candidats ont été sélectionnés automatiquement par notre IA. 
                Consultez leurs profils complets dans Odoo pour prendre votre décision.
            </p>
        </div>
        
        <div style="text-align: center; margin-top: 30px; padding-top: 20px; border-top: 1px solid #ecf0f1;">
            <p style="color: #95a5a6; font-size: 12px;">
                Email automatique généré par Smart HR Recruitment 🤖
            </p>
        </div>
    </div>
    """
    
    return html