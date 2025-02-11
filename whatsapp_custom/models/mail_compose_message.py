# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import api, fields, models, _
from ast import literal_eval
from odoo.addons.whatsapp.tools import phone_validation as wa_phone_validation
from bs4 import BeautifulSoup
import html
import json
from odoo.exceptions import ValidationError, AccessError

class MailComposeMessage(models.TransientModel):
    _inherit = 'mail.compose.message'

    @api.model
    def action_to_page(self, param):
        mail_message = self.env['mail.compose.message'].browse(param[0])
        rec = self.env[mail_message.model].browse(json.loads(mail_message.res_ids)[0])
        country = rec.partner_id.country_id if  rec.partner_id.country_id else self.env.company.country_id
        formatted = wa_phone_validation.wa_phone_format(
            country,  # could take mail.message record as context but seems overkill
            number=rec.phone if 'crm.lead' == mail_message.model else rec.partner_id.phone,
            country=country,
            force_format="WHATSAPP",
            raise_exception=False,
        )
        if not formatted:
            raise ValidationError('Please maintain the customer\'s phone number。')
        soup = BeautifulSoup(mail_message.body, 'html.parser')
        wp_text = soup.get_text()
        return {
            'type': 'ir.actions.act_url',
            'url': 'https://api.whatsapp.com/send?l=&phone=' + formatted + '&text=' + wp_text,
            'target': 'new',
        }
