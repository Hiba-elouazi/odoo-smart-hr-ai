# ai/stats_engine.py

def compute_diversity_stats(candidates):
    """
    Calcule des indicateurs de base sur les candidats recommandés.
    """
    total = len(candidates)
    if total == 0:
        return {
            'total_candidates': 0,
            'high_priority': 0,
            'medium_priority': 0,
            'low_priority': 0,
            'avg_score': 0.0
        }

    high = len([c for c in candidates if c['matching_priority'] == 'high'])
    medium = len([c for c in candidates if c['matching_priority'] == 'medium'])
    low = len([c for c in candidates if c['matching_priority'] == 'low'])
    avg_score = round(sum(c['matching_score'] for c in candidates) / total, 2)

    return {
        'total_candidates': total,
        'high_priority': high,
        'medium_priority': medium,
        'low_priority': low,
        'avg_score': avg_score
    }