{
    'name': "Equipment Loan Tracker",
    'summary': "Equipment Loan Tracker",
    'description': """ Peminjaman Alat Kantor""",
    'author': 'Rakha',
    'company': 'Xenna Technology',
    'maintainer': 'Xenna Technology',
    'website': "https://xennatech.com/",
    "license": "AGPL-3",
    'category': 'Education',
    'version': '18.0.1.0.0',
    'depends': ['base', 'portal', 'mail', 'stock', 'account'],
    'data': [
        'security/ir.model.access.csv',
        'views/equipment_loan_report.xml',
        'views/equipment_loan_views.xml',
        'views/loan_status_history_views.xml',
        'views/menu_views.xml',
        'data/cron.xml',
        'data/mail_template.xml',
        'security/security.xml',
        'views/portal_templates.xml',
        
    ],
    'demo': [
    ],
    'installable': True,
    'application': True,
    'auto_install': False,
}

