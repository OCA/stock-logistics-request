# Copyright 2026 KMEE (https://www.kmee.com.br)
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import fields
from odoo.tests import Form, new_test_user

from odoo.addons.base.tests.common import BaseCommon


class TestStockRequestDepartment(BaseCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.env.company
        cls.warehouse = cls.env["stock.warehouse"].search(
            [("company_id", "=", cls.company.id)], limit=1
        )
        cls.manager = new_test_user(
            cls.env,
            login="department_manager",
            groups="stock_request.group_stock_request_manager",
        )
        cls.requester = new_test_user(
            cls.env,
            login="department_requester",
            groups="stock_request.group_stock_request_user",
        )
        cls.department, cls.other_department = cls.env["hr.department"].create(
            [
                {"name": "Test finance", "company_id": cls.company.id},
                {"name": "Test quality", "company_id": cls.company.id},
            ]
        )
        cls.env["hr.employee"].create(
            {
                "name": "Requester",
                "user_id": cls.requester.id,
                "department_id": cls.department.id,
                "company_id": cls.company.id,
            }
        )
        cls.plan, cls.other_plan = cls.env["account.analytic.plan"].create(
            [{"name": "Test departments"}, {"name": "Test sites"}]
        )
        cls.account, cls.other_account, cls.site_account = cls.env[
            "account.analytic.account"
        ].create(
            [
                {
                    "name": "Test finance",
                    "plan_id": cls.plan.id,
                    "department_id": cls.department.id,
                },
                {
                    "name": "Test quality",
                    "plan_id": cls.plan.id,
                    "department_id": cls.other_department.id,
                },
                {"name": "Test site", "plan_id": cls.other_plan.id},
            ]
        )
        cls.product = cls.env["product.product"].create(
            {
                "name": "Test coffee",
                "type": "consu",
                "purchase_request": True,
                "route_ids": [(6, 0, cls.warehouse.buy_pull_id.route_id.ids)],
            }
        )

    def _create_request(self, **vals):
        return (
            self.env["stock.request"]
            .with_user(self.requester)
            .create(
                {
                    "product_id": self.product.id,
                    "product_uom_id": self.product.uom_id.id,
                    "product_uom_qty": 5,
                    "company_id": self.company.id,
                    "warehouse_id": self.warehouse.id,
                    "location_id": self.warehouse.lot_stock_id.id,
                    "expected_date": fields.Datetime.now(),
                    **vals,
                }
            )
        )

    def _confirm(self, requests):
        requests.with_user(self.manager).action_confirm()
        return requests.sudo().purchase_request_ids

    def test_department_of_the_requester(self):
        request = self._create_request()
        self.assertEqual(request.department_id, self.department)
        purchase_request = self._confirm(request)
        self.assertEqual(purchase_request.requested_by, self.requester)
        self.assertEqual(purchase_request.department_id, self.department)
        self.assertEqual(
            purchase_request.line_ids.analytic_distribution,
            {str(self.account.id): 100},
        )

    def test_department_changed_in_the_form(self):
        with Form(self.env["stock.request"].with_user(self.requester)) as form:
            form.product_id = self.product
            form.product_uom_qty = 2
            form.expected_date = fields.Datetime.now()
            self.assertEqual(form.department_id, self.department)
            form.department_id = self.other_department
        purchase_request = self._confirm(form.record)
        self.assertEqual(purchase_request.department_id, self.other_department)
        self.assertEqual(
            purchase_request.line_ids.analytic_distribution,
            {str(self.other_account.id): 100},
        )

    def test_purchase_request_per_department(self):
        requests = (
            self._create_request()
            + self._create_request()
            + self._create_request(department_id=self.other_department.id)
        )
        purchase_requests = self._confirm(requests)
        self.assertEqual(len(purchase_requests), 2)
        self.assertEqual(
            purchase_requests.department_id, self.department + self.other_department
        )

    def test_requester_without_employee(self):
        """The department of who confirms is not used."""
        self.env["hr.employee"].create(
            {
                "name": "Manager",
                "user_id": self.manager.id,
                "department_id": self.other_department.id,
                "company_id": self.company.id,
            }
        )
        self.requester.employee_ids.unlink()
        request = self._create_request()
        self.assertFalse(request.department_id)
        purchase_request = self._confirm(request)
        self.assertFalse(purchase_request.department_id)
        self.assertFalse(purchase_request.line_ids.analytic_distribution)

    def test_department_with_several_accounts(self):
        self.other_account.department_id = self.department
        purchase_request = self._confirm(self._create_request())
        self.assertEqual(purchase_request.department_id, self.department)
        self.assertFalse(purchase_request.line_ids.analytic_distribution)

    def test_merge_with_distribution_models(self):
        self.env["account.analytic.distribution.model"].create(
            {
                "product_id": self.product.id,
                "analytic_distribution": {str(self.site_account.id): 100},
            }
        )
        line = self._confirm(self._create_request()).line_ids
        self.assertEqual(
            line.distribution_analytic_account_ids, self.site_account + self.account
        )
        self.assertEqual(list(line.analytic_distribution.values()), [100])
