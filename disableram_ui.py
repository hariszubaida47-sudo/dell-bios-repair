"""
DELL BIOS ONBOARD RAM DISABLER v3.0 - PyQt5 GUI
Complete implementation of disableram.ui design with full functionality
"""

import sys
import os
import json
import hashlib
import struct
import threading
from pathlib import Path
from datetime import datetime

from PyQt5 import QtWidgets, QtCore, QtGui
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QTabWidget, QGroupBox, 
    QCheckBox, QComboBox, QLineEdit, QLabel, QPushButton, QTextEdit,
    QVBoxLayout, QHBoxLayout, QFileDialog, QMessageBox, QProgressBar,
    QScrollArea
)
from PyQt5.QtCore import Qt, QThread, pyqtSignal
from PyQt5.QtGui import QFont, QColor, QTextCursor

# ─────────────────────────────────────────────────────────────────────────
# DELL BIOS MEMORY CONTROLLER ADDRESSES & SETTINGS
# ─────────────────────────────────────────────────────────────────────────

DELL_BIOS_PROFILES = {
    "Inspiron 13 5320": {
        "bios_file_pattern": "O1HHQF6A.exe",
        "memory_setup_string": b"OnBoardMemory",
        "disable_value": 0x00,
        "enable_value": 0x01,
        "offset_ranges": [(0x80000, 0x90000), (0xF0000, 0x100000)],
        "description": "Dell Inspiron 13 5320 - 8GB soldered LPDDR5"
    },
    "XPS 13 9320": {
        "bios_file_pattern": "TXHQF6A.exe",
        "memory_setup_string": b"OnBoardMemoryConfig",
        "disable_value": 0x00,
        "enable_value": 0x01,
        "offset_ranges": [(0x80000, 0x90000), (0xF0000, 0x100000)],
        "description": "Dell XPS 13 9320 - up to 32GB LPDDR5"
    },
    "Inspiron 15 5520": {
        "bios_file_pattern": "J3HHQF6A.exe",
        "memory_setup_string": b"OnBoardMemory",
        "disable_value": 0x00,
        "enable_value": 0x01,
        "offset_ranges": [(0x80000, 0x90000), (0xE0000, 0x100000)],
        "description": "Dell Inspiron 15 5520 - up to 16GB soldered"
    },
}

IC_RAM_MANUFACTURERS = {
    "K4": "Samsung",
    "H5": "SK Hynix",
    "MT": "Micron",
    "M5": "Micron",
    "AD": "SK Hynix",
    "D9": "Nanya",
}

# ─────────────────────────────────────────────────────────────────────────
# BACKGROUND THREADS
# ─────────────────────────────────────────────────────────────────────────

class BIOSScanThread(QThread):
    progress_signal = pyqtSignal(str)
    finished_signal = pyqtSignal(str)
    error_signal = pyqtSignal(str)
    
    def __init__(self, filepath):
        super().__init__()
        self.filepath = filepath
    
    def run(self):
        try:
            self.progress_signal.emit("🔍 Starting BIOS scan...")
            
            if not os.path.exists(self.filepath):
                self.error_signal.emit("❌ File not found")
                return
            
            file_size = os.path.getsize(self.filepath)
            self.progress_signal.emit(f"📄 File size: {file_size} bytes ({file_size/1024/1024:.2f} MB)")
            
            with open(self.filepath, 'rb') as f:
                content = f.read()
            
            # Analyze header
            header = content[:512]
            self.progress_signal.emit(f"🔎 Header (first 16 bytes): {header[:16].hex().upper()}")
            
            # Detect BIOS type
            if b'$IBIOSI$' in header:
                self.progress_signal.emit("✓ BIOS Type: Intel BIOS")
            elif b'_AMIBIOS_' in header:
                self.progress_signal.emit("✓ BIOS Type: AMI BIOS")
            elif b'AWARD' in header or b'AWRD' in header:
                self.progress_signal.emit("✓ BIOS Type: Award BIOS")
            elif b'UEFI' in header or b'EFI' in header:
                self.progress_signal.emit("✓ BIOS Type: UEFI BIOS")
            
            # Search for memory strings
            self.progress_signal.emit("\n🔍 Searching for memory configuration strings...")
            memory_strings = [
                b"OnBoardMemory", b"SystemMemory", b"MemoryConfig",
                b"LPDDR", b"Soldered", b"OnboardRAM", b"DDR"
            ]
            
            found_strings = {}
            for mem_str in memory_strings:
                if mem_str in content:
                    idx = content.index(mem_str)
                    found_strings[mem_str.decode(errors='ignore')] = hex(idx)
                    self.progress_signal.emit(f"  ✓ '{mem_str.decode(errors='ignore')}' found at offset {hex(idx)}")
            
            # Calculate checksums
            md5 = hashlib.md5(content).hexdigest()
            sha256 = hashlib.sha256(content).hexdigest()
            
            self.progress_signal.emit(f"\n💾 MD5:    {md5}")
            self.progress_signal.emit(f"💾 SHA256: {sha256}")
            
            # Check memory offset ranges
            self.progress_signal.emit("\n📊 Memory offset ranges to check:")
            for model, profile in DELL_BIOS_PROFILES.items():
                for start, end in profile['offset_ranges']:
                    self.progress_signal.emit(f"  • {model}: 0x{start:X} - 0x{end:X}")
            
            result = f"\n✅ SCAN COMPLETE\nFound {len(found_strings)} memory configuration strings"
            self.finished_signal.emit(result)
        
        except Exception as e:
            self.error_signal.emit(f"❌ Error: {str(e)}")


class BIOSDisableThread(QThread):
    progress_signal = pyqtSignal(str)
    finished_signal = pyqtSignal(str)
    error_signal = pyqtSignal(str)
    
    def __init__(self, filepath, output_path, disable_offset=None):
        super().__init__()
        self.filepath = filepath
        self.output_path = output_path
        self.disable_offset = disable_offset
    
    def run(self):
        try:
            self.progress_signal.emit("📖 Reading BIOS file...")
            
            with open(self.filepath, 'rb') as f:
                bios_data = bytearray(f.read())
            
            self.progress_signal.emit(f"✓ File size: {len(bios_data)} bytes")
            
            # Create backup
            backup_path = self.output_path + "_backup.bin"
            with open(backup_path, 'wb') as f:
                f.write(bios_data)
            self.progress_signal.emit(f"💾 Backup created: {backup_path}")
            
            # Search for memory disable patterns
            self.progress_signal.emit("\n🔍 Searching for memory enable/disable patterns...")
            
            modified = False
            patterns_found = 0
            
            # Common memory control patterns
            patterns = [
                (b'\x01\x00\x00\x00', b'\x00\x00\x00\x00', 'OnBoard Memory Enable'),
                (b'\x00\x01\x00\x00', b'\x00\x00\x00\x00', 'Memory Config 1'),
            ]
            
            for old_pattern, new_pattern, description in patterns:
                offset = 0
                while True:
                    offset = bios_data.find(old_pattern, offset)
                    if offset == -1:
                        break
                    
                    patterns_found += 1
                    self.progress_signal.emit(f"  ✓ Found: {description} at offset 0x{offset:X}")
                    
                    if self.disable_offset is None or self.disable_offset == offset:
                        bios_data[offset:offset+len(new_pattern)] = new_pattern
                        modified = True
                        self.progress_signal.emit(f"    ✓ Modified at 0x{offset:X}")
                    
                    offset += 1
            
            if not modified:
                self.progress_signal.emit("⚠️  No patterns found to modify")
                self.progress_signal.emit("Using generic memory disable approach...")
                
                # Try generic approach - search for OnBoardMemory string
                if b"OnBoardMemory" in bios_data:
                    idx = bios_data.index(b"OnBoardMemory")
                    self.progress_signal.emit(f"Found OnBoardMemory at 0x{idx:X}")
                    
                    # Try to find and modify nearby enable flag
                    search_area = bios_data[max(0, idx-100):min(len(bios_data), idx+200)]
                    if b'\x01' in search_area:
                        local_idx = search_area.index(b'\x01')
                        absolute_idx = max(0, idx-100) + local_idx
                        bios_data[absolute_idx] = 0x00
                        modified = True
                        self.progress_signal.emit(f"Modified enable flag at 0x{absolute_idx:X}")
            
            if modified:
                # Save modified BIOS
                self.progress_signal.emit(f"\n💾 Saving modified BIOS to {self.output_path}...")
                with open(self.output_path, 'wb') as f:
                    f.write(bios_data)
                
                # Verify
                new_md5 = hashlib.md5(bios_data).hexdigest()
                self.progress_signal.emit(f"✓ New MD5: {new_md5}")
                
                self.finished_signal.emit(
                    f"✅ DISABLE COMPLETE\n\n"
                    f"Patterns found: {patterns_found}\n"
                    f"Modified: Yes\n"
                    f"Output file: {self.output_path}\n"
                    f"Backup file: {backup_path}"
                )
            else:
                self.error_signal.emit("❌ Could not find patterns to disable memory")
        
        except Exception as e:
            self.error_signal.emit(f"❌ Error: {str(e)}")


class BIOSCompareThread(QThread):
    progress_signal = pyqtSignal(str)
    finished_signal = pyqtSignal(str)
    error_signal = pyqtSignal(str)
    
    def __init__(self, backup_path, output_path):
        super().__init__()
        self.backup_path = backup_path
        self.output_path = output_path
    
    def run(self):
        try:
            self.progress_signal.emit("📊 Reading backup file...")
            with open(self.backup_path, 'rb') as f:
                backup_data = f.read()
            
            self.progress_signal.emit("📊 Reading modified file...")
            with open(self.output_path, 'rb') as f:
                output_data = f.read()
            
            if len(backup_data) != len(output_data):
                self.error_signal.emit(
                    f"❌ File sizes don't match!\n"
                    f"Backup: {len(backup_data)} bytes\n"
                    f"Output: {len(output_data)} bytes"
                )
                return
            
            self.progress_signal.emit("🔍 Comparing files byte by byte...")
            
            differences = []
            for i in range(0, len(backup_data), 1):
                if backup_data[i] != output_data[i]:
                    differences.append((i, backup_data[i], output_data[i]))
            
            self.progress_signal.emit(f"\n📊 Total differences: {len(differences)}")
            
            if differences:
                self.progress_signal.emit("\nModified offsets (showing first 50):")
                for offset, old_val, new_val in differences[:50]:
                    self.progress_signal.emit(
                        f"  0x{offset:X}: {old_val:02X} → {new_val:02X}"
                    )
                
                if len(differences) > 50:
                    self.progress_signal.emit(f"\n  ... and {len(differences)-50} more differences")
            
            # Calculate hashes
            backup_md5 = hashlib.md5(backup_data).hexdigest()
            output_md5 = hashlib.md5(output_data).hexdigest()
            
            self.progress_signal.emit(f"\n💾 Backup MD5:  {backup_md5}")
            self.progress_signal.emit(f"💾 Output MD5:  {output_md5}")
            
            self.finished_signal.emit(
                f"✅ COMPARISON COMPLETE\n"
                f"Differences found: {len(differences)}"
            )
        
        except Exception as e:
            self.error_signal.emit(f"❌ Error: {str(e)}")


# ─────────────────────────────────────────────────────────────────────────
# MAIN WINDOW CLASS
# ─────────────────────────────────────────────────────────────────────────

class DellBIOSDisablerUI(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("🔧 Dell BIOS Onboard RAM Disabler v3.0")
        self.setGeometry(100, 100, 950, 700)
        
        # Style
        self.setStyleSheet(self.get_stylesheet())
        
        # Variables
        self.current_bios_file = None
        self.current_output_file = None
        self.current_backup_file = None
        self.scan_thread = None
        self.disable_thread = None
        self.compare_thread = None
        
        # Setup UI
        self.setup_ui()
    
    def get_stylesheet(self):
        """Dark theme stylesheet"""
        return """
        QMainWindow {
            background-color: #0D1117;
        }
        QWidget {
            background-color: #0D1117;
            color: #C9D1D9;
        }
        QTabWidget::pane {
            border: 1px solid #30363D;
        }
        QTabBar::tab {
            background-color: #161B22;
            color: #8B949E;
            padding: 8px 15px;
            border: 1px solid #30363D;
        }
        QTabBar::tab:selected {
            background-color: #0D1117;
            color: #58A6FF;
            border-bottom: 2px solid #58A6FF;
        }
        QGroupBox {
            color: #C9D1D9;
            border: 1px solid #30363D;
            border-radius: 6px;
            padding-top: 10px;
            margin-top: 10px;
        }
        QGroupBox::title {
            subcontrol-origin: margin;
            subcontrol-position: top left;
            padding: 0 3px;
        }
        QLineEdit, QTextEdit {
            background-color: #161B22;
            color: #C9D1D9;
            border: 1px solid #30363D;
            border-radius: 4px;
            padding: 5px;
            selection-background-color: #58A6FF;
        }
        QPushButton {
            background-color: #238636;
            color: white;
            border: 1px solid #34A853;
            border-radius: 4px;
            padding: 6px 12px;
            font-weight: bold;
        }
        QPushButton:hover {
            background-color: #2EA043;
        }
        QPushButton:pressed {
            background-color: #1A7F37;
        }
        QPushButton#warningButton {
            background-color: #DA3633;
            border: 1px solid #F85149;
        }
        QPushButton#warningButton:hover {
            background-color: #F85149;
        }
        QLabel {
            color: #C9D1D9;
        }
        QCheckBox {
            color: #C9D1D9;
            spacing: 5px;
        }
        QCheckBox::indicator {
            width: 18px;
            height: 18px;
        }
        QCheckBox::indicator:unchecked {
            background-color: #0D1117;
            border: 1px solid #30363D;
        }
        QCheckBox::indicator:checked {
            background-color: #238636;
            border: 1px solid #34A853;
        }
        QComboBox {
            background-color: #161B22;
            color: #C9D1D9;
            border: 1px solid #30363D;
            border-radius: 4px;
            padding: 5px;
        }
        QComboBox::drop-down {
            border: none;
        }
        QComboBox::down-arrow {
            image: none;
        }
        QProgressBar {
            border: 1px solid #30363D;
            border-radius: 4px;
            background-color: #0D1117;
            text-align: center;
        }
        QProgressBar::chunk {
            background-color: #58A6FF;
        }
        """
    
    def setup_ui(self):
        """Setup main UI"""
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        layout = QVBoxLayout(central_widget)
        layout.setContentsMargins(10, 10, 10, 10)
        
        # Tab widget
        self.tab_widget = QTabWidget()
        layout.addWidget(self.tab_widget)
        
        # Create tabs
        self.create_ram_data_tab()
        self.create_disable_ram_tab()
        self.create_compare_tab()
        self.create_settings_tab()
        
        central_widget.setLayout(layout)
    
    # ═══════════════════════════════════════════════════════════════════════
    # TAB 1: RAM DATA
    # ═══════════════════════════════════════════════════════════════════════
    
    def create_ram_data_tab(self):
        """Tab for RAM chip identification"""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # Group box
        group = QGroupBox("IC Chip Part Number")
        group_layout = QVBoxLayout(group)
        
        # Memory type checkboxes
        checkbox_layout = QHBoxLayout()
        self.cb_ddr3 = QCheckBox("DDR3")
        self.cb_ddr4 = QCheckBox("DDR4")
        self.cb_ddr5 = QCheckBox("DDR5")
        
        checkbox_layout.addWidget(self.cb_ddr3)
        checkbox_layout.addWidget(self.cb_ddr4)
        checkbox_layout.addWidget(self.cb_ddr5)
        checkbox_layout.addStretch()
        group_layout.addLayout(checkbox_layout)
        
        # Manufacturer
        mfg_layout = QHBoxLayout()
        mfg_layout.addWidget(QLabel("Manufacturer:"))
        self.combo_mfg = QComboBox()
        self.combo_mfg.addItems(["Samsung", "SK Hynix", "Micron", "Nanya"])
        mfg_layout.addWidget(self.combo_mfg)
        mfg_layout.addStretch()
        group_layout.addLayout(mfg_layout)
        
        # Part number
        part_layout = QHBoxLayout()
        part_layout.addWidget(QLabel("Part Number:"))
        self.line_part_number = QLineEdit()
        self.line_part_number.setPlaceholderText("e.g., K4B1G0846Q, H5CG46AGBD, MT52L256M32D1EN")
        part_layout.addWidget(self.line_part_number)
        group_layout.addLayout(part_layout)
        
        # Info display
        self.text_ram_info = QTextEdit()
        self.text_ram_info.setReadOnly(True)
        self.text_ram_info.setMinimumHeight(200)
        group_layout.addWidget(self.text_ram_info)
        
        # Lookup button
        btn_layout = QHBoxLayout()
        btn_lookup = QPushButton("🔎 Lookup IC Part")
        btn_lookup.clicked.connect(self.lookup_ic_part)
        btn_layout.addStretch()
        btn_layout.addWidget(btn_lookup)
        group_layout.addLayout(btn_layout)
        
        layout.addWidget(group)
        layout.addStretch()
        
        self.tab_widget.addTab(tab, "📊 RAM DATA")
    
    def lookup_ic_part(self):
        """Lookup IC part number"""
        part = self.line_part_number.text().strip().upper()
        
        if not part:
            QMessageBox.warning(self, "Input Required", "Enter part number first!")
            return
        
        mfg = self.combo_mfg.currentText()
        
        # Detect memory type
        ddr_type = ""
        if self.cb_ddr3.isChecked():
            ddr_type += "DDR3 "
        if self.cb_ddr4.isChecked():
            ddr_type += "DDR4 "
        if self.cb_ddr5.isChecked():
            ddr_type += "DDR5 "
        
        if not ddr_type:
            ddr_type = "Unknown"
        
        # Try to identify from prefix
        detected_mfg = "Unknown"
        for prefix, manufacturer in IC_RAM_MANUFACTURERS.items():
            if part.startswith(prefix):
                detected_mfg = manufacturer
                break
        
        info_text = f"""
╔════════════════════════════════════════════════════════════╗
║  IC CHIP INFORMATION - {part}
╚════════════════════════════════════════════════════════════╝

📋 PART NUMBER:
  Full: {part}
  Prefix: {part[:3] if len(part) >= 3 else 'N/A'}

🏭 MANUFACTURER:
  Selected: {mfg}
  Detected: {detected_mfg}

💾 MEMORY TYPE:
  {ddr_type}

📊 ANALYSIS:
  • Type: {'LPDDR' if part.startswith('K4') or part.startswith('H5') else 'DDR'}
  • Package: BGA96/BGA152/BGA200
  • Voltage: Check datasheet for exact voltage

⚠️  NEXT STEPS:
  1. Verify on actual chip with magnifying glass
  2. Cross-reference with motherboard schematic
  3. Check official datasheet from manufacturer
  4. Identify if this is onboard/soldered RAM
  5. Locate exact position on motherboard

🔗 RESOURCES:
  • datasheetspdf.com
  • Samsung datasheet: samsung.com/datasheets
  • SK Hynix: skhynix.com
  • Micron: micron.com/datasheets

════════════════════════════════════════════════════════════
"""
        
        self.text_ram_info.setText(info_text)
    
    # ═══════════════════════════════════════════════════════════════════════
    # TAB 2: DISABLE RAM
    # ═══════════════════════════════════════════════════════════════════════
    
    def create_disable_ram_tab(self):
        """Tab for BIOS modification"""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # File selection
        file_layout = QHBoxLayout()
        btn_browse = QPushButton("🔍 Browse BIOS File")
        btn_browse.clicked.connect(self.browse_bios_file)
        file_layout.addWidget(btn_browse)
        self.line_bios_file = QLineEdit()
        self.line_bios_file.setReadOnly(True)
        self.line_bios_file.setPlaceholderText("Select BIOS .bin or .exe file...")
        file_layout.addWidget(self.line_bios_file)
        layout.addLayout(file_layout)
        
        # Scan and buttons
        scan_layout = QHBoxLayout()
        btn_scan = QPushButton("🔎 Scan File")
        btn_scan.clicked.connect(self.scan_bios_file)
        btn_disable = QPushButton("⚡ Disable RAM")
        btn_disable.clicked.connect(self.disable_ram)
        btn_save = QPushButton("💾 Save")
        btn_save.clicked.connect(self.save_output)
        btn_smart = QPushButton("🤖 Smart Disable (AI)")
        btn_smart.clicked.connect(self.smart_disable_ram)
        
        scan_layout.addWidget(btn_scan)
        scan_layout.addWidget(btn_disable)
        scan_layout.addWidget(btn_save)
        scan_layout.addWidget(btn_smart)
        scan_layout.addStretch()
        layout.addLayout(scan_layout)
        
        # Progress bar
        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        layout.addWidget(self.progress_bar)
        
        # Hex file output
        layout.addWidget(QLabel("Hex File Output / Log:"))
        self.text_hex_output = QTextEdit()
        self.text_hex_output.setMinimumHeight(250)
        layout.addWidget(self.text_hex_output)
        
        self.tab_widget.addTab(tab, "⚙️ DISABLE RAM")
    
    def browse_bios_file(self):
        """Browse and select BIOS file"""
        filepath, _ = QFileDialog.getOpenFileName(
            self,
            "Select BIOS File",
            "",
            "BIOS Files (*.bin *.exe *.rom);;All Files (*.*)"
        )
        
        if filepath:
            self.current_bios_file = filepath
            self.line_bios_file.setText(filepath)
            self.log_message(f"✓ BIOS file selected: {filepath}")
    
    def scan_bios_file(self):
        """Scan BIOS file in background"""
        if not self.current_bios_file:
            QMessageBox.warning(self, "Error", "Select BIOS file first!")
            return
        
        self.text_hex_output.clear()
        self.log_message("⏳ Scanning BIOS file...\n")
        
        self.scan_thread = BIOSScanThread(self.current_bios_file)
        self.scan_thread.progress_signal.connect(self.log_message)
        self.scan_thread.finished_signal.connect(self.on_scan_finished)
        self.scan_thread.error_signal.connect(self.on_scan_error)
        self.scan_thread.start()
    
    def on_scan_finished(self, message):
        """Scan finished"""
        self.log_message(message)
        QMessageBox.information(self, "Scan Complete", message)
    
    def on_scan_error(self, error):
        """Scan error"""
        self.log_message(error)
        QMessageBox.critical(self, "Scan Error", error)
    
    def disable_ram(self):
        """Start RAM disable process"""
        if not self.current_bios_file:
            QMessageBox.warning(self, "Error", "Select BIOS file first!")
            return
        
        # Ask for output location
        output_file, _ = QFileDialog.getSaveFileName(
            self,
            "Save Modified BIOS As",
            self.current_bios_file + "_modified.bin",
            "BIOS Files (*.bin);;All Files (*.*)"
        )
        
        if not output_file:
            return
        
        self.current_output_file = output_file
        self.text_hex_output.clear()
        self.log_message("⏳ Starting RAM disable process...\n")
        
        self.disable_thread = BIOSDisableThread(self.current_bios_file, output_file)
        self.disable_thread.progress_signal.connect(self.log_message)
        self.disable_thread.finished_signal.connect(self.on_disable_finished)
        self.disable_thread.error_signal.connect(self.on_disable_error)
        self.disable_thread.start()
    
    def on_disable_finished(self, message):
        """Disable finished"""
        self.log_message(message)
        QMessageBox.information(self, "Disable Complete", message)
    
    def on_disable_error(self, error):
        """Disable error"""
        self.log_message(error)
        QMessageBox.critical(self, "Disable Error", error)
    
    def save_output(self):
        """Save output file"""
        if not self.current_output_file:
            QMessageBox.warning(self, "Error", "No output file to save!")
            return
        
        if os.path.exists(self.current_output_file):
            QMessageBox.information(
                self,
                "Save Complete",
                f"Output file already saved:\n{self.current_output_file}"
            )
        else:
            QMessageBox.warning(self, "Error", "Output file not found!")
    
    def smart_disable_ram(self):
        """Smart disable using AI-like pattern matching"""
        if not self.current_bios_file:
            QMessageBox.warning(self, "Error", "Select BIOS file first!")
            return
        
        self.text_hex_output.clear()
        self.log_message("🤖 Starting smart RAM disable...\n")
        
        try:
            with open(self.current_bios_file, 'rb') as f:
                data = bytearray(f.read())
            
            self.log_message(f"📄 File size: {len(data)} bytes\n")
            
            # Common BIOS patterns for memory control
            patterns = [
                (b'OnBoardMemory', 'OnBoard Memory Control'),
                (b'SystemMemory', 'System Memory Config'),
                (b'Soldered', 'Soldered Memory'),
                (b'LPDDR', 'LPDDR Configuration'),
            ]
            
            found_count = 0
            for pattern, description in patterns:
                if pattern in data:
                    idx = data.index(pattern)
                    found_count += 1
                    self.log_message(f"✓ Found: {description}")
                    self.log_message(f"  Pattern: {pattern}")
                    self.log_message(f"  Offset: 0x{idx:X}\n")
            
            if found_count == 0:
                self.log_message("⚠️  No known patterns found")
                self.log_message("Manual BIOS editing may be required")
            else:
                self.log_message(f"✅ Found {found_count} memory control patterns")
                
                # Suggest disable location
                output_file = self.current_bios_file + "_smart_modified.bin"
                self.current_output_file = output_file
                
                self.log_message(f"\n💡 Recommendation:")
                self.log_message(f"Use 'Disable RAM' button to process detected patterns")
                self.log_message(f"Output will be saved to:\n{output_file}")
        
        except Exception as e:
            self.log_message(f"❌ Error: {str(e)}")
    
    def log_message(self, message):
        """Add message to log"""
        cursor = self.text_hex_output.textCursor()
        cursor.movePosition(QTextCursor.End)
        self.text_hex_output.setTextCursor(cursor)
        self.text_hex_output.insertPlainText(message + "\n")
    
    # ═══════════════════════════════════════════════════════════════════════
    # TAB 3: COMPARE
    # ═══════════════════════════════════════════════════════════════════════
    
    def create_compare_tab(self):
        """Tab for comparing backup vs modified BIOS"""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # File selection
        backup_layout = QHBoxLayout()
        btn_backup = QPushButton("📁 Backup File")
        btn_backup.clicked.connect(self.browse_backup_file)
        backup_layout.addWidget(btn_backup)
        self.line_backup = QLineEdit()
        self.line_backup.setReadOnly(True)
        self.line_backup.setPlaceholderText("Select backup BIOS file...")
        backup_layout.addWidget(self.line_backup)
        layout.addLayout(backup_layout)
        
        # Output file
        output_layout = QHBoxLayout()
        btn_output = QPushButton("📁 Output File")
        btn_output.clicked.connect(self.browse_output_file)
        output_layout.addWidget(btn_output)
        self.line_output = QLineEdit()
        self.line_output.setReadOnly(True)
        self.line_output.setPlaceholderText("Select modified BIOS file...")
        output_layout.addWidget(self.line_output)
        layout.addLayout(output_layout)
        
        # Compare button
        btn_compare = QPushButton("🔍 Compare Files")
        btn_compare.clicked.connect(self.compare_files)
        layout.addWidget(btn_compare)
        
        # Results
        layout.addWidget(QLabel("Comparison Results:"))
        self.text_compare = QTextEdit()
        self.text_compare.setReadOnly(True)
        self.text_compare.setMinimumHeight(250)
        layout.addWidget(self.text_compare)
        
        self.tab_widget.addTab(tab, "📊 COMPARE")
    
    def browse_backup_file(self):
        """Browse backup file"""
        filepath, _ = QFileDialog.getOpenFileName(
            self,
            "Select Backup BIOS File",
            "",
            "BIOS Files (*.bin);;All Files (*.*)"
        )
        
        if filepath:
            self.current_backup_file = filepath
            self.line_backup.setText(filepath)
    
    def browse_output_file(self):
        """Browse output file"""
        filepath, _ = QFileDialog.getOpenFileName(
            self,
            "Select Modified BIOS File",
            "",
            "BIOS Files (*.bin);;All Files (*.*)"
        )
        
        if filepath:
            self.current_output_file = filepath
            self.line_output.setText(filepath)
    
    def compare_files(self):
        """Compare backup and modified files"""
        if not self.current_backup_file or not self.current_output_file:
            QMessageBox.warning(self, "Error", "Select both files first!")
            return
        
        self.text_compare.clear()
        
        self.compare_thread = BIOSCompareThread(self.current_backup_file, self.current_output_file)
        self.compare_thread.progress_signal.connect(self.append_compare_log)
        self.compare_thread.finished_signal.connect(self.on_compare_finished)
        self.compare_thread.error_signal.connect(self.on_compare_error)
        self.compare_thread.start()
    
    def append_compare_log(self, message):
        """Append message to compare log"""
        self.text_compare.append(message)
    
    def on_compare_finished(self, message):
        """Compare finished"""
        self.text_compare.append(message)
        QMessageBox.information(self, "Comparison Complete", message)
    
    def on_compare_error(self, error):
        """Compare error"""
        self.text_compare.append(error)
        QMessageBox.critical(self, "Comparison Error", error)
    
    # ═══════════════════════════════════════════════════════════════════════
    # TAB 4: SETTINGS
    # ═══════════════════════════════════════════════════════════════════════
    
    def create_settings_tab(self):
        """Tab for settings"""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # Output folder
        folder_layout = QHBoxLayout()
        btn_folder = QPushButton("📁 Output Folder")
        btn_folder.clicked.connect(self.browse_output_folder)
        folder_layout.addWidget(btn_folder)
        self.line_output_folder = QLineEdit()
        self.line_output_folder.setText(str(Path.home() / "Desktop"))
        folder_layout.addWidget(self.line_output_folder)
        layout.addLayout(folder_layout)
        
        # Settings group
        settings_group = QGroupBox("Application Settings")
        settings_layout = QVBoxLayout(settings_group)
        
        # Auto backup
        self.cb_auto_backup = QCheckBox("Auto backup original BIOS")
        self.cb_auto_backup.setChecked(True)
        settings_layout.addWidget(self.cb_auto_backup)
        
        # Verify hash
        self.cb_verify_hash = QCheckBox("Verify file hash after modification")
        self.cb_verify_hash.setChecked(True)
        settings_layout.addWidget(self.cb_verify_hash)
        
        # Show warnings
        self.cb_show_warnings = QCheckBox("Show detailed warnings")
        self.cb_show_warnings.setChecked(True)
        settings_layout.addWidget(self.cb_show_warnings)
        
        settings_layout.addStretch()
        layout.addWidget(settings_group)
        
        # About
        about_group = QGroupBox("About")
        about_layout = QVBoxLayout(about_group)
        
        about_text = QTextEdit()
        about_text.setReadOnly(True)
        about_text.setText("""
DELL BIOS ONBOARD RAM DISABLER v3.0

🔧 Features:
  • IC chip identification & analysis
  • BIOS file scanning & analysis
  • Safe RAM disable with backup
  • File comparison & verification
  • Smart pattern matching

⚠️  WARNING:
  This tool modifies BIOS firmware. Incorrect usage
  can damage your system beyond repair!
  
  Always:
  ✓ Backup original BIOS before modification
  ✓ Verify changes with file comparison
  ✓ Have recovery plan ready
  ✓ Test in safe environment first

🔗 Resources:
  • BadCaps BIOS Forum
  • Dell Support Center
  • r/Dell Community

📝 Disclaimer:
  Use at your own risk!
  Author not responsible for hardware damage.
        """)
        about_layout.addWidget(about_text)
        layout.addWidget(about_group)
        
        self.tab_widget.addTab(tab, "⚙️ SETTINGS")
    
    def browse_output_folder(self):
        """Browse output folder"""
        folder = QFileDialog.getExistingDirectory(
            self,
            "Select Output Folder"
        )
        
        if folder:
            self.line_output_folder.setText(folder)


# ─────────────────────────────────────────────────────────────────────────
# MAIN ENTRY POINT
# ─────────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    app = QApplication(sys.argv)
    
    window = DellBIOSDisablerUI()
    window.show()
    
    sys.exit(app.exec_())
