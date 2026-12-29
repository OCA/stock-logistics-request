# Copyright 2026 ForgeFlow S.L. (https://www.forgeflow.com)
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl.html).

from odoo.tests import TransactionCase


class TestStockRequestReplenishment(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.warehouse = cls.env.ref("stock.warehouse0")
        cls.stock = cls.warehouse.lot_stock_id
        cls.bin = cls.env["stock.location"].create(
            {"name": "Bin", "location_id": cls.stock.id}
        )
        cls.product = cls.env["product.product"].create(
            {"name": "Spare Part", "is_storable": True}
        )
        cls.orderpoint = cls.env["stock.warehouse.orderpoint"].create(
            {
                "product_id": cls.product.id,
                "location_id": cls.stock.id,
                "product_min_qty": 5.0,
                "product_max_qty": 5.0,
            }
        )

    def _request(self, qty, location=None):
        return self.env["stock.request"].create(
            {
                "product_id": self.product.id,
                "product_uom_id": self.product.uom_id.id,
                "product_uom_qty": qty,
                "warehouse_id": self.warehouse.id,
                "location_id": (location or self.stock).id,
                "company_id": self.warehouse.company_id.id,
            }
        )

    def _in_progress(self):
        return self.orderpoint._quantity_in_progress()[self.orderpoint.id]

    def _to_order(self):
        # as stored: no manual recompute
        return self.orderpoint.qty_to_order_computed

    def test_draft_request_is_in_progress(self):
        self.assertEqual(self._to_order(), 5.0)
        self._request(3.0)
        self.assertEqual(self._in_progress(), 3.0)
        self.assertEqual(self._to_order(), 2.0)

    def test_request_in_a_sublocation_is_not_counted_for_the_parent(self):
        # as draft purchase orders: counted on the location of the request only
        self._request(2.0, location=self.bin)
        self.assertEqual(self._to_order(), 5.0)
        qty_by_location, qty_by_warehouse = self.product._get_quantity_in_progress()
        self.assertEqual(qty_by_location[(self.product.id, self.bin.id)], 2.0)
        self.assertEqual(qty_by_location[(self.product.id, self.stock.id)], 0.0)
        self.assertEqual(qty_by_warehouse[(self.product.id, self.warehouse.id)], 2.0)

    def test_to_order_follows_the_request(self):
        """The stored quantity to order follows the request: a min 5 / max 10
        rule with a forecast of 8 has nothing to order."""
        self.orderpoint.product_max_qty = 10.0
        self.assertEqual(self._to_order(), 10.0)
        request = self._request(8.0)
        self.assertEqual(self._to_order(), 0.0)
        request.product_uom_qty = 3.0
        self.assertEqual(self._to_order(), 7.0)
        request.unlink()
        self.assertEqual(self._to_order(), 10.0)

    def test_request_not_draft_is_not_counted(self):
        # a confirmed request is counted by what it procures
        request = self._request(3.0)
        request.state = "open"
        self.assertEqual(self._to_order(), 5.0)
        request.state = "cancel"
        self.assertEqual(self._to_order(), 5.0)

    def test_request_in_another_unit(self):
        dozen = self.env.ref("uom.product_uom_dozen")
        self.env["stock.request"].create(
            {
                "product_id": self.product.id,
                "product_uom_id": dozen.id,
                "product_uom_qty": 1.0,
                "warehouse_id": self.warehouse.id,
                "location_id": self.stock.id,
                "company_id": self.warehouse.company_id.id,
            }
        )
        self.assertEqual(self._in_progress(), 12.0)

    def test_replenishment_report_skips_requested_demand(self):
        self.orderpoint.unlink()
        customer = self.env.ref("stock.stock_location_customers")
        move = self.env["stock.move"].create(
            {
                "product_id": self.product.id,
                "product_uom": self.product.uom_id.id,
                "product_uom_qty": 4.0,
                "location_id": self.stock.id,
                "location_dest_id": customer.id,
            }
        )
        move._action_confirm()
        self._request(4.0)
        Orderpoint = self.env["stock.warehouse.orderpoint"]
        Orderpoint._get_orderpoint_action()
        self.assertFalse(Orderpoint.search([("product_id", "=", self.product.id)]))
