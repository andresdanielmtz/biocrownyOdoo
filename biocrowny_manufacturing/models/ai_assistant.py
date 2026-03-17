# -*- coding: utf-8 -*-
import json
import logging
import requests
from odoo import models, fields, api
from odoo.exceptions import UserError

_logger = logging.getLogger(__name__)

GEMINI_API_URL = "https://generativelanguage.googleapis.com/v1beta/models/gemini-3.1-flash-lite-preview:generateContent"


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
                "La clave API de Google Gemini no está configurada.\n\n"
                "Por favor ve a Ajustes > Técnico > Parámetros > Parámetros del Sistema\n"
                "y crea un parámetro con:\n"
                "  Clave: biocrowny_manufacturing.gemini_api_key\n"
                "  Valor: tu-clave-api-gemini"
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

        context = f"""Eres el asistente de manufactura de BioCrowny con IA. Este es un entorno DEMO.

Datos actuales: {formula_count} fórmulas ({len(recent_formulas)} activas: {formula_names}), \
{batch_count} lotes ({active_batches} en progreso), {shipment_count} envíos \
({pending_shipments} pendientes), {low_stock_materials} materiales con stock bajo, {qc_failures} fallas de calidad.

REGLAS:
- Mantén las respuestas CORTAS (3-5 puntos máximo). Esto es una demo, no una consulta completa.
- Responde SOLO EN ESPAÑOL y en TEXTO PLANO. Sin etiquetas HTML, sin formato markdown, sin sintaxis especial.
- Escribe oraciones normales y usa saltos de línea para separar puntos.
- Sé amigable, conciso y haz referencia a los datos de la empresa cuando sea relevante.
- Termina con una breve pregunta de seguimiento."""

        return context

    def _get_context_specific_prompt(self):
        """Add context-specific instructions based on query type."""
        context_prompts = {
            'formula': "Enfócate en consejos de formulación química, interacciones de ingredientes y sugerencias de optimización.",
            'quality': "Enfócate en métricas de control de calidad, procedimientos de prueba y análisis de causa raíz.",
            'production': "Enfócate en programación de producción, planificación de capacidad y mejoras de eficiencia.",
            'shipment': "Enfócate en optimización logística, programación de entregas y reducción de costos de envío.",
            'cost': "Enfócate en desglose de costos, análisis de márgenes y oportunidades de reducción de costos.",
            'safety': "Enfócate en regulaciones de seguridad, evaluación de riesgos y requisitos de cumplimiento.",
            'market': "Enfócate en tendencias de mercado, análisis competitivo y posicionamiento de producto.",
            'general': "Proporciona orientación integral sobre manufactura.",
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
                    response_text = "No se generó respuesta."

                # Get token count
                usage = result.get('usageMetadata', {})
                tokens = usage.get('totalTokenCount', 0)

                # Store plain text as-is, wrapped to preserve line breaks
                html_response = f'<div style="white-space: pre-line;">{response_text}</div>'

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
                'error_message': "La solicitud excedió el tiempo de espera de 60 segundos.",
            })
        except requests.exceptions.ConnectionError:
            self.write({
                'state': 'error',
                'error_message': "No se pudo conectar a la API de Google Gemini. Verifica tu conexión a internet.",
            })
        except Exception as e:
            _logger.exception("Gemini API error")
            self.write({
                'state': 'error',
                'error_message': f"Error inesperado: {str(e)}",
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
        """Clean up AI response into safe HTML."""
        import re

        # If the response already looks like HTML, return as-is
        if '<p>' in text or '<ul>' in text or '<h' in text:
            return text.strip()

        # Fallback: minimal markdown-to-html for any non-HTML responses
        text = text.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
        text = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', text)
        text = re.sub(r'\*(.+?)\*', r'<em>\1</em>', text)
        text = re.sub(r'`(.+?)`', r'<code>\1</code>', text)

        paragraphs = text.strip().split('\n\n')
        html_parts = []
        for para in paragraphs:
            para = para.strip()
            if not para:
                continue
            lines = para.split('\n')
            if all(l.strip().startswith('- ') for l in lines if l.strip()):
                items = ''.join(f'<li>{l.strip()[2:]}</li>' for l in lines if l.strip())
                html_parts.append(f'<ul>{items}</ul>')
            else:
                html_parts.append(f'<p>{para}</p>')

        return '\n'.join(html_parts)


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
                'title': 'Éxito',
                'message': '¡Clave API de Gemini guardada exitosamente!',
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
