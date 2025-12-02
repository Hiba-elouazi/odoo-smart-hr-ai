import os

def load_skills(file_name='default_skills.txt'):
    path = os.path.join(os.path.dirname(__file__), file_name)
    with open(path, 'r', encoding='utf-8') as f:
        return set(skill.strip().lower() for skill in f if skill.strip())