# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import api, fields, models

from odoo.addons.sale.models.sale_order import SALE_ORDER_STATE

PAYMENT_STATE_SELECTION = [
    ('not_paid', 'Not Paid'),
    ('in_payment', 'In Payment'),
    ('paid', 'Paid'),
    ('partial', 'Partially Paid'),
    ('reversed', 'Reversed'),
    ('invoicing_legacy', 'Invoicing App Legacy'),
]
class SaleInvoiceCompareReport(models.Model):
    _name = "sale.invoice.compare.report"
    _description = "Sales Invoice Compare Report"
    _auto = False

    currency_id = fields.Many2one(comodel_name='res.currency', compute='_compute_currency_id')

    order_month = fields.Char(string="Order Month")
    invoice_date = fields.Char(string="Invoice Month")
    name = fields.Char(string="Order Number")
    invoice_number = fields.Char(string="Invoice Number")
    team_id = fields.Many2one(comodel_name='crm.team', string="Sales Team")

    amount_total = fields.Monetary(string="Sales Order Amount", readonly=True)
    invoiced_amount = fields.Monetary(string="Invoiced Amount", readonly=True)
    not_invoiced_amount = fields.Monetary(string="Not Invoiced Amount", readonly=True)
    partner_id = fields.Many2one(comodel_name='res.partner', string="Customer")
    payment_state = fields.Selection(
        selection=PAYMENT_STATE_SELECTION,
        string="Payment Status")
    payment_received_amount = fields.Monetary(string="Payment Received", readonly=True)
    outstanding_amount = fields.Monetary(string="Outstanding Amount", readonly=True)

    @api.depends_context('allowed_company_ids')
    def _compute_currency_id(self):
        self.currency_id = self.env.company.currency_id

    def _with_sale(self):
        return ""

    def _select_sale(self):
        select_ = f"""
           m.id AS id,
           m.name as invoice_number,
           TO_CHAR(s.date_order, 'YYYY-MM') AS order_month,
           TO_CHAR(m.invoice_date, 'YYYY-MM') AS invoice_date,
           m.payment_state as payment_state,
           s.name AS name,
           s.team_id AS team_id,
           s.partner_id AS partner_id,
           s.amount_total AS amount_total,
           (s.amount_total - s.amount_to_invoice) AS invoiced_amount,
           s.amount_to_invoice AS not_invoiced_amount,
           cast((CASE WHEN m.payment_state = 'paid' THEN (CASE WHEN m.amount_total IS NULL THEN 0.00 ELSE m.amount_total END) ELSE 0.00 END) as numeric) AS payment_received_amount,
           (s.amount_total - cast((CASE WHEN m.payment_state = 'paid' THEN (CASE WHEN m.amount_total IS NULL THEN 0.00 ELSE m.amount_total END) ELSE 0.00 END) as numeric)) AS outstanding_amount"""

        return select_

    def _from_sale(self):
        return """
            account_move m
            left join account_move_line ml on ml.move_id = m.id
            left join sale_order_line_invoice_rel rel on ml.id = rel.invoice_line_id
            left join sale_order_line l on l.id = rel.order_line_id
            left join sale_order s on s.id = l.order_id
            """

    def _where_sale(self):
        return """
            s.state not in ('draft', 'cancel', 'sent')"""

    def _group_by_sale(self):
        return """m.id, s.date_order, s.name, s.team_id, m.name, s.partner_id, s.amount_total, s.amount_to_invoice"""

    def _query(self):
        with_ = self._with_sale()
        return f"""
            {"WITH" + with_ + "(" if with_ else ""}
            SELECT {self._select_sale()}
            FROM {self._from_sale()}
            WHERE {self._where_sale()}
            GROUP BY {self._group_by_sale()}
            {" order by s.date_order desc)" if with_ else ""}
        """

    @property
    def _table_query(self):
        return self._query()
