# Copyright 2026 LorenzoC0, Innovyou
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
from datetime import date

from odoo.exceptions import UserError, ValidationError
from odoo.fields import Command
from odoo.tests import tagged

from odoo.addons.account.tests.common import AccountTestInvoicingCommon


@tagged("post_install", "-at_install")
class TestEnasarco(AccountTestInvoicingCommon):
    """Enasarco contributions, FIRR and agent bills on the examples of the
    Enasarco rules, with the 2026 ceilings and minimums."""

    @classmethod
    @AccountTestInvoicingCommon.setup_country("it")
    def setUpClass(cls):
        super().setUpClass()
        cls.env["enasarco.parameter"].create({"year": 2026})
        cls.commission = cls.env["commission"].create({"name": "10%", "fix_qty": 10})
        cls.chart = cls.env["account.chart.template"]
        cls.tax = cls.chart.ref("enasarcoa")
        cls.tax.write(
            {
                "enasarco_company_rate": -8.5,
                "enasarco_limit_ids": [
                    Command.create(
                        {
                            "year": 2025,
                            "single_ceiling": 45085,
                            "multi_ceiling": 30057,
                            "single_minimum": 1011,
                            "multi_minimum": 507,
                        }
                    ),
                    Command.create(
                        {
                            "year": 2026,
                            "single_ceiling": 45717,
                            "multi_ceiling": 30478,
                            "single_minimum": 1026,
                            "multi_minimum": 515,
                        }
                    ),
                ],
            }
        )
        cls.brackets = cls.env["account.tax"]
        for name, amount, rate, bracket_from, bracket_to in [
            ("Enasarco 4%", -1, -3, 0, 13000000),
            ("Enasarco 2%", -0.5, -1.5, 13000000, 20000000),
        ]:
            cls.brackets |= cls.tax.copy(
                {
                    "name": name,
                    "amount": amount,
                    "enasarco_company_rate": rate,
                    "enasarco_bracket_from": bracket_from,
                    "enasarco_bracket_to": bracket_to,
                }
            )

    def _agent(self, enasarco_type="individual", reason="R", **vals):
        return self.env["res.partner"].create(
            {
                "name": "Agent",
                "agent": True,
                "commission_id": self.commission.id,
                "enasarco_type": enasarco_type,
                "l10n_it_withholding_reason": reason,
                "enasarco_tax_id": self.tax.id,
                "enasarco_firr": True,
                **vals,
            }
        )

    def _settle(self, agent, day, amount):
        return self.env["commission.settlement"].create(
            {
                "agent_id": agent.id,
                "date_from": day,
                "date_to": day,
                "line_ids": [
                    Command.create(
                        {
                            "date": day,
                            "settled_amount": amount,
                            "commission_id": self.commission.id,
                        }
                    )
                ],
            }
        )

    def _compute(self, agent, period):
        return self.env["enasarco.contribution"]._compute_period(2026, period, agent)

    def _bill(self, agent, day, *lines):
        """Draft bill of ``agent``, ``lines`` being (amount, taxes) pairs."""
        return self.env["account.move"].create(
            {
                "move_type": "in_invoice",
                "partner_id": agent.id,
                "invoice_date": day,
                "invoice_line_ids": [
                    Command.create(
                        {
                            "name": "Commissions",
                            "price_unit": amount,
                            "tax_ids": [Command.set(taxes.ids)],
                        }
                    )
                    for amount, taxes in lines
                ],
            }
        )

    def _assert_blocked(self, bill, message):
        with self.assertRaisesRegex(UserError, message), self.env.cr.savepoint():
            bill.action_post()

    def test_minimum_integration_then_recovery(self):
        agent = self._agent()
        self._settle(agent, "2026-03-31", 500)
        action = (
            self.env["enasarco.contribution.compute"]
            .create(
                {"year": 2026, "period": "1", "agent_ids": [Command.set(agent.ids)]}
            )
            .action_compute()
        )
        q1 = self.env["enasarco.contribution"].search(action["domain"])
        self.assertRecordValues(
            q1,
            [
                {
                    "base_amount": 500,
                    "agent_amount": 42.5,
                    "company_amount": 86.25,
                    "minimum_amount": 43.75,
                    "total_amount": 128.75,
                }
            ],
        )
        self._settle(agent, "2026-06-30", 2000)
        self.assertRecordValues(
            self._compute(agent, "2"),
            [
                {
                    "base_amount": 2000,
                    "agent_amount": 170,
                    "company_amount": 126.25,
                    "minimum_amount": -43.75,
                    "total_amount": 296.25,
                }
            ],
        )

    def test_minimum_caught_up_only_with_commissions(self):
        agent = self._agent()
        self.assertFalse(self._compute(agent, "1"))
        self._settle(agent, "2026-05-31", 500)
        # the company share pays the minimum of Q1 and the rest of Q2's
        self.assertRecordValues(
            self._compute(agent, "2"),
            [
                {
                    "agent_amount": 42.5,
                    "company_amount": 215,
                    "minimum_amount": 172.5,
                    "total_amount": 257.5,
                }
            ],
        )
        contributions = self.env["enasarco.contribution"]
        self.assertEqual(contributions.search_count([("agent_id", "=", agent.id)]), 1)

    def test_ceiling(self):
        agent = self._agent(reason="Q")
        self._settle(agent, "2026-03-31", 41717)
        self._settle(agent, "2026-06-30", 10000)
        self.assertRecordValues(
            self._compute(agent, "2"),
            [{"agent_amount": 340, "company_amount": 340, "total_amount": 680}],
        )
        # 41,717 x 8.5% = 3,545.945: the rounding cent goes to the company
        # share, not to a phantom minimum adjustment
        self.assertRecordValues(
            self._compute(agent, "1"),
            [
                {
                    "agent_amount": 3545.95,
                    "company_amount": 3545.94,
                    "minimum_amount": 0,
                    "total_amount": 7091.89,
                }
            ],
        )

    def test_capital_company(self):
        agent = self._agent(enasarco_type="capital")
        self._settle(agent, "2026-03-31", 1000)
        self.assertRecordValues(
            self._compute(agent, "1"),
            [
                {
                    "agent_amount": 10,
                    "company_amount": 30,
                    "minimum_amount": 0,
                    "total_amount": 40,
                }
            ],
        )

    def test_firr(self):
        agent = self._agent()
        self._settle(agent, "2026-02-28", 4000)
        self._settle(agent, "2026-11-30", 6000)
        self.assertEqual(self._compute(agent, "firr").total_amount, 317)
        late_agent = self._agent(enasarco_date_start="2026-07-01")
        self._settle(late_agent, "2026-10-31", 10000)
        self.assertEqual(self._compute(late_agent, "firr").total_amount, 208.5)

    def test_firr_single_firm(self):
        agent = self._agent(reason="Q")
        self._settle(agent, "2026-12-31", 20000)
        firr = self._compute(agent, "firr")
        # 12,400 x 4% + 6,200 x 2% + 1,400 x 1%
        self.assertEqual(firr.total_amount, 634)
        firr.action_confirm()
        self._settle(agent, "2026-12-31", 5000)
        self._compute(agent, "firr")
        self.assertEqual(firr.total_amount, 634)
        ended_agent = self._agent(enasarco_date_end="2025-12-31")
        self._settle(ended_agent, "2026-03-31", 1000)
        self.assertFalse(self._compute(ended_agent, "firr"))

    def test_configuration_errors(self):
        agent = self._agent()
        contributions = self.env["enasarco.contribution"]
        with self.assertRaises(UserError):
            contributions._compute_period(1999, "firr", agent)
        with self.assertRaises(UserError):
            contributions._compute_period(2027, "1", agent)
        with self.assertRaises(UserError):
            self._compute(self._agent(enasarco_tax_id=False), "1")
        self.brackets.active = False
        with self.assertRaises(UserError):
            self._compute(self._agent(enasarco_type="capital"), "1")
        with self.assertRaises(ValidationError):
            agent.l10n_it_withholding_reason = "U"

    def test_confirmed_kept(self):
        agent = self._agent()
        self._settle(agent, "2026-03-31", 500)
        q1 = self._compute(agent, "1")
        q1.action_confirm()
        self._settle(agent, "2026-03-15", 1000)
        self._compute(agent, "1")
        self.assertEqual(q1.base_amount, 500)
        self.assertEqual(q1.display_name, "Agent - 2026 Q1")
        with self.assertRaises(UserError):
            q1.unlink()
        q1.action_draft()
        q1.unlink()
        self.assertFalse(q1.exists())

    def test_confirm_in_order(self):
        agent = self._agent()
        self._settle(agent, "2026-03-31", 500)
        self._settle(agent, "2026-06-30", 2000)
        q2 = self._compute(agent, "2")
        q1 = self._compute(agent, "1")
        with self.assertRaisesRegex(UserError, "previous quarters"):
            q2.action_confirm()
        (q1 | q2).action_confirm()
        with self.assertRaisesRegex(UserError, "next quarters"):
            q1.action_draft()
        (q1 | q2).action_draft()
        self.assertEqual(set((q1 | q2).mapped("state")), {"draft"})

    def test_journal_entries(self):
        agent = self._agent()
        self._settle(agent, "2026-03-31", 500)
        q1 = self._compute(agent, "1")
        q1.action_confirm()
        self.assertFalse(q1.move_id, "no Enasarco journal: no journal entries")
        q1.action_draft()
        company = self.env.company
        company.enasarco_journal_id = self.company_data["default_journal_misc"]
        with self.assertRaises(UserError):
            q1.action_confirm()
        expense = self.company_data["default_account_expense"]
        firr_payable = self.chart.ref("2630")
        company.write(
            {
                "enasarco_expense_account_id": expense.id,
                "enasarco_payable_account_id": self.chart.ref("2610").id,
                "enasarco_firr_expense_account_id": expense.id,
                "enasarco_firr_payable_account_id": firr_payable.id,
            }
        )
        q1.action_confirm()
        move = q1.move_id
        q1.action_confirm()
        self.assertEqual(q1.move_id, move, "confirming twice: one journal entry")
        self.assertEqual(move.date, date(2026, 3, 31))
        # the company share is a debt to Enasarco, not to the agent
        self.assertRecordValues(
            move.line_ids.sorted("id"),
            [
                {
                    "account_id": expense.id,
                    "partner_id": False,
                    "debit": 86.25,
                    "credit": 0,
                },
                {
                    "account_id": company.enasarco_payable_account_id.id,
                    "partner_id": False,
                    "debit": 0,
                    "credit": 86.25,
                },
            ],
        )
        move.action_post()
        with self.assertRaises(UserError):
            q1.action_draft()
        move.button_draft()
        q1.action_draft()
        self.assertFalse(move.exists())
        firr = self._compute(agent, "firr")
        firr.action_confirm()
        self.assertEqual(firr.move_id.date, date(2026, 12, 31))
        self.assertRecordValues(
            firr.move_id.line_ids.sorted("id"),
            [
                {"account_id": expense.id, "debit": 20, "credit": 0},
                {"account_id": firr_payable.id, "debit": 0, "credit": 20},
            ],
        )

    def test_bill_ceiling(self):
        agent = self._agent()
        self._bill(agent, "2026-03-31", (30000, self.tax)).action_post()
        bill = self._bill(agent, "2026-06-30", (1000, self.tax))
        self._assert_blocked(bill, "above the ceiling")
        self._bill(agent, "2026-06-30", (478, self.tax)).action_post()
        # commissions of 2025, billed in 2026: within the 2025 ceiling
        bill = self._bill(agent, "2026-07-31", (1000, self.tax))
        bill.invoice_line_ids.settlement_id = self._settle(agent, "2025-12-31", 1000)
        bill.action_post()
        self.assertEqual(bill.invoice_line_ids._get_enasarco_year(), 2025)

    def test_bill_other_company(self):
        """The Enasarco tax of the agent is the one of the bill company, also
        when another company is the active one."""
        other = self.setup_other_company()["company"]
        bill = self._bill(self._agent(), "2026-03-31", (100, self.tax))
        bill.with_context(
            allowed_company_ids=[other.id, bill.company_id.id]
        ).action_post()
        self.assertEqual(bill.state, "posted")

    def test_bill_wrong_tax(self):
        bill = self._bill(self._agent(), "2026-03-31", (100, self.brackets[0]))
        self._assert_blocked(bill, "does not fit")
        bill = self._bill(self.partner_a, "2026-03-31", (100, self.tax))
        self._assert_blocked(bill, "does not fit")
        bill = self._bill(self.partner_a, "2026-03-31", (100, self.env["account.tax"]))
        bill.action_post()
        self.assertEqual(bill.state, "posted")

    def test_bill_brackets(self):
        agent = self._agent(enasarco_type="capital")
        bracket_1, bracket_2 = self.brackets
        self._bill(agent, "2026-03-31", (12999000, bracket_1)).action_post()
        bill = self._bill(agent, "2026-06-30", (2000, bracket_1))
        self._assert_blocked(bill, "outside the bracket")
        self._bill(
            agent, "2026-06-30", (1000, bracket_1), (1000, bracket_2)
        ).action_post()
        # bracket 2 while the commissions are still in bracket 1
        bill = self._bill(
            self._agent(enasarco_type="capital"), "2026-03-31", (1000, bracket_2)
        )
        self._assert_blocked(bill, "outside the bracket")
