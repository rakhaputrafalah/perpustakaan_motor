from odoo import models, fields

class KategoriMotor(models.Model):
    _name = 'kategori.motor'
    _description = 'Kategori dan Tarif Motor'

    name = fields.Char(string='Nama Kategori', required=True) # Contoh: Matic, Sport
    harga_sewa = fields.Integer(string='Harga Sewa per Hari', required=True)
    keterangan = fields.Text(string='Keterangan')