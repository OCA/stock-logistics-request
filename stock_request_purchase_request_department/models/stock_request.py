# Copyright 2026 KMEE (https://www.kmee.com.br)
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import api, fields, models


class StockRequest(models.Model):
    _inherit = "stock.request"

    department_id = fields.Many2one(
        comodel_name="hr.department",
        compute="_compute_department_id",
        store=True,
        readonly=False,
        precompute=True,
        check_company=True,
        tracking=True,
        help="Department the goods are requested for. By default, the one of the "
        "employee who makes the request.",
    )

    @api.depends("requested_by", "company_id")
    def _compute_department_id(self):
        for request in self:
            # The employees are only readable by the human resources users
            employees = request.sudo().requested_by.employee_ids
            request.department_id = employees.filtered(
                lambda employee, company=request.company_id: employee.company_id
                == company
            )[:1].department_id
