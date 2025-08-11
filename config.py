import os
from typing import Dict, Any

# OpenAI Configuration
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "your-api-key-here")
OPENAI_MODEL = "gpt-4o"
OPENAI_BASE_URL = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1")

# Chainlit Configuration
CHAINLIT_CONFIG = {
    "theme": "light",
    "session_timeout": 3600,
    "max_message_length": 4000,
}

# Demo Data Configuration
DEMO_CUSTOMERS = {
    "Schlüter Automodelle": {
        "customer_id": "CUST_001",
        "contact": "Schmidt, Thomas",
        "default_products": [
            {
                "item_id": "BT-4471-X",
                "name": "Automotive Kunststoff-Bauteil",
                "unit_price": 12.50,
            }
        ],
    },
    "Henke Kunststoffe": {
        "customer_id": "CUST_002",
        "contact": "Weber, Maria",
        "default_products": [
            {
                "item_id": "BT-5522-P",
                "name": "Industrial Polymer Teil",
                "unit_price": 18.75,
            }
        ],
    },
    "Tölke": {
        "customer_id": "CUST_003",
        "contact": "Tölke, Andreas",
        "machine_types": ["CNC_MILL_X200", "LASER_CUT_500"],
        "sla_hours": 4,
    },
}

DEMO_INVENTORY = {
    "BT-4471-X": {
        "current_stock": 150,
        "item_name": "Automotive Kunststoff-Bauteil",
        "location": "Lager A1",
        "reorder_point": 100,
        "unit_cost": 8.75,
        "bom": {
            "materials": [{"material_id": "POLYMER_A", "qty_per_unit_kg": 0.5}],
            "labor_minutes": 12,
            "machine_minutes": 8,
        },
    },
    "BT-5522-P": {
        "current_stock": 75,
        "item_name": "Industrial Polymer Teil",
        "location": "Lager B2",
        "reorder_point": 50,
        "unit_cost": 14.25,
        "bom": {
            "materials": [{"material_id": "POLYMER_X", "qty_per_unit_kg": 0.5}],
            "labor_minutes": 15,
            "machine_minutes": 10,
        },
    },
}

DEMO_MACHINES = {
    "SPRITZGUSS_5": {
        "machine_name": "Spritzgussmaschine 5",
        "current_job": {"customer": "Hof Sandering", "end_date": "2025-08-18"},
        "capacity_units_per_day": 120,
        "energy_consumption_kw": 25,
    },
    "LASER_CUT_1": {
        "machine_name": "Laserschneidmaschine 1",
        "current_job": {"customer": "Mueller GmbH", "end_date": "2025-08-20"},
        "energy_consumption_kw": 45,
        "peak_hours": ["15:30-16:30"],
    },
}
