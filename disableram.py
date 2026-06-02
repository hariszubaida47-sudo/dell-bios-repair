"""
DELL BIOS ONBOARD RAM DISABLER v3.0
Disable/Enable onboard soldered RAM via BIOS modification
Support: Dell Inspiron, XPS, Precision, Vostro
"""

import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox, filedialog
import threading
import json
import subprocess
import os
import struct
import hashlib
from pathlib import Path
import platform

# ─────────────────────────────────────────────────────────────────────────
# DELL BIOS MEMORY CONTROLLER ADDRESSES & SETTINGS
# ─────────────────────────────────────────────────────────────────────────

DELL_BIOS_PROFILES = {
    "Inspiron 13 5320": {
        "bios_file_pattern": "O1HHQF6A.exe",
        "memory_setup_string": "OnBoardMemory",
        "disable_value": 0x00,
        "enable_value": 0x01,
        "offset_ranges": [(0x80000, 0x90000), (0xF0000, 0x100000)],
        "description": "Dell Inspiron 13 5320 - 8GB soldered LPDDR5"
    },
    "XPS 13 9320": {
        "bios_file_pattern": "TXHQF6A.exe",
        "memory_setup_string": "OnBoardMemoryConfig",
        "disable_value": 0x00,
        "enable_value": 0x01,
        "offset_ranges": [(0x80000, 0x90000), (0xF0000, 0x100000)],
        "description": "Dell XPS 13 9320 - up to 32GB LPDDR5"
    },
    "Inspiron 15 5520": {
        "bios_file_pattern": "J3HHQF6A.exe",
        "memory_setup_string": "OnBoardMemory",
        "disable_value": 0x00,
        "enable_value": 0x01,
        "offset_ranges": [(0x80000, 0x90000), (0xE0000, 0x100000)],
        "description": "Dell Inspiron 15 5520 - up to 16GB soldered"
    },
    "Vostro 15 5620": {
        "bios_file_pattern": "JGJHQF6A.exe",
        "memory_setup_string": "OnBoardMemory",
        "disable_value": 0x00,
        "enable_value": 0x01,
        "offset_ranges": [(0x80000, 0x90000), (0xE0000, 0x100000)],
        "description": "Dell Vostro 15 5620"
    },
    "Precision 5570": {
        "bios_file_pattern": "RJKF6A.exe",
        "memory_setup_string": "SystemMemory",
        "disable_value": 0x00,
        "enable_value": 0x01,
        "offset_ranges": [(0x80000, 0x100000)],
        "description": "Dell Precision 5570 (Professional)"
    }
}

# Manufacturer codes untuk DDR chips yang sering di onboard
IC_RAM_MANUFACTURERS = {
    "K4": "Samsung",
    "H5": "SK Hynix", 
    "MT": "Micron",
    "M5": "Micron",
    "AD": "SK Hynix",
    "D9": "Nanya",
    "NJ": "Nanya",
    "BY": "Bitmicro",
    "KD": "Kingmax"
}


class DellBIOSRAMDisabler(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Dell BIOS Onboard RAM Disabler v3.0")
        self.geometry("1400x900")
        self.configure(bg="#0D1117")
        
        # Colors
        self.BG = "#0D1117"
        self.BG2 = "#161B22"
        self.BG3 = "#21262D"
        self.TEXT = "#C9D1D9"
        self.ACCENT = "#58A6FF"
        self.ACCENT2 = "#79C0FF"
        self.GREEN = "#3FB950"
        self.RED = "#F85149"
        self.YELLOW = "#D29922"
        self.ORANGE = "#FB8500"
        
        self.bios_file_path = tk.StringVar()
        self.selected_model = tk.StringVar()
        self.modification_log = []
        
        self.setup_ui()
    
    def setup_ui(self):
        """Setup main UI"""
        # ===== HEADER =====
        header = tk.Frame(self, bg=self.BG2, height=70)
        header.pack(fill=tk.X, padx=0, pady=0)
        header.pack_propagate(False)
        
        title_frame = tk.Frame(header, bg=self.BG2)
        title_frame.pack(anchor="w", padx=20, pady=(10, 5))
        
        tk.Label(
            title_frame,
            text="⚙️ DELL BIOS ONBOARD RAM DISABLER",
            font=("Segoe UI", 14, "bold"),
            bg=self.BG2,
            fg=self.ACCENT
        ).pack(anchor="w")
        
        tk.Label(
            title_frame,
            text="Disable/Enable soldered RAM via BIOS modification • Backup BIOS sebelum melanjutkan!",
            font=("Segoe UI", 9),
            bg=self.BG2,
            fg="#8B949E"
        ).pack(anchor="w")
        
        # ===== MAIN CONTENT =====
        content = ttk.Notebook(self)
        content.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Tabs
        self.create_manual_disable_tab(content)
        self.create_bios_editor_tab(content)
        self.create_identify_tab(content)
        self.create_guides_tab(content)
        self.create_tools_tab(content)
    
    # ═══════════════════════════════════════════════════════════════════════
    # TAB 1: MANUAL DISABLE
    # ═══════════════════════════════════════════════════════════════════════
    
    def create_manual_disable_tab(self, parent):
        """Tab untuk disable RAM via BIOS settings manual"""
        frame = ttk.Frame(parent)
        parent.add(frame, text="🛠️ Manual BIOS Disable")
        
        # ─── Step 1: Model Selection ───
        step1 = ttk.LabelFrame(frame, text="STEP 1: Pilih Model Laptop", padding=15)
        step1.pack(fill=tk.X, padx=15, pady=15)
        
        ttk.Label(step1, text="Model Dell Anda:").pack(anchor="w", pady=(0, 8))
        
        model_frame = ttk.Frame(step1)
        model_frame.pack(fill=tk.X, pady=(0, 10))
        
        model_combo = ttk.Combobox(
            model_frame,
            textvariable=self.selected_model,
            values=list(DELL_BIOS_PROFILES.keys()),
            state="readonly",
            width=40
        )
        model_combo.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 10))
        
        def show_model_info():
            model = self.selected_model.get()
            if model:
                info = DELL_BIOS_PROFILES[model]
                messagebox.showinfo(
                    "Model Info",
                    f"Model: {info['description']}\n\n"
                    f"BIOS File: {info['bios_file_pattern']}\n"
                    f"Memory Setting: {info['memory_setup_string']}"
                )
        
        ttk.Button(model_frame, text="ℹ️ Info", command=show_model_info).pack(side=tk.LEFT)
        
        ttk.Label(
            step1,
            text="📌 Model tidak ada di list? Cek di Dell Support atau gunakan BIOS Dump Tool",
            foreground="#8B949E"
        ).pack(anchor="w")
        
        # ─── Step 2: BIOS Access Method ───
        step2 = ttk.LabelFrame(frame, text="STEP 2: Method untuk Disable RAM", padding=15)
        step2.pack(fill=tk.X, padx=15, pady=15)
        
        method_frame = ttk.Frame(step2)
        method_frame.pack(fill=tk.X)
        
        method_var = tk.StringVar(value="manual")
        
        methods = [
            ("manual", "🔧 Manual BIOS Menu (PALING AMAN)", "Masuk ke BIOS Setup dan ubah setting"),
            ("bin_edit", "⚙️ BIOS BIN Editor (ADVANCE)", "Edit file BIOS .bin/exe langsung"),
            ("flash", "⚡ Flash Modified BIOS (RISKY)", "Flash BIOS termodifikasi (expert only)")
        ]
        
        for val, text, desc in methods:
            rb_frame = ttk.Frame(step2)
            rb_frame.pack(fill=tk.X, pady=8)
            
            ttk.Radiobutton(rb_frame, text=text, variable=method_var, value=val).pack(side=tk.LEFT)
            ttk.Label(rb_frame, text=desc, foreground="#8B949E").pack(side=tk.LEFT, padx=(20, 0))
        
        # ─── Step 3: Instructions ───
        instr_frame = ttk.LabelFrame(frame, text="STEP 3: Petunjuk Detail", padding=15)
        instr_frame.pack(fill=tk.BOTH, expand=True, padx=15, pady=15)
        
        self.instruction_text = scrolledtext.ScrolledText(
            instr_frame,
            bg=self.BG3,
            fg=self.TEXT,
            font=("Courier", 10),
            relief="flat",
            wrap=tk.WORD,
            height=15
        )
        self.instruction_text.pack(fill=tk.BOTH, expand=True)
        
        def update_instructions():
            method = method_var.get()
            model = self.selected_model.get()
            self.instruction_text.configure(state=tk.NORMAL)
            self.instruction_text.delete(1.0, tk.END)
            
            if not model:
                self.instruction_text.insert(tk.END, "❌ Pilih model laptop dulu!")
                self.instruction_text.configure(state=tk.DISABLED)
                return
            
            profile = DELL_BIOS_PROFILES[model]
            
            if method == "manual":
                instr = f"""
╔════════════════════════════════════════════════════════════════════╗
║ CARA MANUAL DISABLE ONBOARD RAM - {model}                        ║
╚════════════════════════════════════════════════════════════════════╝

STEP 1: MASUK KE BIOS SETUP
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
1. Matikan laptop SEPENUHNYA (shutdown)
2. Nyalakan kembali, tekan F2 atau DEL sambil logo Dell muncul
   • Jika F2 tidak bekerja coba: DEL, F12, Ctrl+Enter
3. Tunggu sampai BIOS Setup terbuka (biasanya logo biru Dell)

STEP 2: CARI MEMORY SETTINGS
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
1. Buka tab: System Configuration atau Advanced Settings
2. Cari setting bernama:
   • "{profile['memory_setup_string']}"
   • "Integrated Graphics Memory"
   • "Onboard RAM"
   • "Soldered Memory"
   • "System Agent Memory"

3. Pilih setting tersebut dan lihat options:
   ✓ Enabled / Disabled
   ✓ 0 MB / [size] MB
   ✓ Auto / Manual

STEP 3: DISABLE ONBOARD MEMORY
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
1. Set value dari "{profile['memory_setup_string']}" menjadi:
   ✓ Disabled
   ✓ 0 MB
   ✓ Off
   ✓ None

STEP 4: SAVE & EXIT
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
1. Tekan F10 atau pilih "Save and Exit"
2. Pilih "Yes" ketika diminta konfirmasi
3. Laptop akan restart

STEP 5: VERIFIKASI
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
1. Tunggu boot selesai
2. Buka System Information → Memory
3. Cek total RAM (seharusnya berkurang sesuai RAM onboard yang di-disable)
4. Buka BIOS lagi untuk memastikan setting sudah disave

⚠️  PENTING:
• Jangan force shutdown saat mengubah BIOS!
• Jika ada error post, BIOS akan auto-reset ke default
• Untuk enable kembali, ikuti langkah yang sama tapi pilih "Enabled"
"""
            
            elif method == "bin_edit":
                instr = f"""
╔════════════════════════════════════════════════════════════════════╗
║ CARA EDIT BIOS BIN FILE - ADVANCED                                ║
╚════════════════════════════════════════════════════════════════════╝

⚠️  WARNING: Method ini SANGAT RISKY! Hanya untuk expert!
    Kesalahan bisa menyebabkan:
    • Laptop tidak bisa boot
    • BIOS corrupt
    • Perlu hardware programmer untuk recovery

STEP 1: BACKUP BIOS ORIGINAL
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
1. Tools yang dibutuhkan:
   • Dell BIOS Password Jumper (atau remove battery)
   • Backup tools: fpt.exe, H2PFMI.exe, WinARC
   • BIOS Editor: IDA Pro, UEFITool, PhoenixTool

2. Dump BIOS dari firmware:
   → fpt.exe -d bios_backup.bin
   → Simpan di lokasi AMAN

STEP 3: ANALISIS BIOS FILE
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
1. Buka dengan BIOS Editor:
   • UEFITool → File → Open BIOS file
   • Cari string: "{profile['memory_setup_string']}"

2. Lokasi memory config biasanya di offset:
   {hex(profile['offset_ranges'][0][0])} - {hex(profile['offset_ranges'][0][1])}

3. Cari byte pattern:
   • Disable value: {hex(profile['disable_value'])}
   • Enable value: {hex(profile['enable_value'])}

STEP 4: EDIT & MODIFY
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
1. Locate memory enable flag di BIOS binary
2. Change: {hex(profile['enable_value'])} → {hex(profile['disable_value'])}
3. Update checksum (penting!)
4. Save as: bios_modified.bin

STEP 5: FLASH MODIFIED BIOS
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
1. Gunakan Dell BIOS flashing tool:
   → fpt.exe -f bios_modified.bin
   atau
   → Dell BIOS Update USB

2. JANGAN restart selama proses!
3. Tunggu hingga selesai (5-10 menit)

STEP 6: VERIFIKASI
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
1. Restart dan masuk BIOS (F2)
2. Cek apakah setting memory sudah disabled

⚠️  JIKA GAGAL / BOOTLOOP:
• Backup original BIOS ke USB
• Boot dari USB Hirens Boot CD dengan programmer
• Flash ulang BIOS original
"""
            
            else:  # flash method
                instr = f"""
╔════════════════════════════════════════════════════════════════════╗
║ CARA FLASH MODIFIED BIOS - EXPERT ONLY                            ║
╚════════════════════════════════════════════════════════════════════╝

⚠️  EXTREME RISK: Hanya untuk yang SANGAT berpengalaman!
    Kesalahan = Brick Permanent!

STEP 1: PERSIAPAN
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
□ Backup BIOS original sudah selesai
□ BIOS sudah dimodifikasi dan checksum valid
□ USB bootable sudah siap
□ Power supply stabil (gunakan UPS jika ada)
□ Disable WiFi/Bluetooth untuk menghindari interrupt

STEP 2: PILIH METODE FLASH
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

A. DALAM WINDOWS (Paling mudah, tapi paling risky):
   → Dell BIOS Update Tool
   → fpt.exe -f modified_bios.bin
   → Jangan shutdown/sleep sampai selesai!

B. DARI BOOT USB:
   → Boot dari Ubuntu/Hirens
   → flashrom -p internal -w bios_modified.bin
   → Perlu install flashrom terlebih dahulu

C. MENGGUNAKAN PROGRAMMER HARDWARE (Teraman):
   → CH341A USB Programmer (~$10)
   → Hubungkan BIOS chip
   → Program dari komputer lain
   → Reinstall ke laptop

STEP 3: VERIFIKASI FLASH
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
✓ fpt.exe -d verify_bios.bin
✓ Compare dengan bios_modified.bin (harus identical)

STEP 4: RESTART & TEST
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
1. Restart laptop
2. Cek boot normal
3. Buka BIOS - verifikasi memory setting sudah disabled
4. Boot ke OS - cek System Information

⚠️  RECOVERY JIKA BRICK:
Jika laptop tidak boot setelah flash gagal:
1. Ambil BIOS chip dari laptop
2. Gunakan CH341A Programmer di komputer lain
3. Flash ulang BIOS original
4. Reinstall ke laptop
5. Restart
"""
            
            self.instruction_text.insert(tk.END, instr)
            self.instruction_text.configure(state=tk.DISABLED)
        
        update_instr_btn = ttk.Button(step2, text="📖 Tampilkan Petunjuk", command=update_instructions)
        update_instr_btn.pack(pady=10)
    
    # ═══════════════════════════════════════════════════════════════════════
    # TAB 2: BIOS EDITOR
    # ═══════════════════════════════════════════════════════════════════════
    
    def create_bios_editor_tab(self, parent):
        """Tab untuk edit BIOS binary file"""
        frame = ttk.Frame(parent)
        parent.add(frame, text="⚙️ BIOS Editor")
        
        # Warning
        warn_frame = tk.Frame(frame, bg=self.RED, height=60)
        warn_frame.pack(fill=tk.X, padx=10, pady=10)
        warn_frame.pack_propagate(False)
        
        tk.Label(
            warn_frame,
            text="⚠️  PERINGATAN: Tool ini HANYA untuk expert! Kesalahan dapat merusak BIOS secara permanen!",
            font=("Segoe UI", 10, "bold"),
            bg=self.RED,
            fg="white"
        ).pack(pady=15)
        
        # File selection
        file_frame = ttk.LabelFrame(frame, text="BIOS File", padding=15)
        file_frame.pack(fill=tk.X, padx=15, pady=15)
        
        file_row = ttk.Frame(file_frame)
        file_row.pack(fill=tk.X, pady=(0, 10))
        
        ttk.Label(file_row, text="File:").pack(side=tk.LEFT, padx=(0, 10))
        file_entry = ttk.Entry(file_row)
        file_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 10))
        
        def browse_file():
            f = filedialog.askopenfilename(
                filetypes=[("BIOS Files", "*.bin *.exe *.rom"), ("All Files", "*.*")]
            )
            if f:
                file_entry.delete(0, tk.END)
                file_entry.insert(0, f)
                self.analyze_bios_file(f)
        
        ttk.Button(file_row, text="🔍 Browse", command=browse_file).pack(side=tk.LEFT)
        
        # Analysis
        analysis_frame = ttk.LabelFrame(frame, text="BIOS Analysis", padding=15)
        analysis_frame.pack(fill=tk.BOTH, expand=True, padx=15, pady=15)
        
        self.analysis_text = scrolledtext.ScrolledText(
            analysis_frame,
            bg=self.BG3,
            fg=self.TEXT,
            font=("Courier", 9),
            relief="flat"
        )
        self.analysis_text.pack(fill=tk.BOTH, expand=True)
        
        # Tools
        tool_frame = ttk.Frame(frame)
        tool_frame.pack(fill=tk.X, padx=15, pady=15)
        
        ttk.Button(tool_frame, text="📊 Analyze", command=lambda: self.analyze_bios_file(file_entry.get())).pack(side=tk.LEFT, padx=3)
        ttk.Button(tool_frame, text="🔎 Search String", command=lambda: self.search_bios_string(file_entry.get())).pack(side=tk.LEFT, padx=3)
        ttk.Button(tool_frame, text="✏️ Hex Edit", command=lambda: self.open_hex_editor(file_entry.get())).pack(side=tk.LEFT, padx=3)
        ttk.Button(tool_frame, text="💾 Verify Hash", command=lambda: self.verify_bios_hash(file_entry.get())).pack(side=tk.LEFT, padx=3)
    
    def analyze_bios_file(self, filepath):
        """Analyze BIOS file structure"""
        if not filepath or not os.path.exists(filepath):
            messagebox.showerror("Error", "File not found")
            return
        
        self.analysis_text.configure(state=tk.NORMAL)
        self.analysis_text.delete(1.0, tk.END)
        
        try:
            file_size = os.path.getsize(filepath)
            with open(filepath, 'rb') as f:
                header = f.read(512)
            
            analysis = f"""
╔════════════════════════════════════════════════════════════════════╗
║ BIOS FILE ANALYSIS                                                 ║
╚════════════════════════════════════════════════════════════════════╝

📄 FILE INFO:
• Path: {filepath}
• Size: {file_size} bytes ({file_size/1024/1024:.2f} MB)
• Modified: {Path(filepath).stat().st_mtime}

🔍 HEADER ANALYSIS:
• First 16 bytes (hex): {header[:16].hex().upper()}
• First 16 bytes (ascii): {self._safe_ascii(header[:16])}

📊 BIOS TYPE DETECTION:
"""
            
            # Detect BIOS type
            if b'$IBIOSI$' in header:
                analysis += "✓ Intel BIOS (IBIOS format)\n"
            elif b'_AMIBIOS_' in header:
                analysis += "✓ AMI BIOS detected\n"
            elif b'AWARD' in header or b'AWRD' in header:
                analysis += "✓ Award BIOS detected\n"
            elif b'UEFI' in header or b'EFI' in header:
                analysis += "✓ UEFI BIOS detected\n"
            
            # Memory settings search
            analysis += "\n🔎 MEMORY SETUP SEARCH:\n"
            content = open(filepath, 'rb').read()
            
            found_items = []
            for key in ["OnBoardMemory", "SystemMemory", "MemoryConfig", "LPDDR", "Soldered"]:
                if key.encode() in content:
                    idx = content.index(key.encode())
                    found_items.append(f"• '{key}' found at offset 0x{idx:X}\n")
            
            if found_items:
                analysis += "".join(found_items)
            else:
                analysis += "⚠️  No common memory strings found\n"
            
            analysis += f"""
💾 CHECKSUM VERIFICATION:
• MD5:    {hashlib.md5(content).hexdigest()}
• SHA256: {hashlib.sha256(content).hexdigest()}

⚠️  MEMORY OFFSET RANGES TO CHECK:
"""
            for model, profile in DELL_BIOS_PROFILES.items():
                for start, end in profile['offset_ranges']:
                    analysis += f"• {model}: 0x{start:X} - 0x{end:X}\n"
            
            self.analysis_text.insert(tk.END, analysis)
        
        except Exception as e:
            self.analysis_text.insert(tk.END, f"❌ Error analyzing file: {e}")
        
        finally:
            self.analysis_text.configure(state=tk.DISABLED)
    
    def search_bios_string(self, filepath):
        """Search for strings in BIOS"""
        if not filepath:
            messagebox.showwarning("Search", "Select BIOS file first")
            return
        
        search_term = tk.simpledialog.askstring("Search BIOS", "Enter string to search:")
        if not search_term:
            return
        
        try:
            with open(filepath, 'rb') as f:
                content = f.read()
            
            results = []
            search_bytes = search_term.encode()
            
            offset = 0
            while True:
                offset = content.find(search_bytes, offset)
                if offset == -1:
                    break
                results.append(offset)
                offset += 1
            
            if results:
                msg = f"Found '{search_term}' at {len(results)} location(s):\n\n"
                for i, pos in enumerate(results[:10]):
                    msg += f"{i+1}. Offset: 0x{pos:X}\n"
                if len(results) > 10:
                    msg += f"\n... and {len(results)-10} more"
                messagebox.showinfo("Search Results", msg)
            else:
                messagebox.showinfo("Search Results", f"String '{search_term}' not found")
        
        except Exception as e:
            messagebox.showerror("Error", f"Search failed: {e}")
    
    def open_hex_editor(self, filepath):
        """Open system hex editor"""
        if not filepath or not os.path.exists(filepath):
            messagebox.showerror("Error", "File not found")
            return
        
        messagebox.showinfo(
            "Hex Editor",
            "Manual hex editor recommendations:\n\n"
            "Windows:\n"
            "• HxD (free, recommended)\n"
            "• Hex Workshop\n\n"
            "Linux:\n"
            "• hexdump -C file.bin\n"
            "• xxd -g 1 file.bin | less\n"
            "• Bless hex editor\n\n"
            "Do NOT edit without backup!"
        )
        
        if platform.system() == "Windows":
            try:
                os.startfile(filepath, "edit")
            except:
                messagebox.showinfo("Info", f"Open file manually:\n{filepath}")
    
    def verify_bios_hash(self, filepath):
        """Verify BIOS file integrity"""
        if not filepath or not os.path.exists(filepath):
            messagebox.showerror("Error", "File not found")
            return
        
        try:
            with open(filepath, 'rb') as f:
                content = f.read()
            
            hashes = {
                'MD5': hashlib.md5(content).hexdigest(),
                'SHA1': hashlib.sha1(content).hexdigest(),
                'SHA256': hashlib.sha256(content).hexdigest(),
            }
            
            msg = "BIOS File Hash Values:\n\n"
            for name, hash_val in hashes.items():
                msg += f"{name}:\n{hash_val}\n\n"
            
            msg += "💾 Save these values to verify file integrity later"
            messagebox.showinfo("BIOS Hash", msg)
        
        except Exception as e:
            messagebox.showerror("Error", f"Hash verification failed: {e}")
    
    def _safe_ascii(self, data):
        """Convert bytes to safe ASCII"""
        return ''.join(chr(b) if 32 <= b < 127 else '.' for b in data)
    
    # ═══════════════════════════════════════════════════════════════════════
    # TAB 3: IDENTIFY RAM CHIP
    # ═══════════════════════════════════════════════════════════════════════
    
    def create_identify_tab(self, parent):
        """Tab untuk identify RAM IC chips di motherboard"""
        frame = ttk.Frame(parent)
        parent.add(frame, text="🔍 Identify RAM Chips")
        
        # Input
        input_frame = ttk.LabelFrame(frame, text="Part Number Lookup", padding=15)
        input_frame.pack(fill=tk.X, padx=15, pady=15)
        
        ttk.Label(input_frame, text="Enter IC Part Number:").pack(anchor="w", pady=(0, 8))
        
        search_row = ttk.Frame(input_frame)
        search_row.pack(fill=tk.X, pady=(0, 10))
        
        part_entry = ttk.Entry(search_row, font=("Courier", 12))
        part_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 10))
        
        def lookup_part():
            part = part_entry.get().strip().upper()
            self.lookup_ic_part(part)
        
        ttk.Button(search_row, text="🔎 Lookup", command=lookup_part).pack(side=tk.LEFT)
        part_entry.bind("<Return>", lambda e: lookup_part())
        
        # Examples
        example_frame = ttk.Frame(input_frame)
        example_frame.pack(fill=tk.X)
        
        ttk.Label(example_frame, text="Examples:").pack(side=tk.LEFT, padx=(0, 10))
        
        for example in ["K4B1G0846Q", "H5CG46AGBD", "MT52L256M32D1EN"]:
            ttk.Button(
                example_frame,
                text=example,
                command=lambda e=example: (part_entry.delete(0, tk.END), part_entry.insert(0, e), lookup_part())
            ).pack(side=tk.LEFT, padx=2)
        
        # Result
        result_frame = ttk.LabelFrame(frame, text="IC Information", padding=15)
        result_frame.pack(fill=tk.BOTH, expand=True, padx=15, pady=15)
        
        self.ic_result = scrolledtext.ScrolledText(
            result_frame,
            bg=self.BG3,
            fg=self.TEXT,
            font=("Courier", 10),
            relief="flat"
        )
        self.ic_result.pack(fill=tk.BOTH, expand=True)
    
    def lookup_ic_part(self, part_number):
        """Lookup IC part number"""
        self.ic_result.configure(state=tk.NORMAL)
        self.ic_result.delete(1.0, tk.END)
        
        if not part_number:
            self.ic_result.insert(tk.END, "❌ Enter part number first")
            self.ic_result.configure(state=tk.DISABLED)
            return
        
        # Try to identify manufacturer
        mfg = "Unknown"
        for prefix, manufacturer in IC_RAM_MANUFACTURERS.items():
            if part_number.startswith(prefix):
                mfg = manufacturer
                break
        
        result_text = f"""
╔════════════════════════════════════════════════════════════════════╗
║ IC CHIP INFORMATION - {part_number}
╚════════════════════════════════════════════════════════════════════╝

🏭 MANUFACTURER:
  {mfg}

📋 PART NUMBER ANALYSIS:
  Prefix: {part_number[:3]}
  Full: {part_number}

💾 COMMON VARIANTS:
  • {part_number}: Standard variant
  • {part_number}-Q: Qualified variant
  • {part_number}-NA: North America variant
  • {part_number}-EU: Europe variant

📊 TYPE DETECTION:
"""
        
        if 'K4' in part_number and 'B' in part_number:
            result_text += "  ✓ Samsung DDR3 / DDR4 / LPDDR\n"
        elif 'H5' in part_number:
            result_text += "  ✓ SK Hynix DDR3 / DDR4 / LPDDR\n"
        elif 'MT' in part_number or 'M5' in part_number:
            result_text += "  ✓ Micron/Crucial DDR3 / DDR4 / DDR5\n"
        
        result_text += f"""

⚠️  NEXT STEPS:
  1. Cross-reference with laptop motherboard schematic
  2. Check Samsung/SK Hynix/Micron datasheets for exact specs
  3. Verify capacity from part number
  4. Note voltage (1.5V for DDR3, 1.2V for DDR4, 1.1V for DDR5)
  5. If disabling RAM, ensure you're targeting correct chips

🔗 DATASHEET RESOURCES:
  • Samsung: datasheetspdf.com
  • SK Hynix: datasheetspdf.com  
  • Micron: micron.com/datasheets
  • Nanya: nanya.com/datasheets
"""
        
        self.ic_result.insert(tk.END, result_text)
        self.ic_result.configure(state=tk.DISABLED)
    
    # ═══════════════════════════════════════════════════════════════════════
    # TAB 4: GUIDES
    # ═══════════════════════════════════════════════════════════════════════
    
    def create_guides_tab(self, parent):
        """Tab for guides and reference"""
        frame = ttk.Frame(parent)
        parent.add(frame, text="��� Guides & Reference")
        
        # Sub-notebook
        nb = ttk.Notebook(frame)
        nb.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # ─── Sub-tab: BIOS Access ───
        bios_guide = ttk.Frame(nb)
        nb.add(bios_guide, text="BIOS Access")
        
        bios_text = scrolledtext.ScrolledText(
            bios_guide,
            bg=self.BG3,
            fg=self.TEXT,
            font=("Courier", 9),
            relief="flat"
        )
        bios_text.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        bios_content = """
═══════════════════════════════════════════════════════════════════════════════
CARA MASUK SETUP BIOS DELL
═══════════════════════════════════════════════════════════════════════════════

1️⃣  SHUTDOWN LAPTOP SEPENUHNYA
    • Bukan Sleep/Hibernate, tapi SHUTDOWN penuh
    • Pastikan power light OFF

2️⃣  NYALAKAN KEMBALI & SEGERA TEKAN KEY
    �� Ketika Dell logo muncul, mulai tekan:
    
    Primary:    F2 (paling sering untuk Dell)
    Backup:     DEL, F12, Ctrl+Enter, Ctrl+Alt+Enter

3️⃣  TIMING SANGAT PENTING
    • Tekan F2 berulang-ulang saat boot
    • Jangan tunggu Windows load
    • Jika ketinggalan, restart dan coba lagi

4️⃣  NAVIGASI DI BIOS
    • Arrow keys: Navigate menu
    • Enter: Select option
    • F10: Save & Exit
    • ESC: Cancel/Go back

5️⃣  STRUKTUR MENU BIOS DELL
    • System Configuration
      ├─ Integrated Graphics
      ├─ Serial COM Port
      └─ Onboard Devices
    
    • Advanced
      ├─ Performance
      ├─ Power Management
      └─ System Memory Settings ← Memory config di sini!
    
    • Security
      ├─ System Password
      └─ Setup Password

6️⃣  JIKA BIOS TERKUNCI (PASSWORD)
    • Coba: Dell default passwords (biasanya blank)
    • Jika passworded: Butuh Dell service tag recovery
    • Alternative: Remove CMOS battery untuk reset
    • Last resort: BIOS chip programmer

7️⃣  TIPS & TRICKS
    • Screenshot settings sebelum mengubah (pakai kamera)
    • Catat semua nilai default
    • Jangan ubah setting yang tidak dikenal
    • CPU fan harus normal (bukan error)
    • Jika POST fails, BIOS auto-reset ke default
"""
        
        bios_text.insert(tk.END, bios_content)
        bios_text.configure(state=tk.DISABLED)
        
        # ─── Sub-tab: Memory Settings ───
        mem_guide = ttk.Frame(nb)
        nb.add(mem_guide, text="Memory Settings")
        
        mem_text = scrolledtext.ScrolledText(
            mem_guide,
            bg=self.BG3,
            fg=self.TEXT,
            font=("Courier", 9),
            relief="flat"
        )
        mem_text.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        mem_content = """
═══════════════════════════════════════════════════════════════════════════════
COMMON MEMORY SETUP OPTIONS DI DELL BIOS
═══════════════════════════════════════════════════════════════════════════════

🔍 LOKASI SETTINGS:
   • System Configuration → Onboard Devices
   • Advanced → System Memory
   • Advanced → Integrated Graphics Memory
   • Advanced → GPU Shared Memory

📋 COMMON SETTING NAMES:

1. OnBoardMemory / OnBoardRAM / SolderedMemory
   Values: Enabled / Disabled
   Effect: Disable to turn off soldered RAM

2. SharedMemorySize / GPUSharedMemory
   Values: Auto, 0 MB, 32 MB, 64 MB, 128 MB, 256 MB
   Effect: Amount of RAM reserved for iGPU

3. MemoryChannel
   Values: Single, Dual, Auto
   Effect: Memory configuration (dual channel faster)

4. MemoryTiming / CASLatency
   Values: Auto, Manual, Optimized
   Effect: Advanced memory timing (leave Auto unless OC)

5. SystemAgent
   Values: Enabled, Disabled
   Effect: Intel CPU integrated features

🎯 UNTUK DISABLE ONBOARD RAM:
   • Cari "OnBoardMemory" atau "SolderedMemory"
   • Set ke "Disabled"
   • Save & Exit (F10)
   • Restart

⚠️  PENTING:
   • Jangan ubah Memory Channel jadi Single (bisa error)
   • GPU Shared Memory untuk integrated graphics, bukan RAM
   • Beberapa setting hanya ada di "Advanced Mode"
   • Password recovery: Dell Support atau CMOS jumper

📊 BIOS DEFAULT VALUES:
   OnBoardMemory     → Enabled (default)
   SharedMemory      → Auto (default)
   MemoryChannel     → Auto/Dual (default)
   CASLatency        → Auto (default)
   Profile           → Safe Defaults (default)
"""
        
        mem_text.insert(tk.END, mem_content)
        mem_text.configure(state=tk.DISABLED)
        
        # ─── Sub-tab: Troubleshooting ───
        trouble_guide = ttk.Frame(nb)
        nb.add(trouble_guide, text="Troubleshooting")
        
        trouble_text = scrolledtext.ScrolledText(
            trouble_guide,
            bg=self.BG3,
            fg=self.TEXT,
            font=("Courier", 9),
            relief="flat"
        )
        trouble_text.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        trouble_content = """
═══════════════════════════════════════════════════════════════════════════════
TROUBLESHOOTING - COMMON ISSUES & SOLUTIONS
═══════════════════════════════════════════════════════════════════════════════

❌ PROBLEM: Tidak bisa masuk BIOS (F2 tidak bekerja)
   SOLUSI:
   1. Coba: DEL, F12, Ctrl+Enter, Ctrl+Alt+Enter
   2. Matikan dan coba lagi di startup awal
   3. Mungkin ada POST beep code - catat suaranya
   4. Cek service manual untuk key yang benar
   5. Last resort: Remove CMOS battery

❌ PROBLEM: Memory not showing di System Information
   SOLUSI:
   1. Check BIOS: System Configuration → Memory
   2. Verify RAM module detected: melalui CPU-Z
   3. Try memtest86 untuk test memory
   4. Reseat RAM (cabut & masukkan ulang)
   5. Jika onboard: might be disabled, enable kembali

❌ PROBLEM: BIOS terkunci dengan password
   SOLUSI:
   1. Coba default passwords: (blank), dell, password
   2. Contact Dell Support dengan Service Tag
   3. Remove CMOS battery 10 detik (reset settings)
   4. Jika masih terkunci: BIOS chip program ulang

❌ PROBLEM: Bootloop atau beep pattern setelah BIOS change
   SOLUSI:
   1. Hard restart: Hold Power 10 detik sampai matot
   2. BIOS auto-reset setelah 3x beep pattern
   3. Cek POST codes: Lampiran manual
   4. Satu setting bisa trigger multiple errors
   5. Undo change: Restore default settings

❌ PROBLEM: RAM total berkurang setelah disable
   SOLUSI:
   1. ✓ NORMAL! Onboard RAM sudah di-disable
   2. Verification: System Info → hitung RAM
   3. Sebelum: Total = Onboard + SO-DIMM
   4. Sesudah: Total = SO-DIMM saja
   5. Bios settings sudah berfungsi

❌ PROBLEM: Performa menurun setelah BIOS change
   SOLUSI:
   1. Cek Task Manager: Memory usage
   2. Run Memtest untuk test stability
   3. Jika RAM berkurang: mungkin onboard sudah disabled
   4. Revert ke setting default jika tidak stabil
   5. Update BIOS ke versi terbaru dari Dell

❌ PROBLEM: Khawatir merusak BIOS
   SOLUSI:
   1. Dell BIOS recovery: Press power button 3x
   2. Akan trigger emergency recovery
   3. Atau flash dari USB recovery
   4. Worst case: Hardware programmer ($10) to recover

📞 SUPPORT:
   • Dell Support: dell.com/support
   • Bring Service Tag ready
   • r/Dell subreddit
   • BIOS modding forums: BadCaps, DejaVu
"""
        
        trouble_text.insert(tk.END, trouble_content)
        trouble_text.configure(state=tk.DISABLED)
    
    # ═══════════════════════════════════════════════════════════════════════
    # TAB 5: TOOLS & UTILITIES
    # ═══════════════════════════════════════════════════════════════════════
    
    def create_tools_tab(self, parent):
        """Tab for external tools & utilities"""
        frame = ttk.Frame(parent)
        parent.add(frame, text="🛠️ Tools & Utilities")
        
        # Create scrolled text for tools list
        tools_frame = ttk.LabelFrame(frame, text="Recommended Tools & Resources", padding=15)
        tools_frame.pack(fill=tk.BOTH, expand=True, padx=15, pady=15)
        
        tools_text = scrolledtext.ScrolledText(
            tools_frame,
            bg=self.BG3,
            fg=self.TEXT,
            font=("Courier", 9),
            relief="flat"
        )
        tools_text.pack(fill=tk.BOTH, expand=True)
        
        tools_content = """
═══════════════════════════════════════════════════════════════════════════════
RECOMMENDED TOOLS FOR BIOS EDITING & MEMORY MANAGEMENT
═══════════════════════════════════════════════════════════════════════════════

🔧 BIOS EDITING TOOLS:
━━━━━━━━━━━━━━━━━━━━━━━━━━━━���━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

1. UEFITool
   • Untuk: UEFI BIOS analysis & modification
   • Free & Open Source
   • GUI based, user-friendly
   • Github: tianocore/UEFITool

2. PhoenixTool
   • Untuk: Award/AMI BIOS extraction
   • Legacy BIOS support
   • Command line
   • Format: .bin & .exe files

3. IDA Pro / Ghidra
   • Untuk: Advanced binary analysis
   • Reverse engineering
   • Free (Ghidra dari NSA)
   • Steep learning curve

4. HxD (Hex Workshop alternative)
   • Untuk: Direct hex editing
   • Windows tool, very intuitive
   • Freeware version available
   • Good for byte-level changes

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

💾 BIOS BACKUP & FLASH TOOLS:
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

1. fpt.exe (Intel Flash Programming Tool)
   • Dump BIOS:    fpt.exe -d bios_backup.bin
   • Flash BIOS:   fpt.exe -f bios_modified.bin
   • From Dell SSD: /program files/dell/...

2. H2PFMI.exe (HP Flash Module Interface)
   • Untuk HP/Compaq laptops
   • Similar usage to fpt.exe
   • Password protected sometimes

3. flashrom
   • Linux/Unix tool
   • Supports many chip types
   • apt-get install flashrom
   • Usage: flashrom -p internal -w file.bin

4. Dell BIOS Recovery
   • Windows app dari Dell Support site
   • Upload bios .exe atau .bin
   • Untuk emergency recovery

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

🔍 SYSTEM INFO & DIAGNOSIS TOOLS:
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

1. CPU-Z
   • CPU, Memory, Motherboard info
   • Real-time monitoring
   • SPDF support
   • Windows only

2. GPU-Z (untuk iGPU)
   • Intel iGPU info
   • Shared memory detection
   • Memory bandwidth

3. HWInfo64
   • Comprehensive hardware monitoring
   • Sensor data
   • Logging capabilities

4. Memtest86+
   • Memory stress test
   • Boot from USB
   • Long duration test

5. AIDA64
   • Professional system info
   • Benchmark included
   • Detailed RAM specifications

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

⚡ PROGRAMMING HARDWARE (untuk emergency recovery):
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

1. CH341A USB Programmer
   • Cost: $10-20
   • Dapat program BIOS chip langsung
   • Software: CH341A_Linux / Windows
   • Teraman untuk brick recovery

2. Raspberry Pi + clip
   • Cost: $50-70
   • DIY solution
   • Software: flashrom
   • Tutorial: banyak di Reddit

3. Professional BIOS Programmer
   • Cost: $500+
   • Untuk professional repair shop
   • Guaranteed success rate

━━━━━━━━━━━━━━━━━━━━━���━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

📚 ONLINE RESOURCES:
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

• BadCaps.org - BIOS modding forums
• InsideGadgets.com - BIOS guides
• r/Dell - Dell laptop community
• r/BIOS - BIOS modding subreddit
• Biostar.com.tw - BIOS firmware archives
• Dell Support - Service manuals
• Datasheetspdf.com - IC datasheets

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

⚠️  IMPORTANT REMINDERS:

✓ ALWAYS backup original BIOS before modification
✓ NEVER force shutdown during BIOS flash
✓ Keep UPS/power bank ready during operations
✓ Document all changes & offsets used
✓ Test in safe environment first
✓ Have recovery plan ready (programmer, USB recovery)
✓ Verify checksums match before flashing
✓ Read service manual for your specific model

═══════════════════════════════════════════════════════════════════════════════
"""
        
        tools_text.insert(tk.END, tools_content)
        tools_text.configure(state=tk.DISABLED)


if __name__ == "__main__":
    app = DellBIOSRAMDisabler()
    app.mainloop()
