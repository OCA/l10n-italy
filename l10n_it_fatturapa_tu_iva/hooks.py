# Copyright 2026 Odoo Community Association (OCA)
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import SUPERUSER_ID, api


def post_init_hook(cr, registry):
    """Cite the Testo Unico IVA in the taxes existing before the installation.

    The taxes created later are updated by the user, or already cite the
    Testo Unico IVA: the reference is resolved on the document when the
    e-invoice is exported.
    """
    env = api.Environment(cr, SUPERUSER_ID, {})
    env["account.tax"]._l10n_it_tu_iva_update_law_references()
