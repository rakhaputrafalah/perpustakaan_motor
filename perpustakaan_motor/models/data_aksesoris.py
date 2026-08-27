from odoo import models, fields

class DataAksesoris(models.Model):
    _name = 'data.aksesoris'
    _description = 'Data Aksesoris Tambahan'

    name = fields.Char(string='Nama Item', required=True) # Contoh: Helm Fullface, Jas Hujan
    stok = fields.Integer(string='Jumlah Stok', required=True)
    harga_tambahan = fields.Integer(string='Tarif Tambahan (Opsional)')