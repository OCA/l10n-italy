#  Copyright 2011-2012 Domsense s.r.l. (<http://www.domsense.com>).
#  Copyright 2012-2017 Agile Business Group (<http://www.agilebg.com>)
#  Copyright 2015 Associazione OpenERP Italia (<http://www.openerp-italia.org>)
#  Copyright 2015 Openforce di Alessandro Camilli (<http://www.openforce.it>)
#  Copyright 2015 Link It S.p.a. (<http://www.linkgroup.it/>)
#  License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html).

import time

from odoo import api, models
from odoo.exceptions import UserError
from odoo.tools.misc import formatLang


class VatPeriodEndStatementReport(models.AbstractModel):
    _name = "report.l10n_it_account_vat_period_end_settlement.vat_statement"
    _description = "VAT Settlement report"

    @api.model
    def _get_report_values(self, docids, data=None):
        docs = self.env["account.vat.period.end.statement"].browse(docids)
        vals = {
            "docs": docs,
            "time": time,
            "tax_amounts": self._get_taxes_amounts,
            "account_vat_amounts": self._get_account_vat_amounts,
            "formatLang": self._format_lang,
            "env": self.env,
        }
        return vals

    @api.model
    def _format_lang(self, env, value, *args, **kwargs):
        return formatLang(env, value, *args, **kwargs)

    def _get_statement(self, statement_id):
        statement_obj = self.env["account.vat.period.end.statement"]
        statement = False
        if statement_id:
            statement = statement_obj.browse(statement_id)
        return statement

    def _get_taxes_amounts(self, period_id, tax_ids=None, registry_type="customer"):
        if tax_ids is None:
            tax_ids = []
        res = {}
        date_range = self.env["date.range"].browse(period_id)
        tax_model = self.env["account.tax"]

        for tax_id in tax_ids:
            tax = tax_model.browse(tax_id)
            (
                tax_name,
                base,
                _tax_val,
                deductible,
                undeductible,
                _debit_balance,
                _credit_balance,
                _customer_balance,
                supplier_balance,
            ) = tax._compute_totals_tax(
                {
                    "from_date": date_range.date_start,
                    "to_date": date_range.date_end,
                    "registry_type": registry_type,
                }
            )

            res[tax_name] = {
                "code": tax_name,
                "supplier_balance": supplier_balance,
                "vat_deductible": deductible,
                "vat_undeductible": undeductible,
                "base": base,
            }
        return res

    def _get_account_vat_amounts(
        self,
        account_type="credit",
        statement_account_line=None,
    ):
        if statement_account_line is None:
            statement_account_line = []
        if account_type != "credit" and account_type != "debit":
            raise UserError(self.env._("Account type neither credit and debit !"))

        account_amounts = {}
        for line in statement_account_line:
            account_id = line.account_id.id
            if account_id:
                if account_id not in account_amounts:
                    account_amounts[account_id] = {
                        "account_id": line.account_id.id,
                        "account_name": line.account_id.name,
                        "amount": line.amount,
                    }
                else:
                    account_amounts[account_id]["amount"] += line.amount
        return account_amounts
