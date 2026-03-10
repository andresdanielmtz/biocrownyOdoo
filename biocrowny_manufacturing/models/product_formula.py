# -*- coding: utf-8 -*-
from odoo import models, fields, api
from odoo.exceptions import ValidationError


class ProductFormula(models.Model):
    _name = 'biocrowny.product.formula'
    _description = 'Product Formula / Recipe'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'name asc'

    name = fields.Char(
        string='Formula Name',
        required=True,
        tracking=True,
        help='Name of the cleaning product formula (e.g., "LavaPro All-Purpose Cleaner")'
    )
    reference = fields.Char(
        string='Internal Reference',
        readonly=True,
        copy=False,
        default='New'
    )
    category = fields.Selection([
        ('detergent_liquid', 'Liquid Detergent'),
        ('detergent_powder', 'Powder Detergent'),
        ('detergent_pods', 'Detergent Pods'),
        ('fabric_softener', 'Fabric Softener'),
        ('bleach', 'Bleach'),
        ('disinfectant', 'Disinfectant'),
        ('glass_cleaner', 'Glass Cleaner'),
        ('floor_cleaner', 'Floor Cleaner'),
        ('degreaser', 'Degreaser'),
        ('hand_soap', 'Hand Soap'),
        ('dish_soap', 'Dish Soap'),
        ('multi_purpose', 'Multi-Purpose Cleaner'),
        ('bathroom_cleaner', 'Bathroom Cleaner'),
        ('industrial', 'Industrial Cleaner'),
        ('other', 'Other'),
    ], string='Category', required=True, tracking=True)

    state = fields.Selection([
        ('draft', 'Draft'),
        ('testing', 'Testing'),
        ('approved', 'Approved'),
        ('production', 'In Production'),
        ('discontinued', 'Discontinued'),
    ], string='Status', default='draft', tracking=True)

    description = fields.Text(string='Description')
    ph_level = fields.Float(string='pH Level', digits=(4, 2))
    concentration = fields.Float(string='Concentration (%)', digits=(5, 2))
    shelf_life_months = fields.Integer(string='Shelf Life (Months)', default=24)
    fragrance = fields.Char(string='Fragrance')
    color = fields.Char(string='Color')
    volume_ml = fields.Float(string='Standard Volume (mL)', digits=(10, 2))
    weight_kg = fields.Float(string='Standard Weight (kg)', digits=(10, 3))

    # Cost fields
    unit_cost = fields.Float(string='Unit Production Cost', digits=(12, 2), tracking=True)
    selling_price = fields.Float(string='Suggested Selling Price', digits=(12, 2), tracking=True)
    margin = fields.Float(
        string='Margin (%)',
        compute='_compute_margin',
        store=True,
        digits=(6, 2)
    )

    # Relations
    raw_material_ids = fields.One2many(
        'biocrowny.formula.material.line', 'formula_id',
        string='Raw Materials'
    )
    production_batch_ids = fields.One2many(
        'biocrowny.production.batch', 'formula_id',
        string='Production Batches'
    )
    shipment_line_ids = fields.One2many(
        'biocrowny.shipment.line', 'formula_id',
        string='Shipment Lines'
    )

    # Computed
    total_material_cost = fields.Float(
        string='Total Material Cost',
        compute='_compute_total_material_cost',
        store=True,
        digits=(12, 2)
    )
    batch_count = fields.Integer(
        string='Batch Count',
        compute='_compute_batch_count'
    )

    # Timestamps
    created_date = fields.Datetime(
        string='Created On',
        default=fields.Datetime.now,
        readonly=True
    )
    approved_date = fields.Datetime(string='Approved On', readonly=True)
    last_produced_date = fields.Datetime(string='Last Produced', readonly=True)

    # Safety
    hazard_class = fields.Selection([
        ('none', 'None'),
        ('irritant', 'Irritant'),
        ('corrosive', 'Corrosive'),
        ('flammable', 'Flammable'),
        ('toxic', 'Toxic'),
        ('oxidizer', 'Oxidizer'),
    ], string='Hazard Classification', default='none')
    safety_data_sheet = fields.Binary(string='Safety Data Sheet (SDS)')
    safety_data_sheet_filename = fields.Char(string='SDS Filename')
    handling_instructions = fields.Text(string='Handling Instructions')

    image = fields.Image(string='Product Image', max_width=512, max_height=512)

    _reference_unique = models.Constraint(
        'UNIQUE(reference)',
        'Formula reference must be unique!',
    )

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('reference', 'New') == 'New':
                vals['reference'] = self.env['ir.sequence'].next_by_code(
                    'biocrowny.product.formula'
                ) or 'New'
        return super().create(vals_list)

    @api.depends('unit_cost', 'selling_price')
    def _compute_margin(self):
        for record in self:
            if record.selling_price > 0:
                record.margin = ((record.selling_price - record.unit_cost) / record.selling_price) * 100
            else:
                record.margin = 0.0

    @api.depends('raw_material_ids.subtotal')
    def _compute_total_material_cost(self):
        for record in self:
            record.total_material_cost = sum(record.raw_material_ids.mapped('subtotal'))

    def _compute_batch_count(self):
        for record in self:
            record.batch_count = len(record.production_batch_ids)

    def action_approve(self):
        self.write({
            'state': 'approved',
            'approved_date': fields.Datetime.now(),
        })

    def action_start_production(self):
        self.write({'state': 'production'})

    def action_discontinue(self):
        self.write({'state': 'discontinued'})

    def action_reset_draft(self):
        self.write({'state': 'draft', 'approved_date': False})

    def action_start_testing(self):
        self.write({'state': 'testing'})


class FormulaMaterialLine(models.Model):
    _name = 'biocrowny.formula.material.line'
    _description = 'Formula Material Line'
    _order = 'sequence asc'

    sequence = fields.Integer(string='Sequence', default=10)
    formula_id = fields.Many2one(
        'biocrowny.product.formula',
        string='Formula',
        required=True,
        ondelete='cascade'
    )
    raw_material_id = fields.Many2one(
        'biocrowny.raw.material',
        string='Raw Material',
        required=True
    )
    quantity = fields.Float(string='Quantity', required=True, digits=(12, 4))
    uom = fields.Selection([
        ('kg', 'Kilograms'),
        ('g', 'Grams'),
        ('l', 'Liters'),
        ('ml', 'Milliliters'),
        ('unit', 'Units'),
    ], string='Unit of Measure', required=True, default='kg')
    unit_price = fields.Float(
        string='Unit Price',
        related='raw_material_id.unit_price',
        readonly=True,
        digits=(12, 4)
    )
    subtotal = fields.Float(
        string='Subtotal',
        compute='_compute_subtotal',
        store=True,
        digits=(12, 2)
    )
    percentage = fields.Float(string='Percentage in Formula (%)', digits=(6, 2))
    notes = fields.Char(string='Notes')

    @api.depends('quantity', 'unit_price')
    def _compute_subtotal(self):
        for line in self:
            line.subtotal = line.quantity * line.unit_price
