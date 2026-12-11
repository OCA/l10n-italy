# Copyright 2026 LorenzoC0, Innovyou
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
{
    "name": "Italy - Enasarco and FIRR",
    "summary": "Enasarco withholding on the agent bills, quarterly Enasarco "
    "contributions and yearly FIRR of the agents",
    "version": "18.0.1.0.0",
    "category": "Localization/Italy",
    "development_status": "Beta",
    "author": "LorenzoC0, Innovyou, Odoo Community Association (OCA)",
    "maintainers": ["LorenzoC0"],
    "website": "https://github.com/OCA/l10n-italy",
    "license": "AGPL-3",
    "depends": ["account_commission_oca", "l10n_it_withholding_partner"],
    "data": [
        "security/enasarco_security.xml",
        "security/ir.model.access.csv",
        "views/enasarco_views.xml",
        "views/res_partner_views.xml",
        "views/account_tax_views.xml",
        "views/res_config_settings_views.xml",
    ],
    "installable": True,
}
