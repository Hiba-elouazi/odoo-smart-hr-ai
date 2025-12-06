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
        'data/cron_jobs.xml',
        'views/hr_applicant_comparison_view.xml',
        'views/hr_applicant_views.xml',
        'views/hr_job_views.xml',
        'views/hr_job_stats_view.xml',     
        'views/hr_job_filters_view.xml', 
        'views/hr_dashboard_views.xml', 
        'actions/hr_dashboard_action.xml',
        'actions/hr_job_action.xml', 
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