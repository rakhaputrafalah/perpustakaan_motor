from odoo import models, fields, api, exceptions

class EquipmentLoan(models.Model):
    _name = 'equipment.loan'
    _description = 'Transaksi Peminjaman'

    name = fields.Char(string='Referensi', compute='_compute_name', store=True)
    borrower_id = fields.Many2one('res.partner', string='Peminjam', required=True)
    loan_date = fields.Date(string='Tanggal Pinjam', default=fields.Date.context_today)
    due_date = fields.Date(string='Tenggat Waktu')
    return_date = fields.Date(string='Tanggal Kembali')
    
    state = fields.Selection([
        ('draft', 'Draft'),
        ('ongoing', 'Berjalan'),
        ('returned', 'Dikembalikan'),
        ('late', 'Terlambat'),
        ('lost', 'Hilang')
    ], string='Status Transaksi', default='draft', readonly=True)

    loan_line_ids = fields.One2many('equipment.loan.line', 'loan_id', string='Daftar Alat')

    picking_id = fields.Many2one('stock.picking', string='Referensi Pengiriman Stok', readonly=True)
    invoice_id = fields.Many2one('account.move', string='Invoice Denda', readonly=True)

    @api.depends('borrower_id', 'loan_line_ids.product_id')
    def _compute_name(self):
        for record in self:
            if record.borrower_id:
                alat_list = record.loan_line_ids.mapped('product_id.name')
                if alat_list:
                    nama_alat_gabungan = ", ".join(alat_list)
                    record.name = f"{nama_alat_gabungan} - {record.borrower_id.name}"
                else:
                    record.name = f"Peminjaman - {record.borrower_id.name}"
            else:
                record.name = "Transaksi Baru"

    @api.constrains('loan_line_ids', 'state')
    def _check_stock_availability(self):
        for record in self:
            if record.state == 'draft':
                for line in record.loan_line_ids:
                    if line.product_id.qty_available < 1:
                        raise exceptions.ValidationError(f"Tahan! Stok '{line.product_id.name}' di gudang saat ini kosong (0).")

    def write(self, vals):
        if 'state' in vals:
            for record in self:
                old_state = record.state
                new_state = vals.get('state')
                
                if old_state != new_state:
                    self.env['loan.status.history'].create({
                        'loan_id': record.id,
                        'old_state': old_state,
                        'new_state': new_state,
                        'changed_at': fields.Datetime.now()
                    })
        return super(EquipmentLoan, self).write(vals)

    def action_confirm(self):
        for record in self:
            if not record.loan_line_ids:
                raise exceptions.ValidationError("Daftar alat tidak boleh kosong! Masukkan minimal 1 alat.")
            if not record.due_date:
                raise exceptions.ValidationError("Jangan lupa isi Tenggat Waktu sebelum mengonfirmasi peminjaman!")
            
            # --- INTEGRASI INVENTORY: BARANG KELUAR ---
            stock_location = self.env.ref('stock.stock_location_stock')
            customer_location = self.env.ref('stock.stock_location_customers')
            picking_type_out = self.env.ref('stock.picking_type_out')
            
            picking = self.env['stock.picking'].create({
                'partner_id': record.borrower_id.id,
                'picking_type_id': picking_type_out.id,
                'location_id': stock_location.id,
                'location_dest_id': customer_location.id,
                'origin': record.name, 
            })
            
            for line in record.loan_line_ids:
                self.env['stock.move'].create({
                    'name': f"Peminjaman {line.product_id.name}",
                    'product_id': line.product_id.id,
                    'product_uom_qty': 1.0,
                    'product_uom': line.product_id.uom_id.id,
                    'picking_id': picking.id,
                    'location_id': stock_location.id,
                    'location_dest_id': customer_location.id,
                })
            
            picking.action_confirm()
            picking.action_assign()
            
            # PAKSA AMBIL STOK & VALIDASI UNTUK ODOO 18
            for move in picking.move_ids:
                move.quantity = move.product_uom_qty 
                move.picked = True
                
            picking._action_done()
            
            record.write({
                'picking_id': picking.id,
                'state': 'ongoing'
            })

    def action_return(self):
        for record in self:
            # --- INTEGRASI INVENTORY: BARANG MASUK KEMBALI ---
            stock_location = self.env.ref('stock.stock_location_stock')
            customer_location = self.env.ref('stock.stock_location_customers')
            picking_type_in = self.env.ref('stock.picking_type_in')
            
            picking_return = self.env['stock.picking'].create({
                'partner_id': record.borrower_id.id,
                'picking_type_id': picking_type_in.id,
                'location_id': customer_location.id,
                'location_dest_id': stock_location.id,
                'origin': f"Pengembalian {record.name}",
            })
            
            for line in record.loan_line_ids:
                self.env['stock.move'].create({
                    'name': f"Pengembalian {line.product_id.name}",
                    'product_id': line.product_id.id,
                    'product_uom_qty': 1.0,
                    'product_uom': line.product_id.uom_id.id,
                    'picking_id': picking_return.id,
                    'location_id': customer_location.id,
                    'location_dest_id': stock_location.id,
                })
                
            picking_return.action_confirm()
            picking_return.action_assign()
            
            # PAKSA KEMBALIKAN STOK & VALIDASI UNTUK ODOO 18
            for move in picking_return.move_ids:
                move.quantity = move.product_uom_qty
                move.picked = True
                
            picking_return._action_done()
            
            record.write({
                'state': 'returned',
                'return_date': fields.Date.today() if not record.return_date else record.return_date
            })

    def action_late(self):
        for record in self:
            record.state = 'late'

    def action_lost(self):
        for record in self:
            if not record.invoice_id:
                invoice_lines = []
                for line in record.loan_line_ids:
                    # Fallback ke list_price bawaan Odoo jika lost_penalty_fee tidak ada
                    penalty_price = getattr(line.product_id, 'lost_penalty_fee', line.product_id.list_price) or line.product_id.list_price
                    
                    invoice_lines.append((0, 0, {
                        'product_id': line.product_id.id,
                        'quantity': 1,
                        'price_unit': penalty_price,
                        'name': f"Denda Kehilangan Alat: {line.product_id.name}"
                    }))

                # Generate account.move (Invoice)
                invoice = self.env['account.move'].create({
                    'move_type': 'out_invoice',
                    'partner_id': record.borrower_id.id,
                    'invoice_date': fields.Date.context_today(record),
                    'invoice_line_ids': invoice_lines,
                })
                
                record.write({
                    'invoice_id': invoice.id,
                    'state': 'lost'
                })


class EquipmentLoanLine(models.Model):
    _name = 'equipment.loan.line'
    _description = 'Baris Rincian Peminjaman'

    loan_id = fields.Many2one('equipment.loan', string='Referensi Peminjaman', ondelete='cascade')
    product_id = fields.Many2one('product.product', string='Barang (Alat)', required=True)
    notes = fields.Text(string='Catatan Kondisi')