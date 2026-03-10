# -*- coding: utf-8 -*-
import json
from odoo import http
from odoo.http import request


class DashboardController(http.Controller):

    @http.route('/biocrowny/dashboard/data', type='jsonrpc', auth='user')
    def get_dashboard_data(self):
        """API endpoint to fetch dashboard KPI data."""
        return request.env['biocrowny.dashboard'].get_dashboard_data()

    @http.route('/biocrowny/ai/quick_query', type='jsonrpc', auth='user')
    def quick_ai_query(self, query, context_type='general'):
        """API endpoint for quick AI queries from the dashboard."""
        ai_record = request.env['biocrowny.ai.assistant'].create({
            'name': 'Dashboard Quick Query',
            'query': query,
            'context_type': context_type,
        })
        ai_record.action_send_query()
        return {
            'id': ai_record.id,
            'state': ai_record.state,
            'response': ai_record.raw_response or '',
            'error': ai_record.error_message,
        }
