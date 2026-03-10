# -*- coding: utf-8 -*-
from odoo import models, fields, api


class Supplier(models.Model):
    _name = 'biocrowny.supplier'
    _description = 'Supplier'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'name asc'

    name = fields.Char(string='Supplier Name', required=True, tracking=True)
    reference = fields.Char(string='Supplier Code', readonly=True, copy=False, default='New')
    
    supplier_type = fields.Selection([
        ('raw_material', 'Raw Material Supplier'),
        ('packaging', 'Packaging Supplier'),
        ('chemical', 'Chemical Supplier'),
        ('equipment', 'Equipment Supplier'),
        ('logistics', 'Logistics Provider'),
        ('other', 'Other'),
    ], string='Supplier Type', required=True, tracking=True)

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
    ], string='Payment Terms', default='net_30')
    
    # Quality
    rating = fields.Selection([
        ('1', '1 - Poor'),
        ('2', '2 - Below Average'),
        ('3', '3 - Average'),
        ('4', '4 - Good'),
        ('5', '5 - Excellent'),
    ], string='Rating', default='3')
    certified = fields.Boolean(string='Certified Supplier', default=False)
    certification_details = fields.Text(string='Certification Details')
    lead_time_days = fields.Integer(string='Average Lead Time (Days)')

    # Relations
    material_ids = fields.One2many(
        'biocrowny.raw.material', 'supplier_id',
        string='Supplied Materials'
    )
    material_count = fields.Integer(
        string='Material Count',
        compute='_compute_material_count'
    )
    shipment_ids = fields.One2many(
        'biocrowny.shipment', 'supplier_id',
        string='Inbound Shipments'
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
        'Supplier code must be unique!',
    )

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('reference', 'New') == 'New':
                vals['reference'] = self.env['ir.sequence'].next_by_code(
                    'biocrowny.supplier'
                ) or 'New'
        return super().create(vals_list)

    def _compute_material_count(self):
        for record in self:
            record.material_count = len(record.material_ids)
