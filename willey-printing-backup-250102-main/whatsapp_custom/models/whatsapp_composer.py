# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import api, fields, models, _
from ast import literal_eval
from odoo.addons.whatsapp.tools import phone_validation as wa_phone_validation
from bs4 import BeautifulSoup
import html

class WhatsAppComposer(models.Model):
    _name = 'whatsapp.composer.custom'
    _inherit = 'whatsapp.composer'

    @api.model
    def to_whatsapp_api_page(self, param):
        rec = self.env['whatsapp.composer'].browse(param[0])
        sale_order = self.env[rec.res_model].browse(literal_eval(rec.res_ids))[0]
        country = sale_order.partner_id.country_id if  sale_order.partner_id.country_id else self.env.company.country_id
        formatted = wa_phone_validation.wa_phone_format(
            country,  # could take mail.message record as context but seems overkill
            number=rec.phone,
            country=country,
            force_format="WHATSAPP",
            raise_exception=False,
        )
        soup = BeautifulSoup(rec.preview_whatsapp, 'html.parser')
        wp_text = soup.get_text()
        return {
            'type': 'ir.actions.act_url',
            'url': 'https://api.whatsapp.com/send?l=&phone=' + formatted + '&text=' + wp_text,
            'target': 'new',
        }
