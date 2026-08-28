from odoo import models, fields

class DataPelanggan(models.Model):
    _name = 'data.pelanggan'
    _description = 'Data Penyewa'

    name = fields.Char(string='Nama Lengkap', required=True)
    nik = fields.Char(string='NIK KTP', required=True)
    no_telp = fields.Char(string='Nomor WhatsApp', required=True)
    alamat = fields.Text(string='Alamat Lengkap')