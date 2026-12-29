# Copyright 2023 - TODAY, Marcel Savegnago <marcel.savegnago@escodoo.com.br>
# Copyright 2026 KMEE (https://www.kmee.com.br)
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import api, models


class StockRule(models.Model):
    _inherit = "stock.rule"

    @api.model
    def _get_procurement_stock_request(self, values):
        """Stock request a procurement comes from, if any."""
        return self.env["stock.request"].browse(values.get("stock_request_id"))

    @api.model
    def _prepare_purchase_request_line(self, request_id, procurement):
        vals = super()._prepare_purchase_request_line(request_id, procurement)
        values = procurement.values
        if "stock_request_id" in values:
            vals["stock_request_ids"] = [(4, values["stock_request_id"])]
        return vals

    @api.model
    def _prepare_purchase_request(self, origin, values):
        vals = super()._prepare_purchase_request(origin, values)
        stock_request = self._get_procurement_stock_request(values)
        if stock_request:
            vals["stock_request_ids"] = [(4, stock_request.id)]
            # The one who asks for the goods, not the one who confirms the request
            vals["requested_by"] = stock_request.requested_by.id
        return vals

    @api.model
    def _make_pr_get_domain(self, values):
        """Do not mix the stock requests of different people."""
        domain = super()._make_pr_get_domain(values)
        stock_request = self._get_procurement_stock_request(values)
        if domain and stock_request:
            domain += (("requested_by", "=", stock_request.requested_by.id),)
        return domain

    def create_purchase_request(self, procurement_group):
        """Who confirms the stock request may not be allowed to create a purchase
        request on behalf of the requester."""
        if self._get_procurement_stock_request(procurement_group[0].values):
            self = self.sudo()
        return super().create_purchase_request(procurement_group)
