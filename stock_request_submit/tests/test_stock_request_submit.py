# Copyright 2017-2020 ForgeFlow S.L. (https://www.forgeflow.com)
# License LGPL-3.0 or later (http://www.gnu.org/licenses/lgpl-3.0).

from lxml import etree

from odoo import Command, fields
from odoo.exceptions import AccessError
from odoo.tests import common, new_test_user

from ..hooks import uninstall_hook


class TestStockRequestSubmit(common.TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.main_company = cls.env.ref("base.main_company")
        cls.company_2 = cls.env["res.company"].create(
            {"name": "Company2", "parent_id": cls.main_company.id}
        )
        cls.warehouse = cls.env.ref("stock.warehouse0")
        cls.route = cls.env["stock.route"].create(
            dict(
                name="Transfer",
                company_id=cls.main_company.id,
                product_categ_selectable=False,
                product_selectable=True,
                sequence=10,
            )
        )
        cls.ressuply_loc = cls.env["stock.location"].create(
            dict(
                name="Ressuply",
                location_id=cls.warehouse.view_location_id.id,
                company_id=cls.main_company.id,
            )
        )
        cls.env["stock.rule"].create(
            {
                "name": "Transfer",
                "route_id": cls.route.id,
                "location_src_id": cls.ressuply_loc.id,
                "location_dest_id": cls.warehouse.lot_stock_id.id,
                "action": "pull",
                "picking_type_id": cls.warehouse.int_type_id.id,
                "procure_method": "make_to_stock",
                "warehouse_id": cls.warehouse.id,
                "company_id": cls.main_company.id,
            }
        )
        cls.product = cls.env["product.product"].create(
            dict(
                name="Shoes",
                default_code="SH",
                uom_id=cls.env.ref("uom.product_uom_unit").id,
                company_id=False,
                type="consu",
            )
        )
        cls.product.route_ids = [Command.set(cls.route.ids)]
        vals = {
            "company_id": cls.main_company.id,
            "warehouse_id": cls.warehouse.id,
            "location_id": cls.warehouse.lot_stock_id.id,
            "expected_date": fields.Datetime.now(),
            "stock_request_ids": [
                Command.create(
                    {
                        "product_id": cls.product.id,
                        "product_uom_id": cls.product.uom_id.id,
                        "product_uom_qty": 5.0,
                        "company_id": cls.main_company.id,
                        "warehouse_id": cls.warehouse.id,
                        "location_id": cls.warehouse.lot_stock_id.id,
                        "expected_date": fields.Datetime.now(),
                    },
                )
            ],
        }
        cls.request_order = cls.env["stock.request.order"]
        cls.stock_request_user = new_test_user(
            cls.env,
            login="stock_request_user2",
            groups="stock_request.group_stock_request_user",
            company_ids=[Command.set([cls.main_company.id, cls.company_2.id])],
        )
        cls.stock_request_manager = new_test_user(
            cls.env,
            login="stock_request_manager",
            groups="stock_request.group_stock_request_manager",
            company_ids=[Command.set([cls.main_company.id, cls.company_2.id])],
        )
        cls.order = cls.request_order.with_user(cls.stock_request_user).create(vals)
        cls.stock_request = cls.order.stock_request_ids

    def test_stock_request_submit(self):
        self.order.action_submit()
        self.assertEqual(self.order.state, "submitted")
        self.assertEqual(self.stock_request.state, "submitted")
        self.order.with_user(self.stock_request_manager).action_confirm()
        self.assertEqual(self.order.state, "open")
        self.assertEqual(self.stock_request.state, "open")

    def _has_confirm_button(self, record, view):
        arch = record.get_view(self.env.ref(view).id, "form")["arch"]
        return bool(etree.fromstring(arch).xpath("//button[@name='action_confirm']"))

    def test_confirm_not_allowed(self):
        """Who only makes requests can submit them, but not confirm them"""
        self.order.action_submit()
        with self.assertRaises(AccessError):
            self.order.action_confirm()
        with self.assertRaises(AccessError):
            self.stock_request.with_user(self.stock_request_user).action_confirm()
        self.assertEqual(self.stock_request.state, "submitted")

    def test_confirm_own_request(self):
        """With the group, the user confirms their own requests"""
        self.stock_request_user.groups_id += self.env.ref(
            "stock_request_submit.group_stock_request_confirm"
        )
        self.order.action_submit()
        self.order.action_confirm()
        self.assertEqual(self.order.state, "open")
        self.assertEqual(self.stock_request.state, "open")

    def test_confirm_button(self):
        """Only who can confirm sees the button"""
        for record, view in (
            (self.stock_request, "stock_request.view_stock_request_form"),
            (self.order, "stock_request.stock_request_order_form"),
        ):
            for user, visible in (
                (self.stock_request_user, False),
                (self.stock_request_manager, True),
            ):
                with self.subTest(model=record._name, user=user.login):
                    self.assertEqual(
                        self._has_confirm_button(record.with_user(user), view), visible
                    )

    def test_uninstall_hook(self):
        # Check state before uninstall
        self.order.action_submit()
        self.assertEqual(self.order.state, "submitted")
        self.assertEqual(self.stock_request.state, "submitted")

        # Uninstall this module
        uninstall_hook(self.env)

        # Check state after uninstall
        self.assertEqual(self.order.state, "draft")
        self.assertEqual(self.stock_request.state, "draft")
