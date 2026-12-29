# Copyright 2026 KMEE (https://www.kmee.com.br)
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import api, models


class StockRule(models.Model):
    _inherit = "stock.rule"

    @api.model
    def _prepare_purchase_request(self, origin, values):
        vals = super()._prepare_purchase_request(origin, values)
        stock_request = self._get_procurement_stock_request(values)
        if stock_request:
            # Even when empty: the default is the department of the current user
            vals["department_id"] = stock_request.department_id.id
        return vals

    @api.model
    def _make_pr_get_domain(self, values):
        """The department is set once per purchase request: do not mix them."""
        domain = super()._make_pr_get_domain(values)
        stock_request = self._get_procurement_stock_request(values)
        if domain and stock_request:
            domain += (("department_id", "=", stock_request.department_id.id),)
        return domain

    @api.model
    def _prepare_purchase_request_line(self, request_id, procurement):
        vals = super()._prepare_purchase_request_line(request_id, procurement)
        if self._get_procurement_stock_request(procurement.values):
            distribution = self._get_purchase_request_line_distribution(
                request_id, procurement.product_id
            )
            if distribution:
                vals["analytic_distribution"] = distribution
        return vals

    @api.model
    def _get_purchase_request_line_distribution(self, purchase_request, product):
        """Distribution models that match the line, with the analytic account of the
        department on top of them."""
        distribution_model = self.env["account.analytic.distribution.model"].sudo()
        warehouse = purchase_request.picking_type_id.warehouse_id
        company = purchase_request.company_id
        # The warehouse is a criterion of the distribution models when
        # purchase_analytic_distribution_model_warehouse is installed
        distribution = distribution_model.with_context(
            warehouse_id=warehouse.id
        )._get_distribution(
            {
                "product_id": product.id,
                "product_categ_id": product.categ_id.id,
                "company_id": company.id,
            }
        )
        accounts = purchase_request.department_id.sudo().analytic_account_ids.filtered(
            lambda account: not account.company_id or account.company_id == company
        )
        # Several accounts: there is no way to know which one to use
        if len(accounts) != 1:
            return distribution
        return distribution_model._merge_distribution(
            distribution,
            {
                str(accounts.id): 100,
                "__update__": [accounts.root_plan_id._column_name()],
            },
        )
