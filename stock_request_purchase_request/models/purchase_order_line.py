# Copyright 2026 KMEE (https://www.kmee.com.br)
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import models
from odoo.tools import float_compare


class PurchaseOrderLine(models.Model):
    _inherit = "purchase.order.line"

    def _prepare_stock_moves(self, picking):
        """Allocate the moves to the stock requests that reached this line through
        a purchase request, up to the quantity each one still needs."""
        res = super()._prepare_stock_moves(picking)
        # Requests linked to the line itself are allocated in stock_request_purchase
        line = self.sudo()
        requests = line.purchase_request_lines.stock_request_ids.filtered(
            lambda request: request.state == "open"
        )
        needs = {}
        for request in requests - line.stock_request_ids:
            _done_qty, fulfilled_qty, open_qty = request._get_allocation_qtys()
            needs[request] = request.product_qty - fulfilled_qty - open_qty
        uom = self.product_id.uom_id
        for vals in res:
            move_uom = self.env["uom.uom"].browse(vals["product_uom"])
            move_qty = move_uom._compute_quantity(vals["product_uom_qty"], uom)
            allocations = []
            for request in needs:
                qty = min(needs[request], move_qty)
                if float_compare(qty, 0, precision_rounding=uom.rounding) <= 0:
                    continue
                needs[request] -= qty
                move_qty -= qty
                allocation = {
                    "stock_request_id": request.id,
                    "requested_product_uom_qty": uom._compute_quantity(
                        qty, request.product_uom_id
                    ),
                }
                allocations.append((0, 0, allocation))
            vals["allocation_ids"] = vals.get("allocation_ids", []) + allocations
        return res
