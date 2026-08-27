from odoo import models, fields

class PengembalianMotor(models.Model):
    _name = 'pengembalian.motor'
    _description = 'Form Pengembalian Motor'

    sewa_id = fields.Many2one('sewa.motor', string='Nomor Transaksi Sewa', required=True)
    tanggal_kembali_aktual = fields.Date(string='Tanggal Kembali Aktual', default=fields.Date.context_today, required=True)
    
    kondisi_motor = fields.Selection([
        ('aman', 'Aman/Baik'),
        ('lecet', 'Lecet/Rusak Ringan'),
        ('rusak', 'Rusak Berat')
    ], string='Kondisi Saat Dikembalikan', default='aman')
    
    denda_keterlambatan = fields.Integer(string='Denda Keterlambatan (Rp)', default=0)
    catatan = fields.Text(string='Catatan Tambahan')