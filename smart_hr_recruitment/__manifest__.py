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
        'models/hr_dashboard.py',
        'models/hr_applicant_comparison.py',
        'views/hr_applicant_views.xml',
        'views/hr_job_views.xml',
        'views/hr_job_stats_view.xml',     
        'views/hr_job_filters_view.xml', 
        'views/hr_dashboard_views.xml',
        'views/hr_applicant_comparison_view.xml',  
        'actions/hr_dashboard_action.xml',
        'actions/hr_job_action.xml',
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
    'application': True,
    'auto_install': False,
    'license': 'LGPL-3',
}