# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import api, fields, models, _
from ast import literal_eval
from odoo.addons.whatsapp.tools import phone_validation as wa_phone_validation
from bs4 import BeautifulSoup
import html
from datetime import datetime, timedelta
import logging
from pytz import timezone, utc

_logger = logging.getLogger(__name__)

class HrAttendance(models.Model):
    _inherit = 'hr.attendance'

    late = fields.Integer(string='Late', readonly=True, compute='_compute_late', default=0)
    hour_from = fields.Float(string='Work from', readonly=True, compute='_compute_hour_from')

    @api.depends('employee_id', 'check_in')
    def _compute_late(self):
        days = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
        for rec in self:
            if rec.employee_id and rec.check_in:
                contract = self.env["hr.contract"].search(['&', ("state", "=", 'open'), ("employee_id", "=", rec.employee_id.id)], limit=1)
                if contract and contract.resource_calendar_id:
                    hours_to_add = timedelta(hours=8)  # 添加8小时
                    check_in = rec.check_in + hours_to_add
                    for resource_calendar_attendance in contract.resource_calendar_id.attendance_ids:
                        if resource_calendar_attendance.dayofweek == str(check_in.weekday()) and resource_calendar_attendance.day_period == 'morning':
                            dt = datetime.combine(check_in.date(), datetime.min.time()) + timedelta(hours=resource_calendar_attendance.hour_from)
                            _logger.info("resource_calendar_attendance........ %s", dt.replace(tzinfo=timezone(contract.resource_calendar_id.tz or 'UTC')))
                            _logger.info("check_in........ %s", check_in.replace(tzinfo=timezone(contract.resource_calendar_id.tz or 'UTC')))
                            # 计算两个时间的差值
                            if check_in > dt:
                                time_difference = check_in - dt
                                _logger.info("time_difference........ %s", time_difference)
                                _logger.info("time_difference.total_seconds()........ %s", time_difference.total_seconds())
                                if time_difference.total_seconds() > 0:
                                    rec.late = time_difference.total_seconds() / 60
                                else:
                                    rec.late = 0
                            else:
                                rec.late = 0

    @api.depends('employee_id')
    def _compute_hour_from(self):
        for rec in self:
            rec.hour_from = 0.0
            if rec.employee_id and rec.check_in:
                contract = self.env["hr.contract"].search(['&', ("state", "=", 'open'), ("employee_id", "=", rec.employee_id.id)], limit=1)
                if contract and contract.resource_calendar_id:
                    for resource_calendar_attendance in contract.resource_calendar_id.attendance_ids:
                        if resource_calendar_attendance.dayofweek == str(rec.check_in.weekday()) and resource_calendar_attendance.day_period == 'morning':
                            rec.hour_from = resource_calendar_attendance.hour_from
