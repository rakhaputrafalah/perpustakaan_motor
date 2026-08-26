from odoo import models, fields

class Pembayaran(models.Model):
    _name = 'pembayaran.transaksi'
    _description = 'Pembayaran Sewa'

    sewa_id = fields.Many2one('sewa.motor', string='Transaksi Sewa', required=True)
    total_tagihan = fields.Integer(string='Total Tagihan (Rp)', required=True)
    jumlah_bayar = fields.Integer(string='Jumlah Dibayar (Rp)', required=True)
    
    metode_pembayaran = fields.Selection([
        ('cash', 'Tunai'),
        ('transfer', 'Transfer Bank'),
        ('qr', 'QR Code (Self-Service)')
    ], string='Metode Pembayaran', default='cash')
    
    status_pembayaran = fields.Selection([
        ('belum', 'Belum Lunas'),
        ('dp', 'DP (Uang Muka)'),
        ('lunas', 'Lunas')
    ], string='Status Pembayaran', default='belum')