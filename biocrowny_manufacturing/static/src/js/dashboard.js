/** @odoo-module **/

import { registry } from "@web/core/registry";
import { Component, onWillStart, useState } from "@odoo/owl";
import { useService } from "@web/core/utils/hooks";
import { rpc } from "@web/core/network/rpc";

export class BiocrownyDashboard extends Component {
    static template = "biocrowny_manufacturing.Dashboard";

    setup() {
        this.orm = useService("orm");
        this.action = useService("action");
        this.state = useState({
            data: null,
            loading: true,
            aiQuery: "",
            aiResponse: "",
            aiLoading: false,
            activeTab: "overview",
        });

        onWillStart(async () => {
            await this.loadDashboardData();
        });
    }

    async loadDashboardData() {
        this.state.loading = true;
        try {
            const data = await rpc("/biocrowny/dashboard/data", {});
            this.state.data = data;
        } catch (e) {
            console.error("Dashboard data load error:", e);
        }
        this.state.loading = false;
    }

    async onRefresh() {
        await this.loadDashboardData();
    }

    setTab(tab) {
        this.state.activeTab = tab;
    }

    async onAskAI() {
        if (!this.state.aiQuery.trim()) return;
        this.state.aiLoading = true;
        this.state.aiResponse = "";
        try {
            const result = await rpc("/biocrowny/ai/quick_query", {
                query: this.state.aiQuery,
                context_type: "general",
            });
            if (result.state === "answered") {
                this.state.aiResponse = result.response;
            } else {
                this.state.aiResponse =
                    '<p class="text-danger">Error: ' +
                    (result.error || "Unknown error") +
                    "</p>";
            }
        } catch (e) {
            this.state.aiResponse =
                '<p class="text-danger">Failed to connect to AI service.</p>';
        }
        this.state.aiLoading = false;
    }

    // Navigation actions
    openShipments() {
        this.action.doAction("biocrowny_manufacturing.action_shipment_list");
    }
    openBatches() {
        this.action.doAction(
            "biocrowny_manufacturing.action_production_batch_list"
        );
    }
    openFormulas() {
        this.action.doAction(
            "biocrowny_manufacturing.action_product_formula_list"
        );
    }
    openMaterials() {
        this.action.doAction("biocrowny_manufacturing.action_raw_material_list");
    }
    openQualityChecks() {
        this.action.doAction(
            "biocrowny_manufacturing.action_quality_control_list"
        );
    }
    openCustomers() {
        this.action.doAction("biocrowny_manufacturing.action_customer_list");
    }
    openAIAssistant() {
        this.action.doAction("biocrowny_manufacturing.action_ai_query_wizard");
    }

    formatCurrency(value) {
        return new Intl.NumberFormat("en-US", {
            style: "currency",
            currency: "USD",
        }).format(value || 0);
    }

    formatNumber(value) {
        return new Intl.NumberFormat("en-US").format(value || 0);
    }
}

registry
    .category("actions")
    .add("biocrowny_dashboard", BiocrownyDashboard);
