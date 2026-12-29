# Copyright 2026 KMEE (https://www.kmee.com.br)
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import models


class StockMoveLine(models.Model):
    _inherit = "stock.move.line"

    def _prepare_message_data(self, ml, request, allocated_qty):
        """stock_request and purchase_request both define this method without calling
        super, so the requestor is lost when stock_request is loaded last."""
        res = super()._prepare_message_data(ml, request, allocated_qty)
        res["requestor"] = request.requested_by.partner_id.name
        return res
