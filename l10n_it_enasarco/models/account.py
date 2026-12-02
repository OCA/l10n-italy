# Copyright 2026 LorenzoC0, Innovyou
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
from datetime import date

from odoo import fields, models
from odoo.exceptions import UserError
from odoo.osv import expression
from odoo.tools.misc import formatLang


class EnasarcoTaxLimit(models.Model):
    _name = "enasarco.tax.limit"
    _description = "Enasarco Ceilings and Minimums"
    _order = "year desc"

    tax_id = fields.Many2one(
        "account.tax", required=True, index=True, ondelete="cascade"
    )
    year = fields.Integer(required=True)
    single_ceiling = fields.Float(
        string="Single-firm Ceiling",
        required=True,
        help="Yearly commissions above which no contribution is due.",
    )
    multi_ceiling = fields.Float(
        string="Multi-firm Ceiling",
        required=True,
        help="Yearly commissions above which no contribution is due.",
    )
    single_minimum = fields.Float(
        string="Single-firm Minimum", required=True, help="Minimum yearly contribution."
    )
    multi_minimum = fields.Float(
        string="Multi-firm Minimum", required=True, help="Minimum yearly contribution."
    )

    _sql_constraints = [
        (
            "year_uniq",
            "unique(tax_id, year)",
            "The tax already has the ceilings and minimums of this year.",
        )
    ]


class AccountTax(models.Model):
    _inherit = "account.tax"

    enasarco_company_rate = fields.Float(
        string="Enasarco Company Rate (%)",
        help="Contribution borne by the company, negative like the tax amount, "
        "which is the share withheld from the agent.",
    )
    enasarco_bracket_from = fields.Float(
        string="Bracket From",
        help="Capital companies: yearly commissions where the bracket starts, "
        "e.g. 13,000,000 for the bracket from 13,000,000.01. Leave both bracket "
        "limits empty for individuals and partnerships.",
    )
    enasarco_bracket_to = fields.Float(
        string="Bracket To",
        help="Capital companies: yearly commissions where the bracket ends. "
        "Leave it empty for the last bracket.",
    )
    enasarco_limit_ids = fields.One2many(
        "enasarco.tax.limit",
        "tax_id",
        string="Ceilings and Minimums",
        help="Individuals and partnerships: ceilings and minimums of each year.",
    )

    def _filter_enasarco(self):
        return self.filtered(lambda tax: tax.l10n_it_withholding_type == "RT04")

    def _get_enasarco_limits(self, year, reason):
        """Return the yearly ceiling and minimum of the agents with withholding
        ``reason``: Q for single-firm agents, R for multi-firm agents."""
        self.ensure_one()
        limit = self.enasarco_limit_ids.filtered(lambda line: line.year == year)
        if not limit:
            raise UserError(
                self.env._(
                    "Set the Enasarco ceilings and minimums of %(year)s on the tax "
                    "%(tax)s.",
                    year=year,
                    tax=self.name,
                )
            )
        if reason == "Q":
            return limit.single_ceiling, limit.single_minimum
        return limit.multi_ceiling, limit.multi_minimum


class AccountMove(models.Model):
    _inherit = "account.move"

    def _post(self, soft=True):
        posted = super()._post(soft=soft)
        posted.filtered(lambda move: move.move_type == "in_invoice")._check_enasarco()
        return posted

    def _check_enasarco(self):
        """Block the agent bills whose Enasarco tax does not fit the agent, or
        whose commissions exceed the ceiling or the bracket of the tax, counting
        the commissions already billed for the same year."""
        for move in self:
            lines = move.invoice_line_ids.filtered(
                lambda line: line.tax_ids._filter_enasarco()
            )
            if not lines:
                continue
            agent = move.commercial_partner_id.with_company(move.company_id)
            taxes = lines.tax_ids._filter_enasarco()
            if agent.enasarco_type == "individual":
                wrong = taxes - agent.enasarco_tax_id
            elif agent.enasarco_type == "capital":
                wrong = taxes.filtered(
                    lambda tax: not tax.enasarco_bracket_from
                    and not tax.enasarco_bracket_to
                )
            else:
                wrong = taxes
            if wrong:
                raise UserError(
                    self.env._(
                        "The tax %(tax)s does not fit the Enasarco settings of "
                        "%(agent)s.",
                        tax=wrong[0].name,
                        agent=agent.display_name,
                    )
                )
            for year in set(line._get_enasarco_year() for line in lines):
                move._check_enasarco_year(
                    agent,
                    year,
                    lines.filtered(lambda line, y=year: line._get_enasarco_year() == y),
                )

    def _check_enasarco_year(self, agent, year, lines):
        currency = self.company_currency_id

        def amount(value):
            return formatLang(self.env, value, currency_obj=currency)

        billed = self._get_enasarco_billed(agent, year)
        lower = billed - sum(lines.mapped("balance"))
        if agent.enasarco_type == "individual":
            ceiling = agent.enasarco_tax_id._get_enasarco_limits(
                year, agent.l10n_it_withholding_reason
            )[0]
            if currency.compare_amounts(billed, ceiling) > 0:
                raise UserError(
                    self.env._(
                        "With this bill the %(year)s commissions of %(agent)s "
                        "subject to Enasarco reach %(billed)s, above the ceiling "
                        "of %(ceiling)s: only %(left)s can still be subject to "
                        "Enasarco.",
                        year=year,
                        agent=agent.display_name,
                        billed=amount(billed),
                        ceiling=amount(ceiling),
                        left=amount(max(ceiling - lower, 0.0)),
                    )
                )
            return
        for tax in lines.tax_ids._filter_enasarco().sorted("enasarco_bracket_from"):
            upper = lower + sum(
                lines.filtered(lambda line, t=tax: t in line.tax_ids).mapped("balance")
            )
            if currency.compare_amounts(lower, tax.enasarco_bracket_from) < 0 or (
                tax.enasarco_bracket_to
                and currency.compare_amounts(upper, tax.enasarco_bracket_to) > 0
            ):
                raise UserError(
                    self.env._(
                        "With this bill the %(year)s commissions of %(agent)s go "
                        "from %(lower)s to %(upper)s, outside the bracket of the "
                        "tax %(tax)s.",
                        year=year,
                        agent=agent.display_name,
                        lower=amount(lower),
                        upper=amount(upper),
                        tax=tax.name,
                    )
                )
            lower = upper

    def _get_enasarco_billed(self, agent, year):
        """Commissions subject to Enasarco of the posted bills of ``agent``
        for ``year``, this bill included."""
        start, end = date(year, 1, 1), date(year, 12, 31)
        lines = self.env["account.move.line"].search(
            [
                ("company_id", "=", self.company_id.id),
                ("partner_id", "=", agent.id),
                ("parent_state", "=", "posted"),
                ("move_id.move_type", "in", ("in_invoice", "in_refund")),
                ("display_type", "=", "product"),
                ("tax_ids.l10n_it_withholding_type", "=", "RT04"),
            ]
            + expression.OR(
                [
                    [
                        ("settlement_id.date_to", ">=", start),
                        ("settlement_id.date_to", "<=", end),
                    ],
                    [
                        ("settlement_id", "=", False),
                        ("move_id.invoice_date", ">=", start),
                        ("move_id.invoice_date", "<=", end),
                    ],
                ]
            )
        )
        return sum(lines.mapped("balance"))


class AccountMoveLine(models.Model):
    _inherit = "account.move.line"

    def _get_enasarco_year(self):
        """Year of the commissions: the period of their settlement, else the
        bill date."""
        self.ensure_one()
        move = self.move_id
        return (self.settlement_id.date_to or move.invoice_date or move.date).year


class ResCompany(models.Model):
    _inherit = "res.company"

    enasarco_journal_id = fields.Many2one(
        "account.journal",
        string="Enasarco Journal",
        help="Journal of the entries of the confirmed contributions. Leave empty "
        "for not creating journal entries.",
    )
    enasarco_expense_account_id = fields.Many2one(
        "account.account",
        string="Enasarco Expense Account",
        help="Company share of the quarterly contributions, minimum adjustment "
        "included.",
    )
    enasarco_payable_account_id = fields.Many2one(
        "account.account",
        string="Enasarco Payable Account",
        help="Debt to Enasarco: set the same account on the Enasarco taxes, so the "
        "agent shares withheld on the bills and the company shares are paid "
        "together.",
    )
    enasarco_firr_expense_account_id = fields.Many2one(
        "account.account", string="FIRR Expense Account"
    )
    enasarco_firr_payable_account_id = fields.Many2one(
        "account.account", string="FIRR Payable Account"
    )


class ResConfigSettings(models.TransientModel):
    _inherit = "res.config.settings"

    enasarco_journal_id = fields.Many2one(
        related="company_id.enasarco_journal_id",
        readonly=False,
        check_company=True,
        domain="[('type', '=', 'general')]",
    )
    enasarco_expense_account_id = fields.Many2one(
        related="company_id.enasarco_expense_account_id",
        readonly=False,
        check_company=True,
    )
    enasarco_payable_account_id = fields.Many2one(
        related="company_id.enasarco_payable_account_id",
        readonly=False,
        check_company=True,
    )
    enasarco_firr_expense_account_id = fields.Many2one(
        related="company_id.enasarco_firr_expense_account_id",
        readonly=False,
        check_company=True,
    )
    enasarco_firr_payable_account_id = fields.Many2one(
        related="company_id.enasarco_firr_payable_account_id",
        readonly=False,
        check_company=True,
    )
