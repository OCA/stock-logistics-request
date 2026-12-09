# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl.html).
from odoo import SUPERUSER_ID, api

from odoo.addons.stock_request_mrp.hooks import recompute_kit_requests


def migrate(cr, version):
    if not version:
        return
    recompute_kit_requests(api.Environment(cr, SUPERUSER_ID, {}))
