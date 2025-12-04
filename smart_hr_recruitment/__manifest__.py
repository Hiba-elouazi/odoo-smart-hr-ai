{
    'name': 'Smart HR Recruitment with AI',
    'version': '17.0.1.0.0',
    'category': 'Human Resources',
    'summary': 'AI-powered CV analysis and candidate recommendation',
    'description': """
        Smart HR Recruitment System
        ============================
        
        Features:
        ---------
        * Automatic CV parsing and skill extraction
        * AI-based matching score between CV and job offers
        * Candidate recommendation system
        * HR statistics and insights
        
        Developed by: Personne 1 & Personne 2
    """,
    'author': 'Hiba & Nourhane',
    'website': 'https://github.com/NOURHANE-EHOUARI/odoo-smart-hr-ai',
    'depends': [
        'hr_recruitment',
        'web',
    ],
    'data': [
        'security/ir.model.access.csv',
        'models/hr_applicant.py',
        'models/hr_job.py',
        'views/hr_applicant_views.xml',
        'views/hr_job_views.xml',
        'views/hr_job_stats_view.xml',      # <-- Ton onglet stats
        'views/hr_job_filters_view.xml',    # <-- Ajoute cette ligne
        'tests/test_hr_applicant.py',
    ],
    'external_dependencies': {
        'python': [
            'pdfplumber',
            'PyPDF2',
            'spacy',
            'sklearn',
        ],
    },
    'installable': True,
    'application': False,
    'auto_install': False,
    'license': 'LGPL-3',
}