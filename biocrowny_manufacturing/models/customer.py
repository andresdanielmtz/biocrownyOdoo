# -*- coding: utf-8 -*-
from odoo import models, fields, api


class Customer(models.Model):
    _name = 'biocrowny.customer'
    _description = 'Customer'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'name asc'

    name = fields.Char(string='Customer Name', required=True, tracking=True)
    reference = fields.Char(string='Customer Code', readonly=True, copy=False, default='New')
    
    customer_type = fields.Selection([
        ('wholesale', 'Wholesaler'),
        ('retail', 'Retailer'),
        ('distributor', 'Distributor'),
        ('industrial', 'Industrial Client'),
        ('government', 'Government'),
        ('export', 'Export Client'),
        ('other', 'Other'),
    ], string='Customer Type', required=True, tracking=True)

    # Contact
    contact_person = fields.Char(string='Contact Person')
    email = fields.Char(string='Email')
    phone = fields.Char(string='Phone')
    mobile = fields.Char(string='Mobile')
    website = fields.Char(string='Website')
    
    # Address
    street = fields.Char(string='Street')
    street2 = fields.Char(string='Street 2')
    city = fields.Char(string='City')
    state_id = fields.Many2one('res.country.state', string='State')
    country_id = fields.Many2one('res.country', string='Country')
    zip_code = fields.Char(string='ZIP Code')

    # Business
    tax_id = fields.Char(string='Tax ID / VAT')
    payment_terms = fields.Selection([
        ('immediate', 'Immediate Payment'),
        ('net_15', 'Net 15'),
        ('net_30', 'Net 30'),
        ('net_45', 'Net 45'),
        ('net_60', 'Net 60'),
        ('net_90', 'Net 90'),
    ], string='Payment Terms', default='net_30')
    credit_limit = fields.Float(string='Credit Limit', digits=(12, 2))

    # Relations
    shipment_ids = fields.One2many(
        'biocrowny.shipment', 'customer_id',
        string='Shipments'
    )
    shipment_count = fields.Integer(
        string='Shipment Count',
        compute='_compute_shipment_count'
    )
    total_revenue = fields.Float(
        string='Total Revenue',
        compute='_compute_total_revenue',
        digits=(14, 2)
    )

    notes = fields.Text(string='Internal Notes')
    active = fields.Boolean(string='Active', default=True)
    image = fields.Image(string='Logo', max_width=256, max_height=256)

    registered_at = fields.Datetime(
        string='Registered At',
        default=fields.Datetime.now,
        readonly=True
    )

    _reference_unique = models.Constraint(
        'UNIQUE(reference)',
        'Customer code must be unique!',
    )

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('reference', 'New') == 'New':
                vals['reference'] = self.env['ir.sequence'].next_by_code(
                    'biocrowny.customer'
                ) or 'New'
        return super().create(vals_list)

    def _compute_shipment_count(self):
        for record in self:
            record.shipment_count = len(record.shipment_ids)

    def _compute_total_revenue(self):
        for record in self:
            record.total_revenue = sum(
                record.shipment_ids.filtered(
                    lambda s: s.state == 'delivered'
                ).mapped('total_value')
            )
