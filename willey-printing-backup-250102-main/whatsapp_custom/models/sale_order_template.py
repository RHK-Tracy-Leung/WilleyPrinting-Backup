from odoo import api, fields, models, _
from odoo.exceptions import ValidationError

class SaleOrderTemplate(models.Model):
    _name = "sale.order.template"
    _description = "Quotation Template"

    create_project = fields.Boolean( string='Create Project', compute='_compute_create_project')
