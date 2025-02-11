# -*- coding: utf-8 -*-
# Part of UpriseCode. See LICENSE file for full copyright and licensing details.

from odoo import api, fields, models, _

class ProjectProject(models.Model):
    _inherit = 'project.project'

    def unlink(self):
        """ Inheritance to update counters"""
        lead_ids = self.env["crm.lead"]
        for record in self:
            lead_ids += self.env["crm.lead"].search([("project_ids", "=", record.id)])
        res = super(ProjectProject, self).unlink()
        lead_ids.compute_projects_count()
        return res