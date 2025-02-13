from odoo import api, fields, models
class SaleOrderLine(models.Model):
    _inherit = 'sale.order.line'
    remarks = fields.Char(string="Remarks")
    
    def get_description_lines(self):
        """Returns the description split by lines"""
        return self.name.split('\n') if self.name else []
