# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
from odoo import SUPERUSER_ID, api


def migrate(cr, version):
    env = api.Environment(cr, SUPERUSER_ID, {})
    orders = env["purchase.order"].search([("l10n_it_edi_doi_id", "!=", False)])
    orders._compute_l10n_it_edi_doi_not_yet_invoiced()
