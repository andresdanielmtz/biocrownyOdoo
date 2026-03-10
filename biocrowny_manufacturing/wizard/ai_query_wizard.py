# -*- coding: utf-8 -*-
from odoo import models, fields, api


class AIQueryWizard(models.TransientModel):
    _name = 'biocrowny.ai.query.wizard'
    _description = 'Quick AI Query Wizard'

    name = fields.Char(string='Query Title', required=True, default='Quick Question')
    query = fields.Text(string='Your Question', required=True)
    context_type = fields.Selection([
        ('general', 'General Manufacturing Question'),
        ('formula', 'Formula Optimization'),
        ('quality', 'Quality Analysis'),
        ('production', 'Production Planning'),
        ('shipment', 'Shipment & Logistics'),
        ('cost', 'Cost Analysis'),
        ('safety', 'Safety & Compliance'),
        ('market', 'Market Insights'),
    ], string='Context', default='general', required=True)

    def action_ask_ai(self):
        """Create an AI query record and immediately send it."""
        self.ensure_one()
        ai_record = self.env['biocrowny.ai.assistant'].create({
            'name': self.name,
            'query': self.query,
            'context_type': self.context_type,
        })
        ai_record.action_send_query()
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'biocrowny.ai.assistant',
            'res_id': ai_record.id,
            'view_mode': 'form',
            'target': 'current',
        }
