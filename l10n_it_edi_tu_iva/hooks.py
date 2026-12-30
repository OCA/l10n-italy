# Copyright 2026 Sergio Corato <https://github.com/sergiocorato>
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).


def post_init_hook(env):
    """Cite the Testo Unico IVA in the taxes existing before the installation."""
    env["account.tax"]._l10n_it_tu_iva_update_law_references()
