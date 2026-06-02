"""
IC RAM DATABASE
Comprehensive database for DDR3/DDR4/DDR5 memory chips
Support for onboard/soldered memory identification
"""

import re

# Main onboard RAM database for common laptop models
ONBOARD_RAM_DATABASE = {
    # Samsung DDR3
    "K4B1G0846Q": {
        "manufacturer": "Samsung",
        "type": "DDR3",
        "capacity": "1GB",
        "speed": "1066 MHz",
        "package": "BGA96",
        "voltage": "1.5V",
        "notes": "Older laptops/tablets"
    },
    "K4B2G1646Q": {
        "manufacturer": "Samsung",
        "type": "DDR3",
        "capacity": "2GB",
        "speed": "1066 MHz",
        "package": "BGA96",
        "voltage": "1.5V",
        "notes": "NetBook/Ultrabook"
    },
    "K4B4G0846Q": {
        "manufacturer": "Samsung",
        "type": "DDR3",
        "capacity": "4GB",
        "speed": "1066 MHz",
        "package": "BGA96",
        "voltage": "1.5V",
        "notes": "Common in older Dell laptops"
    },
    
    # Samsung DDR4
    "K4A4G045WF": {
        "manufacturer": "Samsung",
        "type": "DDR4",
        "capacity": "4GB",
        "speed": "2400 MHz",
        "package": "BGA152",
        "voltage": "1.2V",
        "notes": "Popular in Dell laptops"
    },
    "K4A8G045WC": {
        "manufacturer": "Samsung",
        "type": "DDR4",
        "capacity": "8GB",
        "speed": "2400 MHz",
        "package": "BGA152",
        "voltage": "1.2V",
        "notes": "Mid-range Dell systems"
    },
    "K4AHG045WD": {
        "manufacturer": "Samsung",
        "type": "DDR4",
        "capacity": "8GB",
        "speed": "2667 MHz",
        "package": "BGA152",
        "voltage": "1.2V",
        "notes": "XPS/Premium models"
    },
    
    # Samsung DDR5
    "K4AAG085WA": {
        "manufacturer": "Samsung",
        "type": "DDR5",
        "capacity": "8GB",
        "speed": "4800 MHz",
        "package": "BGA200",
        "voltage": "1.1V",
        "notes": "New Dell laptops"
    },
    "K4AAG085WB": {
        "manufacturer": "Samsung",
        "type": "DDR5",
        "capacity": "8GB",
        "speed": "5200 MHz",
        "package": "BGA200",
        "voltage": "1.1V",
        "notes": "Premium XPS/Alienware"
    },
    
    # SK Hynix DDR3
    "H5TQ1G63DFR": {
        "manufacturer": "SK Hynix",
        "type": "DDR3",
        "capacity": "1GB",
        "speed": "800 MHz",
        "package": "BGA96",
        "voltage": "1.5V",
        "notes": "Budget laptops"
    },
    "H5TQ2G63DFR": {
        "manufacturer": "SK Hynix",
        "type": "DDR3",
        "capacity": "2GB",
        "speed": "800 MHz",
        "package": "BGA96",
        "voltage": "1.5V",
        "notes": "Dell Inspiron/Vostro"
    },
    "H5TQ4G63DFR": {
        "manufacturer": "SK Hynix",
        "type": "DDR3",
        "capacity": "4GB",
        "speed": "800 MHz",
        "package": "BGA96",
        "voltage": "1.5V",
        "notes": "Common in many laptops"
    },
    
    # SK Hynix DDR4
    "H5AN8G6NBJR": {
        "manufacturer": "SK Hynix",
        "type": "DDR4",
        "capacity": "8GB",
        "speed": "2400 MHz",
        "package": "BGA152",
        "voltage": "1.2V",
        "notes": "Dell onboard"
    },
    "H5AN8G6NMFR": {
        "manufacturer": "SK Hynix",
        "type": "DDR4",
        "capacity": "8GB",
        "speed": "2667 MHz",
        "package": "BGA152",
        "voltage": "1.2V",
        "notes": "Mid-range systems"
    },
    
    # Micron DDR3
    "MT52L256M32D1EN": {
        "manufacturer": "Micron",
        "type": "DDR3",
        "capacity": "4GB",
        "speed": "1600 MHz",
        "package": "BGA96",
        "voltage": "1.35V",
        "notes": "Popular in Inspiron"
    },
    "MT52L512M32D2PF": {
        "manufacturer": "Micron",
        "type": "DDR3",
        "capacity": "2GB",
        "speed": "1600 MHz",
        "package": "BGA96",
        "voltage": "1.35V",
        "notes": "Entry-level"
    },
    
    # Micron DDR4
    "MT40A1G16RC": {
        "manufacturer": "Micron",
        "type": "DDR4",
        "capacity": "8GB",
        "speed": "2666 MHz",
        "package": "BGA152",
        "voltage": "1.2V",
        "notes": "Standard onboard"
    },
    "MT40A2G16RC": {
        "manufacturer": "Micron",
        "type": "DDR4",
        "capacity": "16GB",
        "speed": "2400 MHz",
        "package": "BGA152",
        "voltage": "1.2V",
        "notes": "High-capacity models"
    },
    
    # Nanya DDR3
    "NT5CB64M16GV": {
        "manufacturer": "Nanya",
        "type": "DDR3",
        "capacity": "4GB",
        "speed": "1333 MHz",
        "package": "BGA96",
        "voltage": "1.5V",
        "notes": "Budget systems"
    },
    
    # Nanya DDR4
    "NT6CL64Z88SQA": {
        "manufacturer": "Nanya",
        "type": "DDR4",
        "capacity": "8GB",
        "speed": "2400 MHz",
        "package": "BGA152",
        "voltage": "1.2V",
        "notes": "OEM systems"
    },
}

# Manufacturer prefix codes
MANUFACTURER_CODES = {
    "K4": "Samsung",
    "K3": "Samsung",
    "H5": "SK Hynix",
    "AD": "SK Hynix",
    "D9": "SK Hynix",
    "MT": "Micron",
    "M5": "Micron",
    "NT": "Nanya",
    "EE": "Elpida",
    "CE": "Samsung",
    "HY": "SK Hynix"
}

# LPDDR variants (Low Power DDR)
LPDDR_VARIANTS = {
    "LPDDR3": {
        "voltage": "1.2V",
        "speed": "1600-2133 MHz",
        "common_in": "Tablets, Ultrabooks, Smartphones",
        "package": "BGA96/BGA152"
    },
    "LPDDR4": {
        "voltage": "1.1V",
        "speed": "3733 MHz",
        "common_in": "Premium tablets, Flagship phones",
        "package": "BGA152/BGA168"
    },
    "LPDDR5": {
        "voltage": "1.05V",
        "speed": "6400-8533 MHz",
        "common_in": "Latest smartphones, Premium tablets",
        "package": "BGA200"
    }
}

def get_ic_info(part_number):
    """
    Get IC information from database
    
    Args:
        part_number: Full IC part number (e.g., 'K4B4G0846Q')
    
    Returns:
        Dictionary with IC information or None
    """
    part_number = part_number.strip().upper()
    
    if part_number in ONBOARD_RAM_DATABASE:
        return ONBOARD_RAM_DATABASE[part_number]
    
    return None

def get_manufacturer(part_number):
    """
    Detect manufacturer from part number prefix
    
    Args:
        part_number: IC part number
    
    Returns:
        Manufacturer name or "Unknown"
    """
    part_number = part_number.strip().upper()
    
    # Check first 2-3 characters
    for prefix, mfg in MANUFACTURER_CODES.items():
        if part_number.startswith(prefix):
            return mfg
    
    return "Unknown"

def search_by_type(memory_type):
    """
    Search database by memory type (DDR3/DDR4/DDR5)
    
    Args:
        memory_type: Memory type (e.g., 'DDR4')
    
    Returns:
        Dictionary of matching part numbers and info
    """
    results = {}
    memory_type = memory_type.upper()
    
    for part, info in ONBOARD_RAM_DATABASE.items():
        if info.get("type") == memory_type:
            results[part] = info
    
    return results

def search_by_manufacturer(manufacturer):
    """
    Search database by manufacturer
    
    Args:
        manufacturer: Manufacturer name (e.g., 'Samsung')
    
    Returns:
        Dictionary of matching part numbers and info
    """
    results = {}
    manufacturer = manufacturer.lower()
    
    for part, info in ONBOARD_RAM_DATABASE.items():
        if info.get("manufacturer", "").lower() == manufacturer:
            results[part] = info
    
    return results

def search_by_capacity(capacity_gb):
    """
    Search database by capacity
    
    Args:
        capacity_gb: Capacity in GB (e.g., '8GB')
    
    Returns:
        Dictionary of matching part numbers and info
    """
    results = {}
    
    for part, info in ONBOARD_RAM_DATABASE.items():
        if str(capacity_gb) in info.get("capacity", ""):
            results[part] = info
    
    return results

def validate_part_number(part_number):
    """
    Validate if part number format is correct
    
    Args:
        part_number: Part number to validate
    
    Returns:
        Boolean - True if valid format, False otherwise
    """
    part_number = part_number.strip().upper()
    
    # Common IC part number patterns
    patterns = [
        r"^[A-Z][0-9][A-Z][A-Z][0-9][A-Z][0-9]{3}[A-Z]{0,3}$",  # K4B4G0846Q
        r"^[A-Z]{2}[0-9]{2}[A-Z]{2}[0-9]{4}[A-Z]{0,3}$",         # MT52L256...
        r"^[A-Z][0-9][A-Z]{2}[0-9]{4}[A-Z]{2}$",                 # H5CG46...
    ]
    
    for pattern in patterns:
        if re.match(pattern, part_number):
            return True
    
    return False

def get_memory_controller_addresses(model_name):
    """
    Get BIOS memory controller addresses for specific laptop models
    
    Args:
        model_name: Laptop model name
    
    Returns:
        Dictionary with memory control addresses and strings
    """
    
    memory_profiles = {
        "Inspiron 13 5320": {
            "bios_pattern": "O1HHQF6A.exe",
            "memory_strings": ["OnBoardMemory", "SystemMemory"],
            "offset_ranges": [(0x80000, 0x90000), (0xF0000, 0x100000)],
            "enable_value": 0x01,
            "disable_value": 0x00
        },
        "XPS 13 9320": {
            "bios_pattern": "TXHQF6A.exe",
            "memory_strings": ["OnBoardMemoryConfig", "LPDDRControl"],
            "offset_ranges": [(0x80000, 0x90000), (0xF0000, 0x100000)],
            "enable_value": 0x01,
            "disable_value": 0x00
        },
        "Inspiron 15 5520": {
            "bios_pattern": "J3HHQF6A.exe",
            "memory_strings": ["OnBoardMemory", "SystemMemory"],
            "offset_ranges": [(0x80000, 0x90000), (0xE0000, 0x100000)],
            "enable_value": 0x01,
            "disable_value": 0x00
        }
    }
    
    return memory_profiles.get(model_name, None)

def extract_memory_region(bios_data, start_offset, end_offset):
    """
    Extract memory configuration region from BIOS
    
    Args:
        bios_data: Full BIOS binary data
        start_offset: Start address
        end_offset: End address
    
    Returns:
        Binary region or None
    """
    try:
        if start_offset < 0 or end_offset > len(bios_data) or start_offset >= end_offset:
            return None
        
        return bios_data[start_offset:end_offset]
    except Exception:
        return None

# Export for use
__all__ = [
    'ONBOARD_RAM_DATABASE',
    'MANUFACTURER_CODES',
    'LPDDR_VARIANTS',
    'get_ic_info',
    'get_manufacturer',
    'search_by_type',
    'search_by_manufacturer',
    'search_by_capacity',
    'validate_part_number',
    'get_memory_controller_addresses',
    'extract_memory_region'
]
