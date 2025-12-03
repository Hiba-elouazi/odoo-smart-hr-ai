# Odoo Smart HR – Recrutement intelligent avec IA

Module Odoo qui intègre le NLP pour :
- Analyser les CVs (Personne 1)
- Recommander les meilleurs candidats + stats RH (Personne 2)

## Installation
1. Cloner ce dépôt dans le dossier `addons` d'Odoo.
2. Installer les dépendances : `pip install -r requirements.txt`
3. Télécharger le modèle spaCy : `python -m spacy download fr_core_news_sm`
4. Redémarrer Odoo et installer le module `smart_hr_recruitment`.