# -*- coding: utf-8 -*-
# Part of UpriseCode. See LICENSE file for full copyright and licensing details.

{
    'name': 'Projects from CRM',
    'version': '17.0.1.0.0',
    'depends': ['crm', 'project', 'sale_project'],
    'author': 'Uprise Code',
    'category': 'Sales/CRM',
    'description': """
    Insert a new button in leads form header to create a project
    """,
    'data': [
        'views/views_crm_lead.xml'
    ],
    'installable': True,
    'auto_install': False,
    'license': 'OPL-1',
    'images': ['static/description/banner.jpg'],
    'support': 'uprise.code@gmail.com',
}