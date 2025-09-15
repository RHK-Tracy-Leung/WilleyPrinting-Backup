# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from contextlib import ExitStack, contextmanager
from odoo import api, fields, models, _
from ast import literal_eval
from odoo.addons.whatsapp.tools import phone_validation as wa_phone_validation
from bs4 import BeautifulSoup
import html
from odoo.tools.misc import clean_context, formatLang
from odoo.exceptions import ValidationError, UserError

import logging
_logger = logging.getLogger(__name__)

class AccountMove(models.Model):
    _inherit = 'account.move'

    amount_discount = fields.Monetary(string="Discount", store=True, compute='_compute_amount_discount')
    job_no = fields.Char(string="Job No", store=True, compute='_compute_job_no')
    attention = fields.Char(string="Attention", store=True, compute='_compute_attention')
    version_no = fields.Char(string="Version No", store=True, compute='_compute_version_no')
    total_in_currency = fields.Monetary(string="Total in Currency", store=True, compute='_compute_amount')
    cost_estimation = fields.Monetary(string="Cost Estimation", store=True, compute='_compute_cost_estimation')

    @api.depends('move_type', 'line_ids.amount_residual')
    def _compute_payments_widget_reconciled_info(self):
        for move in self:
            payments_widget_vals = {'title': _('Less Payment'), 'outstanding': False, 'content': []}

            if move.state == 'posted' and move.is_invoice(include_receipts=True):
                reconciled_vals = []
                reconciled_partials = move.sudo()._get_all_reconciled_invoice_partials()
                for reconciled_partial in reconciled_partials:
                    counterpart_line = reconciled_partial['aml']
                    if counterpart_line.move_id.ref:
                        reconciliation_ref = '%s (%s)' % (counterpart_line.move_id.name, counterpart_line.move_id.ref)
                    else:
                        reconciliation_ref = counterpart_line.move_id.name
                    if counterpart_line.amount_currency and counterpart_line.currency_id != counterpart_line.company_id.currency_id:
                        foreign_currency = counterpart_line.currency_id
                    else:
                        foreign_currency = False

                    reconciled_vals.append({
                        'name': counterpart_line.name,
                        'journal_name': counterpart_line.journal_id.name,
                        'company_name': counterpart_line.journal_id.company_id.name if counterpart_line.journal_id.company_id != move.company_id else False,
                        'amount': reconciled_partial['amount'] - move.amount_discount,
                        'currency_id': move.company_id.currency_id.id if reconciled_partial['is_exchange'] else reconciled_partial['currency'].id,
                        'date': counterpart_line.date,
                        'partial_id': reconciled_partial['partial_id'],
                        'account_payment_id': counterpart_line.payment_id.id,
                        'payment_method_name': counterpart_line.payment_id.payment_method_line_id.name,
                        'move_id': counterpart_line.move_id.id,
                        'ref': reconciliation_ref,
                        # these are necessary for the views to change depending on the values
                        'is_exchange': reconciled_partial['is_exchange'],
                        'amount_company_currency': formatLang(self.env, abs(counterpart_line.balance), currency_obj=counterpart_line.company_id.currency_id),
                        'amount_foreign_currency': foreign_currency and formatLang(self.env, abs(counterpart_line.amount_currency), currency_obj=foreign_currency)
                    })
                payments_widget_vals['content'] = reconciled_vals

            if payments_widget_vals['content']:
                move.invoice_payments_widget = payments_widget_vals
            else:
                move.invoice_payments_widget = False
    
    @contextmanager
    def _check_balanced(self, container):
        ''' Assert the move is fully balanced debit = credit.
        An error is raised if it's not the case.
        '''
        with self._disable_recursion(container, 'check_move_validity', default=True, target=False) as disabled:
            yield
            if disabled:
                return

        # unbalanced_moves = self._get_unbalanced_moves(container)
        # if unbalanced_moves:
        #     error_msg = _("An error has occurred.")
        #     for move_id, sum_debit, sum_credit in unbalanced_moves:
        #         move = self.browse(move_id)
        #         error_msg += _(
        #             "\n\n"
        #             "The move (%s) is not balanced.\n"
        #             "The total of debits equals %s and the total of credits equals %s.\n"
        #             "You might want to specify a default account on journal \"%s\" to automatically balance each move.",
        #             move.display_name,
        #             format_amount(self.env, sum_debit, move.company_id.currency_id),
        #             format_amount(self.env, sum_credit, move.company_id.currency_id),
        #             move.journal_id.name)
        #     raise UserError(error_msg)

    @api.depends(
        'line_ids.matched_debit_ids.debit_move_id.move_id.payment_id.is_matched',
        'line_ids.matched_debit_ids.debit_move_id.move_id.line_ids.amount_residual',
        'line_ids.matched_debit_ids.debit_move_id.move_id.line_ids.amount_residual_currency',
        'line_ids.matched_credit_ids.credit_move_id.move_id.payment_id.is_matched',
        'line_ids.matched_credit_ids.credit_move_id.move_id.line_ids.amount_residual',
        'line_ids.matched_credit_ids.credit_move_id.move_id.line_ids.amount_residual_currency',
        'line_ids.balance',
        'line_ids.currency_id',
        'line_ids.amount_currency',
        'line_ids.amount_residual',
        'line_ids.amount_residual_currency',
        'line_ids.payment_id.state',
        'line_ids.full_reconcile_id',
        'state',
        'amount_discount')
    def _compute_amount(self):
        super()._compute_amount()
        for move in self:
            move.amount_untaxed = move.amount_untaxed - move.amount_discount
            move.amount_tax = move.amount_tax - move.amount_discount
            move.amount_total = move.amount_total - move.amount_discount
            if move.amount_residual > 0:
                move.amount_residual = move.amount_residual - move.amount_discount
            if move.amount_residual < 0:
                move.amount_residual = -move.amount_residual - move.amount_discount
            move.amount_untaxed_signed = move.amount_untaxed_signed - move.amount_discount
            move.amount_tax_signed = move.amount_tax_signed - move.amount_discount
            move.total_in_currency = move.amount_total

    @api.depends_context('lang')
    @api.depends(
        'invoice_line_ids.currency_rate',
        'invoice_line_ids.tax_base_amount',
        'invoice_line_ids.tax_line_id',
        'invoice_line_ids.price_total',
        'invoice_line_ids.price_subtotal',
        'invoice_payment_term_id',
        'partner_id',
        'currency_id',
        'amount_discount'
    )
    def _compute_tax_totals(self):
        super()._compute_tax_totals()
        for move in self:
            if move.tax_totals is not False:
                move.tax_totals['amount_total'] = move.tax_totals['amount_total'] - move.amount_discount
                move.tax_totals['amount_untaxed'] = move.tax_totals['amount_untaxed'] - move.amount_discount
                move.tax_totals['formatted_amount_total'] = formatLang(self.env, move.tax_totals['amount_total'], currency_obj=move.currency_id)
                move.tax_totals['formatted_amount_untaxed'] = formatLang(self.env, move.tax_totals['amount_untaxed'], currency_obj=move.currency_id)

    @api.depends('line_ids')
    def _compute_amount_discount(self):
        for move in self:
            if move.line_ids and move.line_ids[0].sale_line_ids:
                move.amount_discount = move.line_ids[0].sale_line_ids.order_id.amount_discount

    @api.depends('line_ids')
    def _compute_job_no(self):
        for move in self:
            if move.line_ids and move.line_ids[0].sale_line_ids:
                move.job_no = move.line_ids[0].sale_line_ids.order_id.job_no

    @api.depends('line_ids')
    def _compute_attention(self):
        for move in self:
            if move.line_ids and move.line_ids[0].sale_line_ids:
                move.attention = move.line_ids[0].sale_line_ids.order_id.attention

    @api.depends('line_ids')
    def _compute_version_no(self):
        for move in self:
            if move.line_ids and move.line_ids[0].sale_line_ids:
                move.version_no = move.line_ids[0].sale_line_ids.order_id.version_no

    @api.depends('line_ids')
    def _compute_cost_estimation(self):
        for move in self:
            if move.line_ids and move.line_ids[0].sale_line_ids:
                move.cost_estimation = move.line_ids[0].sale_line_ids.order_id.cost_estimation

    @api.model_create_multi
    def create(self, vals_list):
        moves = super().create(vals_list)
        for move in moves:
            if move.amount_discount > 0:
                self.env['account.move.line'].create([{
                    'move_id': move.id,
                    'account_id': 15945,
                    'name': 'Sales Discount',
                    'debit': move.amount_discount,
                    'credit': 0
                }])
        return moves

class AccountMoveLine(models.Model):
    _inherit = 'account.move.line'

    def _compute_account_id(self):
        super()._compute_account_id()
        for line in self:
            if not line.account_id:
                line.account_id = 48
    
    @api.constrains('account_id', 'display_type')
    def _check_payable_receivable(self):
        for line in self:
            account_type = line.account_id.account_type
            if line.move_id.is_sale_document(include_receipts=True):
                if line.display_type == 'product' and account_type == 'asset_receivable':
                    line.account_id = 48
                    account_type = line.account_id.account_type
                if (line.display_type == 'payment_term') ^ (account_type == 'asset_receivable'):
                    _logger.info('------------line.display_type: %s', line.display_type)
                    # raise UserError(_("Any journal item on a receivable account must have a due date and vice versa."))
            if line.move_id.is_purchase_document(include_receipts=True):
                if (line.display_type == 'payment_term') ^ (account_type == 'liability_payable'):
                    raise UserError(_("Any journal item on a payable account must have a due date and vice versa."))

    @contextmanager
    def _sync_invoice(self, container):
        if container['records'].env.context.get('skip_invoice_line_sync'):
            yield
            return  # avoid infinite recursion

        def existing():
            return {
                line: {
                    'amount_currency': line.currency_id.round(line.amount_currency),
                    'balance': line.company_id.currency_id.round(line.balance),
                    'currency_rate': line.currency_rate,
                    'price_subtotal': line.currency_id.round(line.price_subtotal),
                    'move_type': line.move_id.move_type,
                } for line in container['records'].with_context(
                    skip_invoice_line_sync=True,
                ).filtered(lambda l: l.move_id.is_invoice(True))
            }

        def changed(fname):
            return line not in before or before[line][fname] != after[line][fname]

        before = existing()
        yield
        after = existing()
        for line in after:
            if (
                line.display_type == 'product'
                and (not changed('amount_currency') or line not in before)
            ):
                amount_currency = line.move_id.direction_sign * line.currency_id.round(line.price_subtotal)
                if line.amount_currency != amount_currency or line not in before:
                    line.amount_currency = amount_currency
                if line.currency_id == line.company_id.currency_id:
                    line.balance = amount_currency

        after = existing()
        for line in after:
            if (
                (changed('amount_currency') or changed('currency_rate') or changed('move_type'))
                and (not changed('balance') or (line not in before and not line.balance))
            ):
                balance = line.company_id.currency_id.round(line.amount_currency / line.currency_rate)
                line.balance = balance
        # Since this method is called during the sync, inside of `create`/`write`, these fields
        # already have been computed and marked as so. But this method should re-trigger it since
        # it changes the dependencies.
        self.env.add_to_compute(self._fields['debit'], container['records'])
        self.env.add_to_compute(self._fields['credit'], container['records'])
        

    @api.depends('balance', 'move_id.is_storno')
    def _compute_debit_credit(self):
        for line in self:
            if not line.is_storno:
                debit = line.balance if line.balance > 0.0 else 0.0
                credit = -line.balance if line.balance < 0.0 else 0.0
                if line.account_type == 'asset_receivable':
                    if line.debit < debit:
                        line.debit = debit
                        line.credit = credit
                else:
                    line.debit = debit
                    line.credit = credit
            else:
                line.debit = line.balance if line.balance < 0.0 else 0.0
                line.credit = -line.balance if line.balance > 0.0 else 0.0
                if line.account_type == 'asset_receivable':
                    if line.debit < debit:
                        line.debit = debit
                        line.credit = credit
                else:
                    line.debit = debit
                    line.credit = credit

    @api.model_create_multi
    def create(self, vals_list):
        moves = self.env['account.move'].browse({vals['move_id'] for vals in vals_list})
        container = {'records': self}
        move_container = {'records': moves}
        with moves._check_balanced(move_container),\
             moves._sync_dynamic_lines(move_container),\
             self._sync_invoice(container):
            lines = super().create([self._sanitize_vals(vals) for vals in vals_list])
            container['records'] = lines

        for line in lines:
            if line.move_id.state == 'posted':
                line._check_tax_lock_date()

        lines.move_id._synchronize_business_models(['line_ids'])
        lines._check_constrains_account_id_journal_id()
        for line in lines:
            amount_total = 0.0
            amount_discount = 0.0
            if line.move_id.line_ids[0].sale_line_ids.order_id.amount_total:
                amount_total = line.move_id.line_ids[0].sale_line_ids.order_id.amount_total
            if line.move_id.line_ids[0].sale_line_ids.order_id.amount_discount:
                amount_discount = line.move_id.line_ids[0].sale_line_ids.order_id.amount_discount
            if line.account_type == 'asset_receivable' and line.debit + amount_discount == amount_total:
                line.debit = amount_total + amount_discount
                line.credit = amount_total + amount_discount
                line.write({'debit': amount_total + amount_discount})
                line.write({'credit': amount_total + amount_discount})
            if line.account_type == 'asset_receivable' and line.debit - amount_discount == amount_total:
                line.debit = amount_total - amount_discount
                line.credit = amount_total - amount_discount
                line.write({'debit': amount_total - amount_discount})
                line.write({'credit': amount_total - amount_discount})
        return lines
    
    def write(self, vals):
        if not vals:
            return True
        protected_fields = self._get_lock_date_protected_fields()
        account_to_write = self.env['account.account'].browse(vals['account_id']) if 'account_id' in vals else None

        # Check writing a deprecated account.
        if account_to_write and account_to_write.deprecated:
            raise UserError(_('You cannot use a deprecated account.'))

        inalterable_fields = set(self._get_integrity_hash_fields()).union({'inalterable_hash', 'secure_sequence_number'})
        hashed_moves = self.move_id.filtered('inalterable_hash')
        violated_fields = set(vals) & inalterable_fields
        if hashed_moves and violated_fields:
            raise UserError(_(
                "You cannot edit the following fields: %s.\n"
                "The following entries are already hashed:\n%s",
                ', '.join(f['string'] for f in self.fields_get(violated_fields).values()),
                '\n'.join(hashed_moves.mapped('name')),
            ))

        line_to_write = self
        vals = self._sanitize_vals(vals)
        for line in self:
            if not any(self.env['account.move']._field_will_change(line, vals, field_name) for field_name in vals):
                line_to_write -= line
                continue

            if line.parent_state == 'posted':
                if any(key in vals for key in ('tax_ids', 'tax_line_id')):
                    raise UserError(_('You cannot modify the taxes related to a posted journal item, you should reset the journal entry to draft to do so.'))

            # Check the lock date.
            if line.parent_state == 'posted' and any(self.env['account.move']._field_will_change(line, vals, field_name) for field_name in protected_fields['fiscal']):
                line.move_id._check_fiscalyear_lock_date()

            # Check the tax lock date.
            if line.parent_state == 'posted' and any(self.env['account.move']._field_will_change(line, vals, field_name) for field_name in protected_fields['tax']):
                line._check_tax_lock_date()

            # Check the reconciliation.
            if any(self.env['account.move']._field_will_change(line, vals, field_name) for field_name in protected_fields['reconciliation']):
                line._check_reconciliation()

        move_container = {'records': self.move_id}
        with self.move_id._check_balanced(move_container),\
             self.move_id._sync_dynamic_lines(move_container),\
             self._sync_invoice({'records': self}):
            self = line_to_write
            if not self:
                return True
            # Tracking stuff can be skipped for perfs using tracking_disable context key
            if not self.env.context.get('tracking_disable', False):
                # Get all tracked fields (without related fields because these fields must be manage on their own model)
                tracking_fields = []
                for value in vals:
                    field = self._fields[value]
                    if hasattr(field, 'related') and field.related:
                        continue # We don't want to track related field.
                    if hasattr(field, 'tracking') and field.tracking:
                        tracking_fields.append(value)
                ref_fields = self.env['account.move.line'].fields_get(tracking_fields)

                # Get initial values for each line
                move_initial_values = {}
                for line in self.filtered(lambda l: l.move_id.posted_before): # Only lines with posted once move.
                    for field in tracking_fields:
                        # Group initial values by move_id
                        if line.move_id.id not in move_initial_values:
                            move_initial_values[line.move_id.id] = {}
                        move_initial_values[line.move_id.id].update({field: line[field]})

            result = super().write(vals)
            self.move_id._synchronize_business_models(['line_ids'])
            if any(field in vals for field in ['account_id', 'currency_id']):
                self._check_constrains_account_id_journal_id()

            if not self.env.context.get('tracking_disable', False):
                # Log changes to move lines on each move
                for move_id, modified_lines in move_initial_values.items():
                    for line in self.filtered(lambda l: l.move_id.id == move_id):
                        tracking_value_ids = line._mail_track(ref_fields, modified_lines)[1]
                        if tracking_value_ids:
                            msg = _("Journal Item %s updated", line._get_html_link(title=f"#{line.id}"))
                            line.move_id._message_log(
                                body=msg,
                                tracking_value_ids=tracking_value_ids
                            )

        # for line in self:
        #     amount_total = 0.0
        #     amount_discount = 0.0
        #     if line.move_id.line_ids[0].sale_line_ids.order_id.amount_total:
        #         amount_total = line.move_id.line_ids[0].sale_line_ids.order_id.amount_total
        #     if line.move_id.line_ids[0].sale_line_ids.order_id.amount_discount:
        #         amount_discount = line.move_id.line_ids[0].sale_line_ids.order_id.amount_discount
        #     if amount_discount > 0 and line.account_type == 'asset_receivable' and line.debit + amount_discount == amount_total:
        #         line.debit = amount_total + amount_discount
        #         line.credit = amount_total + amount_discount
        #     if amount_discount > 0 and line.account_type == 'asset_receivable' and line.debit - amount_discount == amount_total:
        #         line.debit = amount_total - amount_discount
        #         line.credit = amount_total - amount_discount
        return result



