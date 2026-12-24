# Copyright 2020 Lorenzo Battistini
# Copyright 2024 Simone Rubino - Aion Tech
# Backport 12.0
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

{
    "name": "ITA - Fattura elettronica - Import ZIP",
    "summary": "Permette di importare in uno ZIP diversi file XML di "
               "fatture elettroniche passive",
    "version": "12.0.1.1.2",
    "development_status": "Beta",
    "category": "Localization/Italy",
    "website": "https://github.com/OCA/l10n-italy",
    "author": "TAKOBI, Odoo Community Association (OCA)",
    "license": "AGPL-3",
    "application": False,
    "installable": True,
    "depends": [
        "l10n_it_fatturapa_in",
    ],
    "data": [
        "security/ir.model.access.csv",
        "security/rules.xml",
        "views/attachment_views.xml",
        "views/account_invoice_views.xml",
    ],
}
