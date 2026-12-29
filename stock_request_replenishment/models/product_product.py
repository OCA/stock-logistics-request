# Copyright 2026 ForgeFlow S.L. (https://www.forgeflow.com)
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl.html).

from collections import defaultdict

from odoo import models


class ProductProduct(models.Model):
    _inherit = "product.product"

    def _get_quantity_in_progress(self, location_ids=False, warehouse_ids=False):
        qty_by_location, qty_by_warehouse = super()._get_quantity_in_progress(
            location_ids=location_ids, warehouse_ids=warehouse_ids
        )
        if self.env.context.get("skip_stock_request_in_progress"):
            return qty_by_location, qty_by_warehouse
        request_by_location, request_by_warehouse = (
            self._get_stock_request_quantity_in_progress(location_ids)
        )
        for key, qty in request_by_location.items():
            qty_by_location[key] += qty
        for key, qty in request_by_warehouse.items():
            qty_by_warehouse[key] += qty
        return qty_by_location, qty_by_warehouse

    def _get_stock_request_quantity_in_progress(self, location_ids=False):
        """Quantity of the stock requests not confirmed yet, in the product unit, by
        product and location of the request and by product and warehouse, as
        draft purchase orders are counted."""
        qty_by_location = defaultdict(float)
        qty_by_warehouse = defaultdict(float)
        if not self:
            return qty_by_location, qty_by_warehouse
        requests = self.env["stock.request"].sudo()
        states = requests._get_replenishment_in_progress_states()
        domain = [("state", "in", states), ("product_id", "in", self.ids)]
        if location_ids:
            domain.append(("location_id", "in", location_ids))
        groups = requests._read_group(
            domain,
            ["product_id", "location_id", "warehouse_id"],
            ["product_qty:sum"],
        )
        for product, location, warehouse, qty in groups:
            qty_by_location[(product.id, location.id)] += qty
            qty_by_warehouse[(product.id, warehouse.id)] += qty
        return qty_by_location, qty_by_warehouse
