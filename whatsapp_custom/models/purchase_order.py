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

class PurchaseOrder(models.Model):
    _inherit = 'purchase.order'

    def _approval_allowed(self):
        res = super()._approval_allowed()
        _logger.info('po_double_validation******** %s', self.company_id.po_double_validation)
        _logger.info('group_purchase_manager******** %s', self.user_has_groups('purchase.group_purchase_manager'))
        return res

