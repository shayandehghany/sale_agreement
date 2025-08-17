# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.
{
    'name': 'sale agreement',
    'version': '1.0',
    'summary': 'create a sale agreement',
    'sequence': 0,
    'description': '''sale agreement management''',
    'category': 'Productivity',
    'website': 'https://www.odoo.com/page/billing',
    'license': 'LGPL-3',
    'depends': ['base',
                'mail',
                'contacts',
                'sale',
                ],
    'data': [
        'data/ir_sequence_data.xml',
        'views/sale_agreement_view.xml',
        'views/res_config_settings_view.xml',
        'views/sale_order_view.xml',
        'report/sale_agreement_template.xml',
        'report/sale_agreement_report.xml'

    ],
    'demo': [],
    'qweb': [],
    'installable': True,
    'application': True,
    'auto_install': False,

}
