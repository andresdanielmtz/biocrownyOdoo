# -*- coding: utf-8 -*-
from odoo import models, fields, api


class RawMaterial(models.Model):
    _name = 'biocrowny.raw.material'
    _description = 'Raw Material'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'name asc'

    name = fields.Char(string='Material Name', required=True, tracking=True)
    reference = fields.Char(string='Internal Reference', readonly=True, copy=False, default='New')
    
    material_type = fields.Selection([
        ('surfactant', 'Surfactant'),
        ('builder', 'Builder'),
        ('solvent', 'Solvent'),
        ('enzyme', 'Enzyme'),
        ('fragrance', 'Fragrance'),
        ('colorant', 'Colorant'),
        ('preservative', 'Preservative'),
        ('thickener', 'Thickener'),
        ('acid', 'Acid'),
        ('alkali', 'Alkali'),
        ('bleaching_agent', 'Bleaching Agent'),
        ('water', 'Water'),
        ('packaging', 'Packaging Material'),
        ('other', 'Other'),
    ], string='Material Type', required=True, tracking=True)

    cas_number = fields.Char(string='CAS Number', help='Chemical Abstracts Service registry number')
    chemical_formula = fields.Char(string='Chemical Formula')
    
    supplier_id = fields.Many2one('biocrowny.supplier', string='Primary Supplier')
    
    unit_price = fields.Float(string='Unit Price', digits=(12, 4), tracking=True)
    currency_id = fields.Many2one(
        'res.currency',
        string='Currency',
        default=lambda self: self.env.company.currency_id
    )
    uom = fields.Selection([
        ('kg', 'Kilograms'),
        ('g', 'Grams'),
        ('l', 'Liters'),
        ('ml', 'Milliliters'),
        ('unit', 'Units'),
        ('ton', 'Metric Tons'),
    ], string='Unit of Measure', required=True, default='kg')

    stock_quantity = fields.Float(string='Current Stock', digits=(12, 2), tracking=True)
    minimum_stock = fields.Float(string='Minimum Stock Level', digits=(12, 2))
    stock_status = fields.Selection([
        ('in_stock', 'In Stock'),
        ('low_stock', 'Low Stock'),
        ('out_of_stock', 'Out of Stock'),
    ], string='Stock Status', compute='_compute_stock_status', store=True)

    # Safety
    hazardous = fields.Boolean(string='Hazardous Material', default=False)
    hazard_class = fields.Selection([
        ('none', 'None'),
        ('irritant', 'Irritant'),
        ('corrosive', 'Corrosive'),
        ('flammable', 'Flammable'),
        ('toxic', 'Toxic'),
        ('oxidizer', 'Oxidizer'),
        ('environmental', 'Environmental Hazard'),
    ], string='Hazard Classification', default='none')
    storage_requirements = fields.Text(string='Storage Requirements')
    
    # Tracking
    last_purchase_date = fields.Date(string='Last Purchase Date')
    last_purchase_price = fields.Float(string='Last Purchase Price', digits=(12, 4))
    
    description = fields.Text(string='Description')
    active = fields.Boolean(string='Active', default=True)

    # Timestamps
    created_date = fields.Datetime(
        string='Registered On',
        default=fields.Datetime.now,
        readonly=True
    )

    formula_line_ids = fields.One2many(
        'biocrowny.formula.material.line', 'raw_material_id',
        string='Used in Formulas'
    )

    _reference_unique = models.Constraint(
        'UNIQUE(reference)',
        'Material reference must be unique!',
    )

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('reference', 'New') == 'New':
                vals['reference'] = self.env['ir.sequence'].next_by_code(
                    'biocrowny.raw.material'
                ) or 'New'
        return super().create(vals_list)

    @api.depends('stock_quantity', 'minimum_stock')
    def _compute_stock_status(self):
        for record in self:
            if record.stock_quantity <= 0:
                record.stock_status = 'out_of_stock'
            elif record.stock_quantity <= record.minimum_stock:
                record.stock_status = 'low_stock'
            else:
                record.stock_status = 'in_stock'
