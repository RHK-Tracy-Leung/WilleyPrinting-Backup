

from odoo import http


class Common(http.Controller):

    @http.route('/common/refresh', type='json', auth="none")
    def refresh(self, model):
        return {
            'type': 'ir.actions.client',
            'tag': 'reload',
        }