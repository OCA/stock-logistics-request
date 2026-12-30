# Copyright 2019 Open Source Integrators
# Copyright 2019-2020 ForgeFlow S.L. (https://www.forgeflow.com)
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl.html).

from odoo import fields, models
from odoo.exceptions import AccessError


class StockRequest(models.Model):
    _inherit = "stock.request"

    state = fields.Selection(selection_add=[("submitted", "Submitted"), ("open",)])

    route_id = fields.Many2one()

    def action_confirm(self):
        if (
            not self.env.su
            and "submitted" in self.mapped("state")
            and not self.env.user.has_group(
                "stock_request_submit.group_stock_request_confirm"
            )
        ):
            raise AccessError(
                self.env._(
                    "You are not allowed to confirm submitted stock requests. "
                    "Ask a Stock Request Manager to confirm them."
                )
            )
        return super().action_confirm()

    def action_submit(self):
        self._action_submit()

    def _action_submit(self):
        self.state = "submitted"

    def _skip_procurement(self):
        return (
            super()._skip_procurement()
            and self.state != "submitted"
            or self.product_id.type not in ("consu", "product")
        )
