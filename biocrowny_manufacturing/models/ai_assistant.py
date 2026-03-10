# -*- coding: utf-8 -*-
import json
import logging
import requests
from odoo import models, fields, api
from odoo.exceptions import UserError

_logger = logging.getLogger(__name__)

GEMINI_API_URL = "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-pro-preview-05-06:generateContent"


class AIAssistant(models.Model):
    _name = 'biocrowny.ai.assistant'
    _description = 'AI Assistant (Gemini Pro 2.5)'
    _order = 'create_date desc'

    name = fields.Char(string='Query Title', required=True)
    query = fields.Text(string='Question / Prompt', required=True)
    response = fields.Html(string='AI Response', readonly=True)
    raw_response = fields.Text(string='Raw Response', readonly=True)
    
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

    state = fields.Selection([
        ('draft', 'Draft'),
        ('sent', 'Sent'),
        ('answered', 'Answered'),
        ('error', 'Error'),
    ], string='Status', default='draft')

    user_id = fields.Many2one(
        'res.users',
        string='Asked By',
        default=lambda self: self.env.user,
        readonly=True
    )
    
    error_message = fields.Text(string='Error Details', readonly=True)
    tokens_used = fields.Integer(string='Tokens Used', readonly=True)
    response_time_ms = fields.Integer(string='Response Time (ms)', readonly=True)

    created_at = fields.Datetime(
        string='Created At',
        default=fields.Datetime.now,
        readonly=True
    )
    answered_at = fields.Datetime(string='Answered At', readonly=True)

    def _get_api_key(self):
        """Retrieve the Gemini API key from system parameters."""
        api_key = self.env['ir.config_parameter'].sudo().get_param(
            'biocrowny_manufacturing.gemini_api_key', default=''
        )
        if not api_key:
            raise UserError(
                "Google Gemini API key is not configured.\n\n"
                "Please go to Settings > Technical > Parameters > System Parameters\n"
                "and create a parameter with:\n"
                "  Key: biocrowny_manufacturing.gemini_api_key\n"
                "  Value: your-gemini-api-key"
            )
        return api_key

    def _build_system_context(self):
        """Build manufacturing-specific context for the AI."""
        # Gather live data summaries
        formula_count = self.env['biocrowny.product.formula'].search_count([])
        batch_count = self.env['biocrowny.production.batch'].search_count([])
        shipment_count = self.env['biocrowny.shipment'].search_count([])
        active_batches = self.env['biocrowny.production.batch'].search_count(
            [('state', '=', 'in_progress')]
        )
        pending_shipments = self.env['biocrowny.shipment'].search_count(
            [('state', 'in', ['confirmed', 'packed', 'shipped', 'in_transit'])]
        )
        low_stock_materials = self.env['biocrowny.raw.material'].search_count(
            [('stock_status', 'in', ['low_stock', 'out_of_stock'])]
        )
        qc_failures = self.env['biocrowny.quality.control'].search_count(
            [('state', '=', 'failed')]
        )

        # Get recent formulas for context
        recent_formulas = self.env['biocrowny.product.formula'].search(
            [('state', '=', 'production')], limit=10
        )
        formula_names = ', '.join(recent_formulas.mapped('name')) if recent_formulas else 'None yet'

        context = f"""You are an AI assistant for BioCrowny, a detergent and cleaning formula 
manufacturing company. You help with production planning, quality analysis, formula optimization,
shipment logistics, cost analysis, and safety compliance.

Current Company Data Summary:
- Total Product Formulas: {formula_count}
- Active Formulas in Production: {len(recent_formulas)} ({formula_names})
- Total Production Batches: {batch_count}
- Currently In Production: {active_batches}
- Total Shipments: {shipment_count}
- Pending/In-Transit Shipments: {pending_shipments}
- Low Stock / Out of Stock Materials: {low_stock_materials}
- QC Failures: {qc_failures}

You are knowledgeable about:
- Detergent chemistry (surfactants, builders, enzymes, fragrances)
- Manufacturing processes for liquid/powder/pod detergents
- Quality control for cleaning products (pH, viscosity, concentration tests)
- Supply chain and logistics for chemical products
- Safety regulations (GHS, SDS requirements)
- Cost optimization in chemical manufacturing
- Environmental regulations for cleaning products

Always provide specific, actionable advice. Use data from the company context when relevant.
Format your responses with clear headers and bullet points for readability."""

        return context

    def _get_context_specific_prompt(self):
        """Add context-specific instructions based on query type."""
        context_prompts = {
            'formula': "Focus on chemical formulation advice, ingredient interactions, and optimization suggestions.",
            'quality': "Focus on quality control metrics, testing procedures, and root cause analysis.",
            'production': "Focus on production scheduling, capacity planning, and efficiency improvements.",
            'shipment': "Focus on logistics optimization, delivery scheduling, and shipping cost reduction.",
            'cost': "Focus on cost breakdown, margin analysis, and cost reduction opportunities.",
            'safety': "Focus on safety regulations, hazard assessment, and compliance requirements.",
            'market': "Focus on market trends, competitive analysis, and product positioning.",
            'general': "Provide comprehensive manufacturing guidance.",
        }
        return context_prompts.get(self.context_type, '')

    def action_send_query(self):
        """Send the query to Google Gemini Pro 2.5 and store the response."""
        self.ensure_one()
        import time

        api_key = self._get_api_key()
        system_context = self._build_system_context()
        context_prompt = self._get_context_specific_prompt()

        full_prompt = f"{context_prompt}\n\nUser Question: {self.query}"

        payload = {
            "contents": [
                {
                    "role": "user",
                    "parts": [{"text": full_prompt}]
                }
            ],
            "systemInstruction": {
                "parts": [{"text": system_context}]
            },
            "generationConfig": {
                "temperature": 0.7,
                "topK": 40,
                "topP": 0.95,
                "maxOutputTokens": 4096,
            },
            "safetySettings": [
                {
                    "category": "HARM_CATEGORY_HARASSMENT",
                    "threshold": "BLOCK_MEDIUM_AND_ABOVE"
                },
                {
                    "category": "HARM_CATEGORY_HATE_SPEECH",
                    "threshold": "BLOCK_MEDIUM_AND_ABOVE"
                },
                {
                    "category": "HARM_CATEGORY_SEXUALLY_EXPLICIT",
                    "threshold": "BLOCK_MEDIUM_AND_ABOVE"
                },
                {
                    "category": "HARM_CATEGORY_DANGEROUS_CONTENT",
                    "threshold": "BLOCK_MEDIUM_AND_ABOVE"
                }
            ]
        }

        headers = {"Content-Type": "application/json"}
        url = f"{GEMINI_API_URL}?key={api_key}"

        start_time = time.time()
        try:
            self.write({'state': 'sent'})
            
            response = requests.post(
                url,
                headers=headers,
                json=payload,
                timeout=60
            )
            
            elapsed_ms = int((time.time() - start_time) * 1000)

            if response.status_code == 200:
                result = response.json()
                
                # Extract response text
                candidates = result.get('candidates', [])
                if candidates:
                    parts = candidates[0].get('content', {}).get('parts', [])
                    response_text = '\n'.join(p.get('text', '') for p in parts)
                else:
                    response_text = "No response generated."

                # Get token count
                usage = result.get('usageMetadata', {})
                tokens = usage.get('totalTokenCount', 0)

                # Convert markdown-like text to basic HTML
                html_response = self._markdown_to_html(response_text)

                self.write({
                    'response': html_response,
                    'raw_response': response_text,
                    'state': 'answered',
                    'tokens_used': tokens,
                    'response_time_ms': elapsed_ms,
                    'answered_at': fields.Datetime.now(),
                    'error_message': False,
                })
            else:
                error_detail = response.text
                try:
                    error_json = response.json()
                    error_detail = error_json.get('error', {}).get('message', response.text)
                except Exception:
                    pass

                self.write({
                    'state': 'error',
                    'error_message': f"API Error ({response.status_code}): {error_detail}",
                    'response_time_ms': elapsed_ms,
                })

        except requests.exceptions.Timeout:
            self.write({
                'state': 'error',
                'error_message': "Request timed out after 60 seconds.",
            })
        except requests.exceptions.ConnectionError:
            self.write({
                'state': 'error',
                'error_message': "Could not connect to Google Gemini API. Check your internet connection.",
            })
        except Exception as e:
            _logger.exception("Gemini API error")
            self.write({
                'state': 'error',
                'error_message': f"Unexpected error: {str(e)}",
            })

    def action_retry(self):
        """Retry a failed query."""
        self.write({
            'state': 'draft',
            'error_message': False,
            'response': False,
            'raw_response': False,
        })
        self.action_send_query()

    def action_reset(self):
        """Reset to draft state."""
        self.write({
            'state': 'draft',
            'response': False,
            'raw_response': False,
            'error_message': False,
            'tokens_used': 0,
            'response_time_ms': 0,
            'answered_at': False,
        })

    @staticmethod
    def _markdown_to_html(text):
        """Convert basic markdown formatting to HTML."""
        import re
        
        # Escape HTML entities
        text = text.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
        
        lines = text.split('\n')
        html_lines = []
        in_list = False
        in_code_block = False

        for line in lines:
            stripped = line.strip()
            
            # Code blocks
            if stripped.startswith('```'):
                if in_code_block:
                    html_lines.append('</pre>')
                    in_code_block = False
                else:
                    html_lines.append('<pre style="background:#f5f5f5;padding:10px;border-radius:4px;overflow-x:auto;">')
                    in_code_block = True
                continue
            
            if in_code_block:
                html_lines.append(line)
                continue

            # Headers
            if stripped.startswith('### '):
                html_lines.append(f'<h4>{stripped[4:]}</h4>')
                continue
            elif stripped.startswith('## '):
                html_lines.append(f'<h3>{stripped[3:]}</h3>')
                continue
            elif stripped.startswith('# '):
                html_lines.append(f'<h2>{stripped[2:]}</h2>')
                continue

            # Bold
            line = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', line)
            # Italic
            line = re.sub(r'\*(.+?)\*', r'<em>\1</em>', line)
            # Inline code
            line = re.sub(r'`(.+?)`', r'<code>\1</code>', line)

            # Bullet lists
            if stripped.startswith('- ') or stripped.startswith('* '):
                if not in_list:
                    html_lines.append('<ul>')
                    in_list = True
                html_lines.append(f'<li>{stripped[2:]}</li>')
                continue
            elif stripped.startswith(tuple(f'{i}. ' for i in range(1, 10))):
                if not in_list:
                    html_lines.append('<ol>')
                    in_list = True
                content = re.sub(r'^\d+\.\s', '', stripped)
                html_lines.append(f'<li>{content}</li>')
                continue
            else:
                if in_list:
                    html_lines.append('</ul>' if html_lines[-2].startswith('<li>') else '</ol>')
                    in_list = False

            # Empty lines = paragraphs
            if stripped == '':
                html_lines.append('<br/>')
            else:
                html_lines.append(f'<p>{line}</p>')

        if in_list:
            html_lines.append('</ul>')
        if in_code_block:
            html_lines.append('</pre>')

        return '\n'.join(html_lines)


class AIAssistantConfig(models.TransientModel):
    _name = 'biocrowny.ai.config'
    _description = 'AI Assistant Configuration'

    gemini_api_key = fields.Char(
        string='Gemini API Key',
        help='Your Google Gemini Pro 2.5 API key'
    )

    def action_save_config(self):
        """Save the Gemini API key to system parameters."""
        self.env['ir.config_parameter'].sudo().set_param(
            'biocrowny_manufacturing.gemini_api_key',
            self.gemini_api_key or ''
        )
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': 'Success',
                'message': 'Gemini API key saved successfully!',
                'type': 'success',
                'sticky': False,
            }
        }

    @api.model
    def default_get(self, fields_list):
        res = super().default_get(fields_list)
        if 'gemini_api_key' in fields_list:
            res['gemini_api_key'] = self.env['ir.config_parameter'].sudo().get_param(
                'biocrowny_manufacturing.gemini_api_key', default=''
            )
        return res
