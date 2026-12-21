// Copyright 2025 Michele Di Croce - Stesi Consulting Srl
// License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html).

import {ReportAction} from "@web/webclient/actions/reports/report_action";
import {patch} from "@web/core/utils/patch";
import {useEffect} from "@odoo/owl";

const REPORT_NAME = "l10n_it_financial_statements_report.report";
const XLSX_REPORT_NAME = "l10n_it_financial_statements_report.report_xlsx";

function toTitleCase(str) {
    return str
        .replaceAll(".", " ")
        .replace(
            /\w\S*/g,
            (txt) => `${txt.charAt(0).toUpperCase()}${txt.substr(1).toLowerCase()}`
        );
}

/**
 * Wrap every [res-model][domain] element of the report iframe
 * in a link that opens the matching list view.
 */
function enrich(component, iframe) {
    const doc = iframe.contentDocument;
    if (!doc) {
        return;
    }
    for (const element of doc.querySelectorAll("[res-model][domain]")) {
        if (element.parentNode.matches("a[data-fsr-link]")) {
            continue;
        }
        const wrapper = doc.createElement("a");
        wrapper.setAttribute("href", "#");
        wrapper.setAttribute("data-fsr-link", "1");
        wrapper.addEventListener("click", (ev) => {
            ev.preventDefault();
            component.action.doAction({
                type: "ir.actions.act_window",
                res_model: element.getAttribute("res-model"),
                domain: element.getAttribute("domain"),
                name: toTitleCase(element.getAttribute("res-model")),
                views: [
                    [false, "list"],
                    [false, "form"],
                ],
            });
        });
        element.parentNode.insertBefore(wrapper, element);
        wrapper.appendChild(element);
    }
}

patch(ReportAction.prototype, {
    setup() {
        super.setup(...arguments);
        this.isFinancialStatementsReport = this.props.report_name === REPORT_NAME;
        if (this.isFinancialStatementsReport) {
            useEffect(
                (iframe) => {
                    if (!iframe) {
                        return;
                    }
                    const onLoad = () => enrich(this, iframe);
                    iframe.addEventListener("load", onLoad);
                    return () => iframe.removeEventListener("load", onLoad);
                },
                () => [this.iframe.el]
            );
        }
    },

    exportFinancialStatements() {
        this.action.doAction({
            type: "ir.actions.report",
            report_type: "xlsx",
            report_name: XLSX_REPORT_NAME,
            report_file: XLSX_REPORT_NAME,
            data: this.props.data || {},
            context: this.props.context || {},
            display_name: this.title,
        });
    },
});
