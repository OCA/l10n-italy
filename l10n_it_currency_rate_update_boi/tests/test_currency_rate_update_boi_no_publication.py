# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import json
from datetime import date
from unittest import mock

from odoo import fields
from odoo.tests import TransactionCase, tagged

_requests_get = (
    "odoo.addons.l10n_it_currency_rate_update_boi.models."
    "res_currency_rate_provider_BOI.requests.get"
)

# Bank of Italy publishes on TARGET working days only; on other days the
# endpoint answers with an empty list of rates.
_PUBLISHED = {
    "2026-12-04": [
        {"isoCode": "USD", "avgRate": "1.0801"},
        {"isoCode": "AED", "avgRate": "3.9667"},
        {"isoCode": "INR", "avgRate": "100.4270"},
    ],
}


def _fake_boi_get(url, **kwargs):
    ref_date = url.split("referenceDate=")[1].split("&")[0]
    rates = _PUBLISHED.get(ref_date, [])
    response = mock.Mock()
    response.content = json.dumps({"rates": rates}).encode()
    return response


@tagged("post_install", "-at_install")
class TestCurrencyRateUpdateBOINoPublication(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.provider = cls.env["res.currency.rate.provider"].create(
            {
                "service": "BOI",
                "currency_ids": [
                    fields.Command.set(
                        [cls.env.ref("base.USD").id, cls.env.ref("base.AED").id]
                    )
                ],
            }
        )

    def test_non_eur_base_skips_days_without_publication(self):
        """A weekend in the range must not abort the whole fetch."""
        with mock.patch(_requests_get, side_effect=_fake_boi_get):
            content = self.provider._obtain_rates(
                "INR", ["USD", "AED"], date(2026, 12, 4), date(2026, 12, 6)
            )

        self.assertEqual(list(content), ["2026-12-04"])
        friday = content["2026-12-04"]
        self.assertAlmostEqual(float(friday["USD"]), 1.0801 / 100.4270)
        self.assertAlmostEqual(float(friday["AED"]), 3.9667 / 100.4270)
        self.assertAlmostEqual(float(friday["EUR"]), 1 / 100.4270)
