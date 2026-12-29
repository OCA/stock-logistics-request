# Copyright 2026 KMEE (https://www.kmee.com.br)
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import api, models


class PurchaseOrder(models.Model):
    _inherit = "purchase.order"

    @api.depends("order_line.purchase_request_lines.stock_request_ids")
    def _compute_stock_request_ids(self):
        res = super()._compute_stock_request_ids()
        for order in self:
            request_lines = order.sudo().order_line.purchase_request_lines
            order.stock_request_ids |= request_lines.stock_request_ids
            order.stock_request_count = len(order.stock_request_ids)
        return res
