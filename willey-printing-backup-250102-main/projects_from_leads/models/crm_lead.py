# -*- coding: utf-8 -*-
# Part of UpriseCode. See LICENSE file for full copyright and licensing details.

from odoo import api, fields, models, _


class crmLead(models.Model):
    _inherit = 'crm.lead'

    project_ids = fields.Many2many('project.project', 'crm_lead_project_project_rel', 'lead_id', 'project_id', string="Projects", copy=False)
    project_count = fields.Integer(string='Projects count', compute="compute_projects_count", store=True, copy=False)

    def create_project(self):
        """ Create a new project. Its name is a combination of lead´s name and client"""
        new_project = self.env['project.project'].create({
            'name': self.name + (': ' + self.partner_id.name if self.partner_id else ''),
            'partner_id': self.partner_id.id,
            'allow_billable': True if self.partner_id else False,
            'is_favorite': False,
        })
        self.project_ids += new_project

    def action_show_lead_project(self):
        """ Return a list with all lead projects"""
        return {
            "name": _("Projects"),
            "type": "ir.actions.act_window",
            "res_model": "project.project",
            "view_mode": "tree,form",
            "domain": [('id', 'in', self.project_ids.ids)],
        }

    @api.depends('project_ids')
    def compute_projects_count(self):
        """ Compute projects quantity"""
        for record in self:
            record.project_count = len(record.project_ids)