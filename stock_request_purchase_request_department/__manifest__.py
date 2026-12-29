# Copyright 2026 KMEE (https://www.kmee.com.br)
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

{
    "name": "Stock Request Purchase Request Department",
    "summary": "Carry the department of the requester from the stock request "
    "to the purchase request and its analytic distribution",
    "version": "18.0.1.0.0",
    "license": "AGPL-3",
    "category": "Warehouse Management",
    "author": "KMEE, Odoo Community Association (OCA)",
    "maintainers": ["mileo"],
    "website": "https://github.com/OCA/stock-logistics-request",
    "depends": [
        "stock_request_purchase_request",
        "purchase_request_department",
        "analytic_base_department",
    ],
    "data": [
        "views/stock_request_views.xml",
    ],
    "installable": True,
}
