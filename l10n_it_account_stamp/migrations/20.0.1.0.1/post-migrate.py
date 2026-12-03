import logging

from odoo import SUPERUSER_ID, api

_logger = logging.getLogger(__name__)


def migrate(cr, version):
    if not version:
        return

    env = api.Environment(cr, SUPERUSER_ID, {})
    moves = env["account.move"].search([("state", "=", "posted")])
    updated = 0
    for move in moves:
        stamp_lines = move.line_ids.filtered("is_stamp_line")
        values = {
            "l10n_it_account_stamp_is_stamp_duty_applied": bool(stamp_lines),
        }
        if stamp_lines and not move.l10n_it_stamp_duty:
            values["l10n_it_stamp_duty"] = max(
                abs(line.balance) for line in stamp_lines
            )
        move.write(values)
        updated += 1
    _logger.info("Updated stamp duty fields on %d posted moves", updated)
