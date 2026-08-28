from odoo import models, fields

class DataMotor(models.Model):
    _name = 'data.motor'
    _description = 'Inventaris Data Motor'

    name = fields.Char(string='Merk/Tipe Motor', required=True)
    plat_nomor = fields.Char(string='Plat Nomor', required=True)
    tahun = fields.Char(string='Tahun Keluaran')
    
    # Ini relasi Many2one yang mengambil data dari kategori.motor
    kategori_id = fields.Many2one('kategori.motor', string='Kategori Motor', required=True)
    
    status = fields.Selection([
        ('tersedia', 'Tersedia'),
        ('disewa', 'Sedang Disewa'),
        ('servis', 'Dalam Perawatan')
    ], string='Status Kendaraan', default='tersedia')