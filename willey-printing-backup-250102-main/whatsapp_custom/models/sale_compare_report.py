# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import api, fields, models

from odoo.addons.sale.models.sale_order import SALE_ORDER_STATE


class SaleCompareReport(models.Model):
    _name = "sale.compare.report"
    _description = "Sales Compare Report"
    _auto = False

    currency_id = fields.Many2one(comodel_name='res.currency', compute='_compute_currency_id')
    name = fields.Char(string="Order Number")
    team_id = fields.Many2one(comodel_name='crm.team', string="Sales Team")
    partner_id = fields.Many2one(comodel_name='res.partner', string="Customer")

    order_month = fields.Char(string="Order Month")

    quotation_amount = fields.Monetary(string="Quotation Amount", readonly=True)
    amount_total = fields.Monetary(string="Sales Order Amount", readonly=True)
    cost = fields.Monetary(string="Cost Estimation", readonly=True)
    profit = fields.Monetary(string="Gross Profit", readonly=True)
    profits = fields.Float(string="Percentage of Gross Profit ", readonly=True, digits=(2, '%'))
    profits_str = fields.Char(string="Percentage of Gross Profit ", compute='_compute_profits_str')
    job_description = fields.Text(string="Job Description", compute='_compute_job_description')

    _export = [
        ('name', 'Order Number'),
        ('team_id', 'Sales Team'),
        ('order_month', 'Order Month'),
        ('quotation_amount', 'Quotation Amount'),
        ('amount_total', 'Sales Order Amount'),
        ('cost', 'Cost'),
        ('profit', 'Gross Profit'),
        ('profits_str', 'Percentage of Gross Profit '),
        # 定义其他需要导出的字段
    ]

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
            record.job_description = '\n'.join(names)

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
            s.partner_id AS partner_id,
            s.amount_total AS quotation_amount,
            s.amount_total AS amount_total,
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
        return """
            s.state not in ('draft', 'cancel', 'sent') and s.amount_total > 0"""

    def _group_by_sale(self):
        return """
            s.id order by s.date_order desc"""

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
        return self._query()
