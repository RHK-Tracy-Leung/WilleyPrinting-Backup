{
    'name': "WhatsappCustom",  # 模块的名称
    'depends': ['base', 'mail', 'whatsapp', 'sale'],
    'data': [
        'data/crm_checklist_data.xml',
        'views/job_report.xml',
        'views/sale_compare_report.xml',
        'views/sale_compare_report_menu.xml',
    ],  # 这是在模块安装或升级时需加载数据文件的相对路径列表。这些路径相对于模块的根目录。通常，这些是XML和CSV文件，但也可以使用YAML格式的数据文件
    'assets': {
        'web.assets_backend': [
            'whatsapp_custom/static/src/css/theme.css',
            'whatsapp_custom/static/src/components/**/*',
        ]
    },
    'models': [
        {
            'model': 'sale.order',
            'custom': True,
            'inherit': 'sale.order',
            'file': 'models/sale_order.py',
        },
        {
            'model': 'crm.lead',
            'custom': True,
            'inherit': 'crm.lead',
            'file': 'models/crm_lead.py',
        },
        {
            'model': 'mail.compose.message',
            'custom': True,
            'inherit': 'mail.compose.message',
            'file': 'models/mail_compose_message.py',
        },
        {
            'model': 'whatsapp.composer',
            'custom': True,
            'inherit': 'whatsapp.composer',
            'file': 'models/whatsapp_composer.py',
        },
        {
            'model': 'crm.checklist',
            'custom': False,
            'file': 'models/crm_checklist.py',
        },
        {
            'model': 'sale.order.template',
            'custom': False,
            'file': 'models/sale_order_template.py',
        },
        {
            'model': 'sale.order.line',
            'custom': True,
            'inherit': 'sale.order.line',
            'file': 'models/sale_order_line.py',
        },
        {
            'model': 'account.move',
            'custom': True,
            'inherit': 'account.move',
            'file': 'models/account_move.py',
        },
        {
            'model': 'account.move.line',
            'custom': True,
            'inherit': 'account.move.line',
            'file': 'models/account_move.py',
        },
        {
            'model': 'sale.compare.report',
            'custom': False,
            'file': 'models/sale_compare_report.py',
        },
        {
            'model': 'sale.invoice.compare.report',
            'custom': False,
            'file': 'models/sale_invoice_compare_report.py',
        },
        {
            'model': 'product.template',
            'custom': True,
            'inherit': 'product.template',
            'file': 'models/product_template.py',
        },
        {
            'model': 'job.report',
            'custom': False,
            'file': 'models/job_report.py',
        },
        {
            'model': 'hr.attendance',
            'custom': True,
            'inherit': 'hr.attendance',
            'file': 'models/hr_attendance.py',
        },
        {
            'model': 'purchase.order',
            'custom': True,
            'inherit': 'purchase.order',
            'file': 'models/purchase_order.py',
        },
    ],
    'installable': True,  # 若为True（默认值），表示该模块可以进行安装。
    'application': True,  # 如果为True，模块作为应用列出。通常这用于一个功能区的中心模块。
    'auto_install': True,  # 若为True，表示这是一个*胶水*模块，在它所有的依赖模块安装后会被自动安装。
}
