# Copyright (C) 2026 Giuseppe Borruso - Dinamiche Aziendali srl
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html).

from openupgradelib import openupgrade

OLD_MODULE_NAME = "l10n_it_intrastat_statement"
NEW_MODULE_NAME = "l10n_it_intrastat_statement_oca"


def pre_absorb_old_module(env):
    if not openupgrade.is_module_installed(env.cr, OLD_MODULE_NAME):
        return

    specs = []
    for kind in ("sale", "purchase"):
        for n in range(1, 5):
            model = f"account.intrastat.statement.{kind}.section{n}"
            specs.append(
                (
                    model,
                    model.replace(".", "_"),
                    "intrastat_code_id",
                    "l10n_it_intrastat_code_id",
                )
            )
    openupgrade.rename_fields(env, specs)

    openupgrade.update_module_names(
        env.cr,
        [
            (
                OLD_MODULE_NAME,
                NEW_MODULE_NAME,
            ),
        ],
        merge_modules=True,
    )
