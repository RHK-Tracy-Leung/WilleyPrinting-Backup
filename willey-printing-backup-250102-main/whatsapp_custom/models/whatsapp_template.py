# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import api, fields, models, _
from ast import literal_eval
from odoo.addons.whatsapp.tools import phone_validation as wa_phone_validation
from bs4 import BeautifulSoup
import html

class SaleOrder(models.Model):
    _inherit = 'whatsapp.template'

    @api.model
    def _can_use_whatsapp(self, model_name):
        return False
