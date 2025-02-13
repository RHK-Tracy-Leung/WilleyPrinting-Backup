# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import api, fields, models, _
from ast import literal_eval
from odoo.addons.whatsapp.tools import phone_validation as wa_phone_validation
from bs4 import BeautifulSoup
import html

class CrmLead(models.Model):
    _inherit = 'crm.lead'

    check_ids = fields.Many2many('crm.checklist', string='Crm Checklist')
    progress = fields.Integer(default=0)
    sync_to_project = fields.Boolean('Sync To Project', default=True)

    @api.model
    def action_to_page(self, param):
        return {
            'type': 'ir.actions.act_url',
            'url': 'https://api.whatsapp.com/send?l=&phone=' + '123' + '&text=2333',
            'target': 'new',
        }

    @api.onchange('check_ids')
    def _onchange_check_ids(self):
        checklist = self.env['crm.checklist'].search([])
        for record in self:
            record.progress = len(record.check_ids) / len(checklist) * 100
    @api.model
    def action_refresh_tree(self, param):
        return {
            'type': 'ir.actions.client',
            'tag': 'reload',
        }

    def action_mail_compose_message_send(self):
        """ Opens a wizard to compose an email, with relevant mail template loaded by default """
        self.ensure_one()
        # self.order_line._validate_analytic_distribution()
        # lang = self.env.context.get('lang')
        ctx = {
            'default_model': 'crm.lead',
            'default_res_ids': self.ids,
            'default_template_id': 41,
            'default_composition_mode': 'comment',
            'mark_so_as_sent': True,
            'default_email_layout_xmlid': 'mail.mail_notification_layout_with_responsible_signature',
            'proforma': self.env.context.get('proforma', False),
            'force_email': True,
            # 'model_description': self.with_context(lang=lang).type_name,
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

    def action_set_won_rainbowman(self):
        res = super().action_set_won_rainbowman()
        if self.sync_to_project:
            new_project = self.env['project.project'].create({
                'name': self.name + (': ' + self.partner_id.name if self.partner_id else ''),
                'partner_id': self.partner_id.id,
                'allow_billable': True if self.partner_id else False,
                'is_favorite': False,
            })
        return res

    @api.depends(lambda self: ['stage_id', 'team_id', 'progress'] + self._pls_get_safe_fields())
    def _compute_probabilities(self):
        for lead in self:
            lead.probability = lead.progress
