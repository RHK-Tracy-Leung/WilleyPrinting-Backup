# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import api, fields, models, _
from ast import literal_eval
from odoo.addons.whatsapp.tools import phone_validation as wa_phone_validation
from bs4 import BeautifulSoup
import html

class ProductTemplate(models.Model):
    _inherit = 'product.template'

    product_standard_price = fields.Float(string="Product Standard Price")
    cost_estimation = fields.Monetary(string="Cost Estimation", store=True)

