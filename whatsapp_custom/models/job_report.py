# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import api, fields, models

from odoo.addons.sale.models.sale_order import SALE_ORDER_STATE
from itertools import groupby

import logging

_logger = logging.getLogger(__name__)

SALE_ORDER_STATE = [
    ('draft', "Quotation"),
    ('quotation_sent', "Quotation Sent"),
    ('sale', "Sales Order"),
    ('cancel', "Cancelled"),
]
INVOICE_STATUS = [
    ('upselling', 'Upselling Opportunity'),
    ('invoiced', 'Fully Invoiced'),
    ('to invoice', 'To Invoice'),
    ('no', 'Nothing to Invoice')
]
STATUS = [
    ('pending', "In Progress"),
    ('completed', "Completed"),
    ('cancel', "Cancelled"),
]
class JobReport(models.Model):
    _name = "job.report"
    _description = "Job Report"
    _auto = False

    currency_id = fields.Many2one(comodel_name='res.currency', compute='_compute_currency_id')
    order_month = fields.Char(string="Order Month")
    name = fields.Char(string="Quotation No")
    team_id = fields.Many2one(comodel_name='crm.team', string="Sales Team")
    user_id = fields.Many2one(comodel_name='res.users', string="Sales")
    partner_id = fields.Many2one(comodel_name='res.partner', string="Customer")

    quotation_amount = fields.Monetary(string="Quotation Amount", readonly=True)
    amount_total = fields.Monetary(string="Amount", readonly=True)
    state = fields.Selection(selection=SALE_ORDER_STATE,string="Stage")
    invoice_status = fields.Selection(selection=INVOICE_STATUS,string="Invoice Status")
    status = fields.Selection(selection=STATUS,string="Status")
    job_description = fields.Text(string="Job Description", compute='_compute_job_description')
    cost = fields.Monetary(string="Cost Estimation", readonly=True)
    profit = fields.Monetary(string="Gross Profit", readonly=True)
    profits = fields.Float(string="Percentage of Gross Profit ", readonly=True, digits=(2, '%'))
    profits_str = fields.Char(string="Percentage of Gross Profit ", compute='_compute_profits_str')

    @api.depends('profits')
    def _compute_profits_str(self):
        for record in self:
            record.profits_str = '%.2f%%' % (record.profits * 100) if record.profits is not False else False

    @api.depends_context('allowed_company_ids')
    def _compute_currency_id(self):
        self.currency_id = self.env.company.currency_id

    @api.depends('name')
    def _compute_job_description(self):
        for record in self:
            order = self.env['sale.order'].browse(record.id)
            names = []
            for line in order.order_line:
                names.append(line.name)
            record.job_description = order.x_job_desc

    @api.depends('state', 'invoice_status')
    def _compute_status(self):
        for record in self:
            if record.state == 'cancel':
                record.status = 'cancel'
            else:
                if record.invoice_status == 'invoiced':
                    record.status = 'completed'
                else:
                    record.status = 'pending'

    @api.depends('profits')
    def _compute_profits_str(self):
        for record in self:
            record.profits_str = '%.2f%%' % (record.profits * 100) if record.profits is not False else False

    def _with_sale(self):
        return ""

    def _select_sale(self):
        select_ = f"""
            s.id AS id,
            TO_CHAR(s.date_order, 'YYYY-MM') AS order_month,
            s.name AS name,
            s.team_id AS team_id,
            s.user_id AS user_id,
            s.partner_id AS partner_id,
            s.amount_total AS quotation_amount,
            s.amount_total AS amount_total,
            (case when s.state = 'sent' THEN 'quotation_sent' ELSE s.state END) AS state,
            CASE 
            WHEN s.state = 'cancel' THEN 'cancel'
            WHEN s.invoice_status = 'invoiced' THEN 'completed'
            ELSE 'pending' END AS status,
            s.invoice_status AS invoice_status,
            (SUM(l.product_uom_qty * (CASE WHEN p.product_standard_price IS NOT NULL THEN p.product_standard_price ELSE 0 END)) + s.cost_estimation) AS cost,
            (s.amount_total - (SUM(l.product_uom_qty * (CASE WHEN p.product_standard_price IS NOT NULL THEN p.product_standard_price ELSE 0 END)) + s.cost_estimation)) AS profit,
            trunc(cast((s.amount_total - (SUM(l.product_uom_qty * (CASE WHEN p.product_standard_price IS NOT NULL THEN p.product_standard_price ELSE 0 END)) + s.cost_estimation)) / s.amount_total as numeric), 4) AS profits"""

        return select_

    def _from_sale(self):
        return """
            sale_order s
            LEFT JOIN sale_order_line l on s.id = l.order_id
            LEFT JOIN product_product pp on l.product_id = pp.id
            LEFT JOIN product_template p on p.id = pp.product_tmpl_id
            """

    def _where_sale(self):
        return """s.amount_total > 0"""

    def _group_by_sale(self):
        return """s.id order by s.name asc"""

    def _query(self):
        with_ = self._with_sale()
        return f"""
            {"WITH" + with_ + "(" if with_ else ""}
            SELECT {self._select_sale()}
            FROM {self._from_sale()}
            WHERE {self._where_sale()}
            GROUP BY {self._group_by_sale()}
            {")" if with_ else ""}
        """

    @property
    def _table_query(self):
        allowed_company_ids = self.env.context.get('allowed_company_ids')
        company_filter = "1=1"
        if allowed_company_ids:
            company_filter = f"s.company_id IN ({','.join(map(str, allowed_company_ids))})"
        original_where_clause = self._where_sale()
        final_where_clause = f"{original_where_clause} AND {company_filter}"
        with_ = self._with_sale()
        group_by_clause = self._group_by_sale()

        return f"""
            {"WITH" + with_ + "(" if with_ else ""}
            SELECT {self._select_sale()}
            FROM {self._from_sale()}
            WHERE {final_where_clause}
            GROUP BY {group_by_clause}
            {")" if with_ else ""}
        """

    @api.model
    def web_search_read(self, domain, specification, offset=0, limit=None, order=None, count_limit=None):
        data = super().web_search_read(domain, specification, offset=offset, limit=limit, order=order, count_limit=count_limit)
        _logger.info('......job_report.web_search_read: %s', data)
        # 对data进行处理
        # new_datas = sorted(data['records'], key=lambda x: (x['order_month']), reverse=True)
        # sorted_datas = []
        # for key, group in groupby(new_datas, lambda x: x['order_month']):
        #     group_datas = sorted(list(group), key=lambda x: (x['state'], x['status']))
        #     for item in group_datas:
        #         sorted_datas.append(item)
        # data['records'] = sorted_datas
        return data

    @api.model
    def export_data(self, fields_to_export):
        # 自定义导出逻辑
        data = super().export_data(fields_to_export)
        # 对data进行处理
        # new_datas = sorted(data['datas'], key=lambda x: (x[0]), reverse=True)
        # _logger.info('......job_report.new_datas: %s', new_datas)
        # sorted_datas = []
        # for key, group in groupby(new_datas, lambda x: x[0]):
        #     group_datas = sorted(list(group), key=lambda x: (x[1], x[6]))
        #     for item in group_datas:
        #         sorted_datas.append(item)
        # _logger.info('......job_report.export_sorted_datas: %s', sorted_datas)
        # data['datas'] = sorted_datas
        return data

    
