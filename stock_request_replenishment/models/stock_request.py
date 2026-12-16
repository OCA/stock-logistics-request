# Copyright 2026 ForgeFlow S.L. (https://www.forgeflow.com)
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl.html).

from odoo import api, models

REPLENISHMENT_FIELDS = {
    "state",
    "product_id",
    "product_uom_qty",
    "product_uom_id",
    "location_id",
}


class StockRequest(models.Model):
    _inherit = "stock.request"

    @api.model
    def _get_replenishment_in_progress_states(self):
        """States of the requests that procure nothing yet. A confirmed
        request is counted by what it procures."""
        return ["draft"]

    @api.model_create_multi
    def create(self, vals_list):
        requests = super().create(vals_list)
        requests._update_orderpoints(requests._get_orderpoints_to_update())
        return requests

    def write(self, vals):
        if not REPLENISHMENT_FIELDS & vals.keys():
            return super().write(vals)
        # the rules of the product and location before and after the change
        orderpoints = self._get_orderpoints_to_update()
        res = super().write(vals)
        self._update_orderpoints(orderpoints | self._get_orderpoints_to_update())
        return res

    def unlink(self):
        orderpoints = self._get_orderpoints_to_update()
        res = super().unlink()
        self._update_orderpoints(orderpoints)
        return res

    def _get_orderpoints_to_update(self):
        """The reordering rules a request counts for: its product's on its
        location."""
        orderpoints = self.env["stock.warehouse.orderpoint"].sudo()
        return orderpoints.search(
            [
                ("product_id", "in", self.product_id.ids),
                ("location_id", "in", self.location_id.ids),
            ]
        )

    def _update_orderpoints(self, orderpoints):
        """Mark the rules for recomputation, as stock.move does: their stored
        quantity to order does not depend on the requests."""
        if not orderpoints:
            return
        orderpoints.invalidate_recordset(["qty_to_order", "qty_forecast"])
        self.env.add_to_compute(
            orderpoints._fields["qty_to_order_computed"], orderpoints
        )
