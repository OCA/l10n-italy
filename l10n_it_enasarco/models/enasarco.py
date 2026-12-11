# Copyright 2026 LorenzoC0, Innovyou
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
from datetime import date

from dateutil.relativedelta import relativedelta

from odoo import api, fields, models
from odoo.exceptions import UserError, ValidationError
from odoo.fields import Command

PERIODS = [("1", "Q1"), ("2", "Q2"), ("3", "Q3"), ("4", "Q4"), ("firr", "FIRR")]


def _progressive(amount, scale):
    """Return the amount due on ``amount`` over a progressive ``scale``.

    ``scale`` lists ``(upper limit, rate %)`` brackets in ascending order. An
    upper limit of ``None`` means no limit; above the last bracket that has a
    limit nothing is due (the Enasarco ceiling).
    """
    total = lower = 0.0
    for upper, rate in scale:
        if amount <= lower:
            break
        top = amount if upper is None else min(amount, upper)
        total += (top - lower) * rate / 100
        if upper is None:
            break
        lower = upper
    return total


def _quarter_amounts(cum, base, paid, agent_scale, company_scale, minimum, rounding):
    """Return the ``(agent share, contribution, total due)`` of a quarter.

    ``cum`` and ``paid`` are the commissions and the total due of the previous
    quarters of the year, ``minimum`` the minimum contribution accrued up to
    this quarter. Working on the year to date catches up the minimum of the
    quarters without commissions as soon as some arrive, and recovers the
    integration paid to reach a minimum once the contributions exceed it.
    Nothing is due while the year has no commissions.

    The shares are differences of rounded year-to-date amounts, so the total
    differs from the contribution only by the minimum adjustment, never by a
    rounding cent.
    """

    def year_to_date(amount):
        agent = _progressive(amount, agent_scale)
        return agent, agent + _progressive(amount, company_scale)

    old_agent, old_contribution = year_to_date(cum)
    new_agent, new_contribution = year_to_date(cum + base)
    target = new_contribution
    if cum + base > 0:
        target = max(target, minimum)
    return (
        rounding(new_agent) - rounding(old_agent),
        rounding(new_contribution) - rounding(old_contribution),
        rounding(max(target - paid, 0.0)),
    )


class EnasarcoParameter(models.Model):
    _name = "enasarco.parameter"
    _description = "Enasarco Parameters"
    _order = "year desc"
    _rec_name = "year"

    year = fields.Integer(required=True)
    firr_single_limit_1 = fields.Float(string="FIRR Single-firm Limit 1", default=12400)
    firr_single_limit_2 = fields.Float(string="FIRR Single-firm Limit 2", default=18600)
    firr_multi_limit_1 = fields.Float(string="FIRR Multi-firm Limit 1", default=6200)
    firr_multi_limit_2 = fields.Float(string="FIRR Multi-firm Limit 2", default=9300)
    firr_rate_1 = fields.Float(string="FIRR Rate 1 (%)", default=4)
    firr_rate_2 = fields.Float(string="FIRR Rate 2 (%)", default=2)
    firr_rate_3 = fields.Float(string="FIRR Rate 3 (%)", default=1)

    _sql_constraints = [
        (
            "year_uniq",
            "unique(year)",
            "Enasarco parameters already exist for this year.",
        )
    ]

    @api.model
    def _get_year(self, year):
        params = self.search([("year", "=", year)])
        if not params:
            raise UserError(
                self.env._("Set the Enasarco parameters of %s first.", year)
            )
        return params

    def _get_firr_scale(self, agent, months):
        """FIRR scale of ``agent``, brackets in proportion to the mandate months."""
        if agent.l10n_it_withholding_reason == "Q":
            limit_1, limit_2 = self.firr_single_limit_1, self.firr_single_limit_2
        else:
            limit_1, limit_2 = self.firr_multi_limit_1, self.firr_multi_limit_2
        ratio = months / 12
        return [
            (limit_1 * ratio, self.firr_rate_1),
            (limit_2 * ratio, self.firr_rate_2),
            (None, self.firr_rate_3),
        ]


class EnasarcoContribution(models.Model):
    _name = "enasarco.contribution"
    _description = "Enasarco Contribution"
    _order = "year desc, period desc, agent_id"

    agent_id = fields.Many2one(
        "res.partner",
        string="Agent",
        required=True,
        index=True,
        domain=[("enasarco_type", "!=", False)],
    )
    year = fields.Integer(required=True)
    period = fields.Selection(PERIODS, required=True)
    state = fields.Selection(
        [("draft", "Draft"), ("confirmed", "Confirmed")],
        string="Status",
        default="draft",
        required=True,
        readonly=True,
    )
    company_id = fields.Many2one(
        "res.company", required=True, default=lambda self: self.env.company
    )
    currency_id = fields.Many2one(related="company_id.currency_id")
    base_amount = fields.Monetary(
        string="Commissions",
        help="Commissions matured in the period, from the agent settlements.",
    )
    agent_amount = fields.Monetary(
        string="Agent Share", help="Contribution withheld from the agent."
    )
    company_amount = fields.Monetary(
        string="Company Share",
        help="Contribution borne by the company, minimum adjustment included.",
    )
    minimum_amount = fields.Monetary(
        string="Minimum Adjustment",
        help="Added by the company to reach the minimum contribution; negative "
        "when the integration of a previous quarter is recovered.",
    )
    total_amount = fields.Monetary(string="Total Due")
    settlement_ids = fields.Many2many(
        "commission.settlement", string="Settlements", readonly=True
    )
    move_id = fields.Many2one(
        "account.move", string="Journal Entry", readonly=True, copy=False
    )

    _sql_constraints = [
        (
            "period_uniq",
            "unique(company_id, agent_id, year, period)",
            "There is already a contribution for this agent and period.",
        )
    ]

    @api.depends("agent_id", "year", "period")
    def _compute_display_name(self):
        periods = dict(PERIODS)
        for record in self:
            record.display_name = (
                f"{record.agent_id.name} - {record.year} {periods.get(record.period)}"
            )

    def action_confirm(self):
        """Confirm the draft contributions. A quarter needs the previous ones
        confirmed: its amounts depend on theirs."""
        records = self.filtered(lambda record: record.state == "draft")
        for record in records:
            if record._get_quarters().filtered(lambda q: q.state == "draft") - records:
                raise UserError(
                    self.env._(
                        "Confirm the previous quarters of %s first.",
                        record.display_name,
                    )
                )
        records._create_moves()
        records.write({"state": "confirmed"})

    def action_draft(self):
        for record in self:
            if (
                record._get_quarters(later=True).filtered(
                    lambda q: q.state == "confirmed"
                )
                - self
            ):
                raise UserError(
                    self.env._(
                        "Reset the next quarters of %s to draft first.",
                        record.display_name,
                    )
                )
        if any(move.state == "posted" for move in self.move_id):
            raise UserError(
                self.env._("Reset the journal entries of the contributions to draft.")
            )
        self.move_id.unlink()
        self.write({"state": "draft"})

    def _get_quarters(self, later=False):
        """The other quarters of the year of the agent, before the record or
        after it."""
        self.ensure_one()
        if self.period == "firr":
            return self.browse()
        quarter = int(self.period)
        quarters = range(quarter + 1, 5) if later else range(1, quarter)
        return self.search(
            [
                ("company_id", "=", self.company_id.id),
                ("agent_id", "=", self.agent_id.id),
                ("year", "=", self.year),
                ("period", "in", [str(q) for q in quarters]),
            ]
        )

    def _create_moves(self):
        """Draft journal entries, when the company has an Enasarco journal."""
        for record in self:
            if record.company_id.enasarco_journal_id and record.company_amount:
                record.move_id = self.env["account.move"].create(
                    record._prepare_move_vals()
                )

    def _prepare_move_vals(self):
        """Journal entry of the company share, on the last day of the period.

        The company share, minimum adjustment included, is debited to the
        expense account and credited to the payable account of Enasarco, which
        also receives the agent share withheld on the bills when they are paid.
        The FIRR uses the FIRR accounts.
        """
        company = self.company_id
        if self.period == "firr":
            expense = company.enasarco_firr_expense_account_id
            payable = company.enasarco_firr_payable_account_id
        else:
            expense = company.enasarco_expense_account_id
            payable = company.enasarco_payable_account_id
        if not expense or not payable:
            raise UserError(
                self.env._("Set the Enasarco accounts in the accounting settings.")
            )
        month = 12 if self.period == "firr" else 3 * int(self.period)
        return {
            "move_type": "entry",
            "journal_id": company.enasarco_journal_id.id,
            "date": date(self.year, month, 1) + relativedelta(months=1, days=-1),
            "ref": self.display_name,
            "line_ids": [
                Command.create(
                    {
                        "account_id": account.id,
                        "name": self.display_name,
                        "debit": max(amount, 0.0),
                        "credit": max(-amount, 0.0),
                    }
                )
                for account, amount in [
                    (expense, self.company_amount),
                    (payable, -self.company_amount),
                ]
            ],
        }

    @api.ondelete(at_uninstall=False)
    def _unlink_except_confirmed(self):
        if any(record.state == "confirmed" for record in self):
            raise UserError(self.env._("Confirmed contributions cannot be deleted."))

    @api.model
    def _compute_period(self, year, period, agents):
        """Compute the contributions of ``agents`` for ``period`` of ``year``.

        Confirmed contributions are kept as they are, the others are rewritten.
        Return the contributions of the period.
        """
        if period == "firr":
            params = self.env["enasarco.parameter"]._get_year(year)
            for agent in agents.filtered("enasarco_firr"):
                self._compute_firr(agent, year, params)
        else:
            for agent in agents:
                self._compute_quarters(agent, year, int(period))
        return self.search(
            [
                ("company_id", "=", self.env.company.id),
                ("agent_id", "in", agents.ids),
                ("year", "=", year),
                ("period", "=", period),
            ]
        )

    def _compute_quarters(self, agent, year, last_quarter):
        """Compute Q1 up to ``last_quarter``: each quarter needs the previous ones."""
        records = {
            record.period: record
            for record in self.search(self._get_agent_domain(agent, year))
        }
        agent_scale, company_scale, minimum = agent._get_enasarco_scales(year)
        currency = self.env.company.currency_id
        cum = paid = 0.0
        active_quarters = 0
        for quarter in range(1, last_quarter + 1):
            date_from = date(year, 3 * quarter - 2, 1)
            date_to = date_from + relativedelta(months=3, days=-1)
            active_quarters += agent._enasarco_active(date_from, date_to)
            record = records.get(str(quarter), self.browse())
            if record.state == "confirmed":
                cum += record.base_amount
                paid += record.total_amount
                continue
            settlements = self._get_settlements(agent, date_from, date_to)
            base = settlements._get_enasarco_amount()
            agent_amount, contribution, total = _quarter_amounts(
                cum,
                base,
                paid,
                agent_scale,
                company_scale,
                minimum * active_quarters / 4,
                currency.round,
            )
            vals = {
                "base_amount": base,
                "agent_amount": agent_amount,
                "company_amount": currency.round(total - agent_amount),
                "minimum_amount": currency.round(total - contribution),
                "total_amount": total,
                "settlement_ids": [Command.set(settlements.ids)],
            }
            self._save(record, agent, year, str(quarter), vals)
            cum += base
            paid += total

    def _compute_firr(self, agent, year, params):
        months = sum(
            agent._enasarco_active(
                date(year, month, 1),
                date(year, month, 1) + relativedelta(months=1, days=-1),
            )
            for month in range(1, 13)
        )
        record = self.search(self._get_agent_domain(agent, year, "firr"))
        if not months or record.state == "confirmed":
            return
        settlements = self._get_settlements(agent, date(year, 1, 1), date(year, 12, 31))
        base = settlements._get_enasarco_amount()
        firr = self.env.company.currency_id.round(
            _progressive(base, params._get_firr_scale(agent, months))
        )
        vals = {
            "base_amount": base,
            "agent_amount": 0.0,
            "company_amount": firr,
            "minimum_amount": 0.0,
            "total_amount": firr,
            "settlement_ids": [Command.set(settlements.ids)],
        }
        self._save(record, agent, year, "firr", vals)

    def _get_agent_domain(self, agent, year, period=None):
        domain = [
            ("company_id", "=", self.env.company.id),
            ("agent_id", "=", agent.id),
            ("year", "=", year),
        ]
        if period:
            domain.append(("period", "=", period))
        return domain

    def _get_settlements(self, agent, date_from, date_to):
        """Settlements of ``agent`` whose period ends between the two dates."""
        return self.env["commission.settlement"].search(
            [
                ("company_id", "=", self.env.company.id),
                ("agent_id", "=", agent.id),
                ("state", "!=", "cancel"),
                ("date_to", ">=", date_from),
                ("date_to", "<=", date_to),
            ]
        )

    def _save(self, record, agent, year, period, vals):
        if record:
            record.write(vals)
        elif vals["base_amount"] or vals["total_amount"]:
            self.create({**vals, "agent_id": agent.id, "year": year, "period": period})


class EnasarcoContributionCompute(models.TransientModel):
    _name = "enasarco.contribution.compute"
    _description = "Compute Enasarco Contributions"

    year = fields.Integer(
        required=True, default=lambda self: fields.Date.context_today(self).year
    )
    period = fields.Selection(PERIODS, required=True)
    agent_ids = fields.Many2many(
        "res.partner",
        string="Agents",
        domain=[("enasarco_type", "!=", False)],
        help="Leave empty to compute all the Enasarco agents.",
    )

    def action_compute(self):
        agents = self.agent_ids or self.env["res.partner"].search(
            [("enasarco_type", "!=", False)]
        )
        records = self.env["enasarco.contribution"]._compute_period(
            self.year, self.period, agents
        )
        return {
            "type": "ir.actions.act_window",
            "name": self.env._("Enasarco Contributions"),
            "res_model": "enasarco.contribution",
            "view_mode": "list,form",
            "domain": [("id", "in", records.ids)],
        }


class ResPartner(models.Model):
    _inherit = "res.partner"

    enasarco_type = fields.Selection(
        [("individual", "Individual or Partnership"), ("capital", "Capital Company")],
        help="Leave empty when the agent is not subject to Enasarco.",
    )
    enasarco_tax_id = fields.Many2one(
        "account.tax",
        string="Enasarco Tax",
        company_dependent=True,
        domain=[
            ("l10n_it_withholding_type", "=", "RT04"),
            ("type_tax_use", "=", "purchase"),
            ("enasarco_bracket_from", "=", 0),
            ("enasarco_bracket_to", "=", 0),
        ],
        help="Individuals and partnerships: the tax withholding the agent share "
        "on the bills, with the company rate, the ceilings and the minimums.",
    )
    enasarco_firr = fields.Boolean(
        string="FIRR", help="Compute the yearly FIRR of the agent."
    )
    enasarco_date_start = fields.Date(
        string="Mandate Start",
        help="The quarters and the months outside the mandate count neither for "
        "the Enasarco minimum nor for the FIRR brackets.",
    )
    enasarco_date_end = fields.Date(string="Mandate End")

    @api.constrains("enasarco_type", "l10n_it_withholding_reason")
    def _check_enasarco_withholding_reason(self):
        if any(
            p.enasarco_type and p.l10n_it_withholding_reason not in ("Q", "R")
            for p in self
        ):
            raise ValidationError(
                self.env._(
                    "Set the withholding reason of the Enasarco agents: Q for "
                    "single-firm agents, R for multi-firm agents."
                )
            )

    def _get_enasarco_scales(self, year):
        """Return the agent scale, the company scale and the yearly minimum,
        from the Enasarco tax of the agent or the brackets of the capital
        companies."""
        self.ensure_one()
        if self.enasarco_type == "capital":
            taxes = self.env["account.tax"].search(
                [
                    ("company_id", "=", self.env.company.id),
                    ("l10n_it_withholding_type", "=", "RT04"),
                    ("type_tax_use", "=", "purchase"),
                    "|",
                    ("enasarco_bracket_from", "!=", 0),
                    ("enasarco_bracket_to", "!=", 0),
                ],
                order="enasarco_bracket_from",
            )
            if not taxes:
                raise UserError(
                    self.env._("Set the Enasarco taxes of the capital companies.")
                )
            limits = [tax.enasarco_bracket_to or None for tax in taxes]
            return (
                list(zip(limits, [-tax.amount for tax in taxes], strict=True)),
                list(
                    zip(
                        limits,
                        [-tax.enasarco_company_rate for tax in taxes],
                        strict=True,
                    )
                ),
                0.0,
            )
        tax = self.enasarco_tax_id
        if not tax:
            raise UserError(
                self.env._("Set the Enasarco tax of the agent %s.", self.display_name)
            )
        ceiling, minimum = tax._get_enasarco_limits(
            year, self.l10n_it_withholding_reason
        )
        return (
            [(ceiling, -tax.amount)],
            [(ceiling, -tax.enasarco_company_rate)],
            minimum,
        )

    def _enasarco_active(self, date_from, date_to):
        """Whether the agency mandate overlaps the period."""
        self.ensure_one()
        start, end = self.enasarco_date_start, self.enasarco_date_end
        return (not start or start <= date_to) and (not end or end >= date_from)


class CommissionSettlement(models.Model):
    _inherit = "commission.settlement"

    def _get_enasarco_amount(self):
        """Commissions of the settlements subject to Enasarco and FIRR."""
        return sum(self.mapped("total"))
