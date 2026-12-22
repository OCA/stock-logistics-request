# Copyright 2023 - TODAY, Escodoo
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

{
    "name": "Stock Request Purchase Request",
    "summary": "Link stock requests with the purchase requests they create",
    "version": "18.0.1.0.0",
    "license": "AGPL-3",
    "author": "Escodoo, Odoo Community Association (OCA)",
    "maintainers": ["marcelsavegnago"],
    "website": "https://github.com/OCA/stock-logistics-request",
    "depends": [
        "stock_request_purchase",
        "purchase_request",
    ],
    "data": [
        "views/stock_request.xml",
        "views/stock_request_order.xml",
        "views/purchase_request.xml",
    ],
    "demo": [],
}
