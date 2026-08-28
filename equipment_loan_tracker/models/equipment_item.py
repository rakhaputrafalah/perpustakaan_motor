from odoo import models, fields

class EquipmentItem(models.Model):
    _name = 'equipment.item'
    _description = 'Master Data Alat'

    name = fields.Char(string='Nama Alat', required=True)
    code = fields.Char(string='Kode Inventaris', required=True, copy=False)
    category = fields.Selection([
        ('laptop', 'Laptop'),
        ('proyektor', 'Proyektor'),
        ('kabel', 'Kabel'),
        ('kamera', 'Kamera'),
        ('tripod', 'Tripod'),
        ('monitor', 'Monitor')
    ], string='Kategori', required=True)
    state = fields.Selection([
        ('available', 'Tersedia'),
        ('on_loan', 'Dipinjam'),
        ('damaged', 'Rusak')
    ], string='Status', default='available')
    lokasi_penyimpanan = fields.Char(string='Lokasi Penyimpanan')
    notes = fields.Text(string='Catatan')