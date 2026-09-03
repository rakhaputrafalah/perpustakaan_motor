from odoo import models, fields

class ProductTemplate(models.Model):
    _inherit = 'product.template'

    lost_penalty_fee = fields.Float(
        string='Nominal Denda Kehilangan',
        help='Nominal denda khusus jika barang ini hilang. Jika diisi 0, sistem akan otomatis menggunakan Harga Jual (Sales Price).'
    )