# -*- coding: utf-8 -*-
{
    'name': 'BioCrowny Manufacturing',
    'version': '19.0.1.0.0',
    'category': 'Manufacturing',
    'summary': 'Detergent & Cleaning Formula Manufacturing with AI-Powered Insights',
    'description': """
        BioCrowny Manufacturing Module
        ===============================
        Comprehensive management system for detergent and cleaning formula manufacturing.

        Features:
        ---------
        * Shipment-based product registration with full traceability
        * Raw material and formula management
        * Production batch tracking
        * AI-powered insights via Google Gemini Pro 2.5
        * Interactive dashboards with KPIs
        * Quality control tracking
        * Customer and supplier management
    """,
    'author': 'BioCrowny',
    'website': 'https://www.biocrowny.com',
    'license': 'LGPL-3',
    'depends': [
        'base',
        'mail',
        'web',
    ],
    'data': [
        # Security (groups must load before access rights)
        'security/security_groups.xml',
        'security/ir.model.access.csv',
        # Data
        'data/sequence_data.xml',
        'data/product_category_data.xml',
        # Views (actions must load before menus that reference them)
        'views/production_batch_views.xml',
        'views/raw_material_views.xml',
        'views/product_formula_views.xml',
        'views/shipment_views.xml',
        'views/quality_control_views.xml',
        'views/customer_views.xml',
        'views/supplier_views.xml',
        'views/dashboard_views.xml',
        'views/ai_assistant_views.xml',
        # Wizards
        'wizard/ai_query_wizard_views.xml',
        # Menus (last, so all actions exist)
        'views/menu_views.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'biocrowny_manufacturing/static/src/css/dashboard.css',
            'biocrowny_manufacturing/static/src/js/dashboard.js',
            'biocrowny_manufacturing/static/src/xml/dashboard_templates.xml',
        ],
    },
    'images': ['static/description/icon.png'],
    'installable': True,
    'application': True,
    'auto_install': False,
}
