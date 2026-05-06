# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import api, fields, models, _
from ast import literal_eval
from odoo.addons.whatsapp.tools import phone_validation as wa_phone_validation
from bs4 import BeautifulSoup
import html
from odoo.tools.misc import clean_context, formatLang
from odoo.exceptions import UserError

import logging
_logger = logging.getLogger(__name__)

class SaleOrder(models.Model):
    _inherit = 'sale.order'
    sync_to_project = fields.Boolean('Sync To Project', default=True)
    amount_discount = fields.Monetary(string="Discount", store=True)
    invoice_date = fields.Datetime(
        string="Invoice Date", compute='_get_invoice_date', store=True)
    quotation_date = fields.Datetime(
        string="Quotation Date", store=True,
        default=fields.Datetime.now)
    job_no = fields.Char(string="Job No", store=True)
    attention = fields.Char(string="Attention", store=True)
    version_no = fields.Char(string="Version No", store=True)
    cost_estimation = fields.Monetary(string="Cost Estimation", store=True, readonly=True, compute='_compute_cost_estimation')
    cost_estimates_line_ids = fields.One2many('cost.estimates.line', 'order_id', string='Cost Estimates Lines')
    amount_total = fields.Monetary(string="Total", store=True, compute='_compute_amounts', tracking=4)
    name = fields.Char(
        string="Order Reference",
        required=False, copy=False, readonly=False,
        index='trigram',
        default=lambda self: _('New'))

    def action_confirm(self):
        super().action_confirm()
        if self.quotation_date:
            self.date_order = self.quotation_date

    @api.model_create_multi
    def create(self, vals_list):
        orders = super().create(vals_list)
        for order in orders:
            _logger.info('********amount_total: %s', order.amount_untaxed + order.amount_tax - order.amount_discount)
            order.amount_total = order.amount_untaxed + order.amount_tax - order.amount_discount
        return orders

    @api.depends('cost_estimates_line_ids')
    def _compute_cost_estimation(self):
        for order in self:
            cost_estimation = 0.0
            if order.cost_estimates_line_ids:
                for cost_estimates_line in order.cost_estimates_line_ids:
                    cost_estimation = cost_estimation + cost_estimates_line.cost
            order.cost_estimation = cost_estimation

    @api.model
    def action_to_page(self, param):
        return {
            'type': 'ir.actions.act_url',
            'url': 'https://api.whatsapp.com/send?l=&phone=' + '123' + '&text=2333',
            'target': 'new',
        }
    def action_quotation_send_order(self):
        """ Opens a wizard to compose an email, with relevant mail template loaded by default """
        self.ensure_one()
        self._portal_ensure_token()
        self.order_line._validate_analytic_distribution()
        lang = self.env.context.get('lang')
        mail_template = self._find_mail_template()
        if mail_template and mail_template.lang:
            lang = mail_template._render_lang(self.ids)[self.id]
        ctx = {
            'default_model': 'sale.order',
            'default_res_ids': self.ids,
            'default_template_id': 30,
            'default_composition_mode': 'comment',
            'mark_so_as_sent': True,
            'default_email_layout_xmlid': 'mail.mail_notification_layout_with_responsible_signature',
            'proforma': self.env.context.get('proforma', False),
            'force_email': True,
            'model_description': self.with_context(lang=lang).type_name,
            'popup_type': 'whatsapp'
        }
        return {
            'type': 'ir.actions.act_window',
            'view_mode': 'form',
            'res_model': 'mail.compose.message',
            'views': [(False, 'form')],
            'view_id': False,
            'target': 'new',
            'context': ctx,
        }
    
    def action_quotation_send(self):
        self.ensure_one()
        self._portal_ensure_token()
        self.order_line._validate_analytic_distribution()
        lang = self.env.context.get('lang')
        mail_template = self._find_mail_template()
        if mail_template and mail_template.lang:
            lang = mail_template._render_lang(self.ids)[self.id]

        ctx = {
            'default_model': 'sale.order',
            'default_res_ids': self.ids,
            'default_template_id': 41,
            'default_composition_mode': 'comment',
            'mark_so_as_sent': True,
            'default_email_layout_xmlid': 'mail.mail_notification_layout_with_responsible_signature',
            'proforma': self.env.context.get('proforma', False),
            'force_email': True,
            'model_description': self.with_context(lang=lang).type_name,
            'popup_type': 'email',
        }
        return {
            'type': 'ir.actions.act_window',
            'view_mode': 'form',
            'res_model': 'mail.compose.message',
            'views': [(False, 'form')],
            'view_id': False,
            'target': 'new',
            'context': ctx,
        }

    
    @api.depends('order_line.price_subtotal', 'order_line.price_tax', 'order_line.price_total', 'amount_discount')
    def _compute_amounts(self):
        """Compute the total amounts of the SO."""
        for order in self:
            order_lines = order.order_line.filtered(lambda x: not x.display_type)

            if order.company_id.tax_calculation_rounding_method == 'round_globally':
                tax_results = self.env['account.tax']._compute_taxes([
                    line._convert_to_tax_base_line_dict()
                    for line in order_lines
                ])
                totals = tax_results['totals']
                amount_untaxed = totals.get(order.currency_id, {}).get('amount_untaxed', 0.0)
                amount_tax = totals.get(order.currency_id, {}).get('amount_tax', 0.0)
            else:
                amount_untaxed = sum(order_lines.mapped('price_subtotal'))
                amount_tax = sum(order_lines.mapped('price_tax'))

            order.amount_untaxed = amount_untaxed
            order.amount_tax = amount_tax
            _logger.info('---------amount_total: %s', order.amount_untaxed + order.amount_tax - order.amount_discount)
            order.amount_total = order.amount_untaxed + order.amount_tax - order.amount_discount

    @api.depends_context('lang')
    @api.depends('order_line.tax_id', 'order_line.price_unit', 'amount_total', 'amount_untaxed', 'currency_id', 'amount_discount')
    def _compute_tax_totals(self):
        super()._compute_tax_totals()
        for order in self:
            order.tax_totals['amount_total'] = order.tax_totals['amount_total'] - order.amount_discount
            order.tax_totals['amount_untaxed'] = order.tax_totals['amount_untaxed'] - order.amount_discount
            order.tax_totals['formatted_amount_total'] = formatLang(self.env, order.tax_totals['amount_total'], currency_obj=order.currency_id or order.company_id.currency_id)
            order.tax_totals['formatted_amount_untaxed'] = formatLang(self.env, order.tax_totals['amount_untaxed'], currency_obj=order.currency_id or order.company_id.currency_id)

    @api.depends('invoice_ids')
    def _get_invoice_date(self):
        for order in self:
            valid_invoices = order.invoice_ids.filtered(lambda inv: inv.invoice_date)
            if valid_invoices:
                order.invoice_date = valid_invoices.sorted(key='invoice_date', reverse=True)[0].invoice_date
            else:
                order.invoice_date = None

class CostEstimatesLine(models.Model):
    _name = 'cost.estimates.line'

    order_id = fields.Many2one('sale.order', string='Sales Order', ondelete='cascade')

    currency_id = fields.Many2one(comodel_name='res.currency', compute='_compute_currency_id')

    supplier = fields.Char(string="Supplier", store=True)

    supplier_id = fields.Many2one(comodel_name='res.partner', string="Supplier", store=True)

    cost_estimation_description = fields.Char(string="Cost Estimation Description", store=True)

    cost = fields.Monetary(string="Cost", store=True)

    @api.depends_context('allowed_company_ids')
    def _compute_currency_id(self):
        self.currency_id = self.env.company.currency_id
