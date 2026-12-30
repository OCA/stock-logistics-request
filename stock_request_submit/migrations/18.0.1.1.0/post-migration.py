# Copyright 2026 KMEE (https://www.kmee.com.br)
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl.html).

from odoo import SUPERUSER_ID, Command, api


def migrate(cr, version):
    """Keep the Confirm button for the users who already had it."""
    env = api.Environment(cr, SUPERUSER_ID, {"active_test": False})
    users = env.ref("stock_request.group_stock_request_user").users
    env.ref("stock_request_submit.group_stock_request_confirm").write(
        {"users": [Command.link(user.id) for user in users]}
    )
