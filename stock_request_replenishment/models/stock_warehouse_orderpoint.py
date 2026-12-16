# Copyright 2026 ForgeFlow S.L. (https://www.forgeflow.com)
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl.html).

from odoo import models


class StockWarehouseOrderpoint(models.Model):
    _inherit = "stock.warehouse.orderpoint"

    def _quantity_in_progress(self):
        # other modules may count product quantities in progress too: count
        # the stock requests here only once
        res = super(
            StockWarehouseOrderpoint,
            self.with_context(skip_stock_request_in_progress=True),
        )._quantity_in_progress()
        qty_by_location = self.product_id._get_stock_request_quantity_in_progress(
            self.location_id.ids
        )[0]
        for orderpoint in self:
            qty = qty_by_location.get(
                (orderpoint.product_id.id, orderpoint.location_id.id), 0.0
            )
            res[orderpoint.id] += orderpoint.product_id.uom_id._compute_quantity(
                qty, orderpoint.product_uom, round=False
            )
        return res
