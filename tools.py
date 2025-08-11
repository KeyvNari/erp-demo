import json
import datetime
from typing import Dict, Any, List
from difflib import SequenceMatcher
from dataclasses import dataclass
import math

# Load the dummy database
DUMMY_DATABASE = {
    "customers": [
        {
            "id": "CUST001",
            "name": "Schlüter Automodelle gmbh",
            "type": "automotive",
            "priority": "high",
            "contact_email": "bestellung@schlueter-auto.de",
            "typical_products": ["PART_AUTO_001", "PART_AUTO_002"],
            "contract_terms": {"payment_days": 30, "discount": 0.05},
        },
        {
            "id": "CUST001",
            "name": "Schlüter gmbh",
            "type": "automotive",
            "priority": "high",
            "contact_email": "bestellung@schlueter-auto.de",
            "typical_products": ["PART_AUTO_001", "PART_AUTO_002"],
            "contract_terms": {"payment_days": 30, "discount": 0.05},
        },
        {
            "id": "CUST002",
            "name": "Henke Kunststoffe",
            "type": "industrial",
            "priority": "medium",
            "contact_email": "anfrage@henke-kunststoff.de",
            "typical_products": ["PART_PLASTIC_001"],
            "contract_terms": {"payment_days": 45, "discount": 0.03},
        },
        {
            "id": "CUST003",
            "name": "Hof Sandering",
            "type": "agricultural",
            "priority": "medium",
            "contact_email": "info@hof-sandering.de",
            "typical_products": ["PART_AGRI_001"],
            "contract_terms": {"payment_days": 30, "discount": 0.02},
        },
        {
            "id": "CUST004",
            "name": "Tölke Maschinenbau",
            "type": "industrial",
            "priority": "high",
            "contact_email": "service@toelke-maschinen.de",
            "service_contract": {
                "response_time_hours": 4,
                "certification_required": "TOELKE_CERT",
            },
        },
    ],
    "inventory": [
        {
            "item_id": "PART_AUTO_001",
            "name": "Automotive Component A1",
            "current_stock": 150,
            "reorder_point": 200,
            "unit": "pieces",
            "location": "Lager-A-01",
        },
        {
            "item_id": "PART_AUTO_002",
            "name": "Automotive Component A1",
            "current_stock": 43,
            "reorder_point": 2,
            "unit": "pieces",
            "location": "Lager-A-01",
        },
        {
            "item_id": "PART_PLASTIC_001",
            "name": "Industrial Plastic Component",
            "current_stock": 50,
            "reorder_point": 100,
            "unit": "pieces",
            "location": "Lager-B-02",
        },
        {
            "item_id": "PART_AGRI_001",
            "name": "Agricultural Component",
            "current_stock": 200,
            "reorder_point": 150,
            "unit": "pieces",
            "location": "Lager-C-01",
        },
    ],
    "raw_materials": [
        {
            "material_id": "POLYMER_PLA",
            "name": "PLA Polymer Granulat",
            "current_stock": 5000,
            "unit": "kg",
            "cost_per_unit": 3.20,
            "supplier": "ChemSupply GmbH",
            "location": "Rohstoff-001",
        },
        {
            "material_id": "STEEL_304",
            "name": "Stainless Steel 304",
            "current_stock": 2000,
            "unit": "kg",
            "cost_per_unit": 8.50,
            "supplier": "MetalWorks AG",
            "location": "Rohstoff-002",
        },
        {
            "material_id": "ALUMINUM_6061",
            "name": "Aluminum Alloy 6061",
            "current_stock": 1500,
            "unit": "kg",
            "cost_per_unit": 4.75,
            "supplier": "AluminiumTech",
            "location": "Rohstoff-003",
        },
    ],
    "bill_of_materials": [
        {
            "item_id": "PART_AUTO_001",
            "materials": [
                {"material_id": "POLYMER_PLA", "quantity_per_unit": 0.5},
                {"material_id": "STEEL_304", "quantity_per_unit": 0.1},
            ],
            "production_time_minutes": 15,
            "machine_required": "MILL_001",
        },
        {
            "item_id": "PART_PLASTIC_001",
            "materials": [{"material_id": "POLYMER_PLA", "quantity_per_unit": 0.8}],
            "production_time_minutes": 12,
            "machine_required": "INJECTION_001",
        },
        {
            "item_id": "PART_AGRI_001",
            "materials": [
                {"material_id": "ALUMINUM_6061", "quantity_per_unit": 0.3},
                {"material_id": "STEEL_304", "quantity_per_unit": 0.2},
            ],
            "production_time_minutes": 20,
            "machine_required": "LASER_001",
        },
    ],
    "machines": [
        {
            "machine_id": "MILL_001",
            "name": "CNC Milling Machine 1",
            "status": "operational",
            "hourly_rate": 45.00,
            "energy_consumption_kwh": 12.5,
            "location": "Production Hall A",
            "current_schedule": [
                {
                    "order_id": "ORD_SANDERING_001",
                    "customer": "Hof Sandering",
                    "start_time": "2025-08-12T08:00:00Z",
                    "end_time": "2025-08-15T17:00:00Z",
                    "product": "PART_AGRI_001",
                    "quantity": 400,
                    "priority": "medium",
                },
                {
                    "order_id": "ORD_STANDARD_002",
                    "customer": "Various",
                    "start_time": "2025-08-16T08:00:00Z",
                    "end_time": "2025-08-19T17:00:00Z",
                    "product": "PART_AUTO_001",
                    "quantity": 300,
                    "priority": "low",
                },
            ],
            "next_free_slot": "2025-08-19T17:00:00Z",
        },
        {
            "machine_id": "INJECTION_001",
            "name": "Injection Molding Machine 1",
            "status": "operational",
            "hourly_rate": 55.00,
            "energy_consumption_kwh": 18.2,
            "location": "Production Hall B",
            "current_schedule": [
                {
                    "order_id": "ORD_ROUTINE_001",
                    "customer": "Various",
                    "start_time": "2025-08-12T08:00:00Z",
                    "end_time": "2025-08-14T17:00:00Z",
                    "product": "PART_PLASTIC_001",
                    "quantity": 200,
                    "priority": "low",
                }
            ],
            "next_free_slot": "2025-08-14T17:00:00Z",
        },
        {
            "machine_id": "LASER_001",
            "name": "Laser Cutting Machine 1",
            "status": "operational",
            "hourly_rate": 75.00,
            "energy_consumption_kwh": 25.8,
            "location": "Production Hall C",
            "current_schedule": [
                {
                    "order_id": "ORD_PRIORITY_001",
                    "customer": "High Priority Client",
                    "start_time": "2025-08-11T14:00:00Z",
                    "end_time": "2025-08-12T10:00:00Z",
                    "product": "CUSTOM_PART_001",
                    "quantity": 50,
                    "priority": "high",
                }
            ],
            "next_free_slot": "2025-08-12T10:00:00Z",
        },
    ],
    "market_prices": [
        {
            "material_id": "POLYMER_PLA",
            "current_price": 3.45,
            "currency": "EUR",
            "price_date": "2025-08-11",
            "volatility": "high",
            "trend": "increasing",
        },
        {
            "material_id": "STEEL_304",
            "current_price": 8.75,
            "currency": "EUR",
            "price_date": "2025-08-11",
            "volatility": "medium",
            "trend": "stable",
        },
        {
            "material_id": "ALUMINUM_6061",
            "current_price": 4.90,
            "currency": "EUR",
            "price_date": "2025-08-11",
            "volatility": "low",
            "trend": "decreasing",
        },
    ],
    "labor_rates": [
        {"role": "machine_operator", "hourly_rate": 25.00, "overhead_factor": 1.8},
        {"role": "technician", "hourly_rate": 35.00, "overhead_factor": 1.6},
        {"role": "quality_control", "hourly_rate": 30.00, "overhead_factor": 1.7},
    ],
    "service_requests": [
        {
            "request_id": "SRV_001",
            "customer_id": "CUST004",
            "customer_name": "Tölke Maschinenbau",
            "priority": "emergency",
            "description": "Hydraulic system failure on main production line",
            "certification_required": "TOELKE_CERT",
            "created_at": "2025-08-11T14:30:00Z",
            "sla_deadline": "2025-08-11T18:30:00Z",
            "location": {
                "address": "Industriestraße 45, 49076 Osnabrück",
                "latitude": 52.2799,
                "longitude": 8.0472,
            },
        }
    ],
    "technicians": [
        {
            "technician_id": "TECH001",
            "name": "Anna Meyer",
            "certifications": ["BASIC_CERT", "HYDRAULIC_CERT", "TOELKE_CERT"],
            "current_location": {
                "latitude": 52.2500,
                "longitude": 8.0000,
                "last_updated": "2025-08-11T14:00:00Z",
            },
            "status": "available",
            "estimated_travel_time_to_toelke": 45,
        },
        {
            "technician_id": "TECH002",
            "name": "Marcus Schmidt",
            "certifications": ["BASIC_CERT", "ELECTRICAL_CERT"],
            "current_location": {
                "latitude": 52.3700,
                "longitude": 8.1600,
                "last_updated": "2025-08-11T14:00:00Z",
            },
            "status": "busy",
            "estimated_travel_time_to_toelke": 95,
        },
        {
            "technician_id": "TECH003",
            "name": "Sarah Weber",
            "certifications": ["BASIC_CERT", "MECHANICAL_CERT", "TOELKE_CERT"],
            "current_location": {
                "latitude": 52.4100,
                "longitude": 8.2200,
                "last_updated": "2025-08-11T14:00:00Z",
            },
            "status": "available",
            "estimated_travel_time_to_toelke": 120,
        },
    ],
    "spare_parts": [
        {
            "part_id": "HYDRAULIC_PUMP_001",
            "name": "Hydraulic Pump Type A",
            "current_stock": 3,
            "location": "Service-Lager-001",
            "compatible_machines": ["TOELKE_MACHINE_TYPE_A"],
            "unit_cost": 450.00,
        },
        {
            "part_id": "HYDRAULIC_SEAL_KIT",
            "name": "Hydraulic Seal Kit",
            "current_stock": 15,
            "location": "Service-Lager-002",
            "compatible_machines": ["TOELKE_MACHINE_TYPE_A", "TOELKE_MACHINE_TYPE_B"],
            "unit_cost": 89.50,
        },
    ],
    "energy_consumption_data": [
        {
            "machine_id": "LASER_001",
            "hour": "15:00-16:00",
            "consumption_kwh": 25.8,
            "cost_per_kwh": 0.32,
        },
        {
            "machine_id": "LASER_001",
            "hour": "16:00-17:00",
            "consumption_kwh": 25.8,
            "cost_per_kwh": 0.32,
        },
        {
            "machine_id": "LASER_001",
            "hour": "17:00-18:00",
            "consumption_kwh": 25.8,
            "cost_per_kwh": 0.32,
        },
        {
            "machine_id": "INJECTION_001",
            "hour": "15:00-16:00",
            "consumption_kwh": 18.2,
            "cost_per_kwh": 0.32,
        },
        {
            "machine_id": "MILL_001",
            "hour": "15:00-16:00",
            "consumption_kwh": 12.5,
            "cost_per_kwh": 0.32,
        },
    ],
    "production_schedules": {
        "current_total_energy_15_18": 197.1,
        "target_reduction_percent": 15,
        "target_energy_15_18": 167.5,
        "alternative_schedules": [
            {
                "schedule_id": "MORNING_SHIFT",
                "description": "Move all laser cutting to morning hours",
                "energy_15_18": 155.2,
                "total_delay_minutes": 240,
                "feasibility": "poor",
            },
            {
                "schedule_id": "INTERLEAVED",
                "description": "Interleave high and low energy tasks",
                "energy_15_18": 165.8,
                "total_delay_minutes": 25,
                "feasibility": "excellent",
            },
        ],
    },
    "quote_templates": [
        {
            "template_id": "STANDARD_QUOTE",
            "company_header": "APIOS Fertigungstechnik GmbH",
            "validity_days": 48,
            "terms": "Zahlung binnen 30 Tagen ohne Abzug",
        }
    ],
    "system_settings": {
        "current_datetime": "2025-08-11T15:00:00Z",
        "default_margin_percent": 25,
        "emergency_response_time_hours": 4,
    },
}

from typing import List, Dict, Any
from difflib import SequenceMatcher
from dataclasses import dataclass
import re


@dataclass
class SearchResult:
    """Container for search results with similarity and keyword scores"""

    item: Dict[str, Any]
    similarity_score: float
    keyword_score: float
    combined_score: float
    match_type: str  # 'exact', 'fuzzy', 'keyword', 'partial'


def fuzzy_search(
    search_term: str,
    items: List[Dict],
    search_fields: List[str],
    fuzzy_threshold: float = 0.6,
    keyword_weight: float = 0.5,
) -> List[SearchResult]:
    """
    Perform combined fuzzy and full-text keyword search on a list of dictionaries.

    Args:
        search_term: Term to search for
        items: List of dictionaries to search in
        search_fields: Fields to search in each dictionary
        fuzzy_threshold: Minimum similarity score for fuzzy matching (0.0 to 1.0)
        keyword_weight: Weight for keyword score in combined score (0.0 to 1.0, default 0.5)

    Returns:
        List of SearchResult objects sorted by combined score
    """
    results = []
    search_term_lower = search_term.lower().strip()

    # Split search term into keywords, preserving underscores for identifiers
    # Use a custom split to handle identifiers like "PART_AUTO"
    keywords = []
    if "_" in search_term_lower:
        # Treat terms with underscores as single keywords and split others
        parts = re.split(r"\s+", search_term_lower)
        for part in parts:
            if part:
                keywords.append(part)
    else:
        # Split on non-alphanumeric characters for regular text
        keywords = [word for word in re.split(r"\W+", search_term_lower) if word]

    total_keywords = len(keywords) if keywords else 1  # Avoid division by zero

    for item in items:
        max_fuzzy_similarity = 0.0
        keyword_matches = 0
        best_match_type = "none"

        for field in search_fields:
            if field in item and item[field]:
                field_value = str(item[field]).lower()

                # Exact match
                if search_term_lower == field_value:
                    max_fuzzy_similarity = 1.0
                    keyword_matches = total_keywords
                    best_match_type = "exact"
                    break

                # Partial match (substring)
                if search_term_lower in field_value or field_value in search_term_lower:
                    partial_similarity = len(search_term_lower) / max(
                        len(field_value), len(search_term_lower)
                    )
                    if partial_similarity > max_fuzzy_similarity:
                        max_fuzzy_similarity = partial_similarity
                        best_match_type = "partial"

                # Fuzzy match using SequenceMatcher
                fuzzy_similarity = SequenceMatcher(
                    None, search_term_lower, field_value
                ).ratio()
                if fuzzy_similarity > max_fuzzy_similarity:
                    max_fuzzy_similarity = fuzzy_similarity
                    best_match_type = "fuzzy"

                # Keyword match
                field_words = set()
                # For identifiers, include both the full field value and split words
                field_words.add(field_value)
                field_words.update(
                    word for word in re.split(r"\W+", field_value) if word
                )
                if "_" in field_value:
                    # Also include components of identifiers with underscores
                    field_words.update(word for word in field_value.split("_") if word)
                matches = sum(
                    1
                    for keyword in keywords
                    if any(keyword in fw for fw in field_words)
                )
                keyword_matches = max(keyword_matches, matches)

        # Calculate keyword score (proportion of matched keywords)
        keyword_score = keyword_matches / total_keywords if total_keywords > 0 else 0.0

        # Adjust weight for short identifier-like terms
        effective_keyword_weight = keyword_weight
        if len(keywords) == 1 and "_" in search_term_lower:
            # Increase fuzzy weight for single-term identifiers
            effective_keyword_weight = min(keyword_weight, 0.3)

        # Combine fuzzy and keyword scores
        combined_score = (
            1 - effective_keyword_weight
        ) * max_fuzzy_similarity + effective_keyword_weight * keyword_score

        # Apply threshold based on combined score or high fuzzy similarity
        if combined_score >= fuzzy_threshold or max_fuzzy_similarity >= 0.8:
            results.append(
                SearchResult(
                    item=item,
                    similarity_score=max_fuzzy_similarity,
                    keyword_score=keyword_score,
                    combined_score=combined_score,
                    match_type=best_match_type
                    if best_match_type != "none"
                    else "keyword",
                )
            )

    # Sort by combined score (descending), but prioritize high fuzzy similarity
    results.sort(key=lambda x: (x.combined_score, x.similarity_score), reverse=True)
    return results


# APIOS ERP Tools
def check_inventory(item_id: str):
    """
    Check stock levels for a specific item

    Args:
        item_id: Item identifier (supports fuzzy matching)

    Returns:
        Dictionary with inventory information
    """
    try:
        # First try exact match
        for item in DUMMY_DATABASE["inventory"]:
            if item["item_id"].lower() == item_id.lower():
                return {
                    "status": "success",
                    "match_type": "exact",
                    "data": item,
                    "stock_status": "low"
                    if item["current_stock"] < item["reorder_point"]
                    else "sufficient",
                    "reorder_needed": item["current_stock"] < item["reorder_point"],
                }

        # Fuzzy search if no exact match
        search_fields = ["item_id", "name"]
        results = fuzzy_search(item_id, DUMMY_DATABASE["inventory"], search_fields)

        if results:
            best_match = results[0]
            return {
                "status": "success",
                "match_type": best_match.match_type,
                "similarity_score": best_match.similarity_score,
                "data": best_match.item,
                "stock_status": "low"
                if best_match.item["current_stock"] < best_match.item["reorder_point"]
                else "sufficient",
                "reorder_needed": best_match.item["current_stock"]
                < best_match.item["reorder_point"],
                "message": f"No exact match found for '{item_id}'. Best match: {best_match.item['name']}",
            }

        return {
            "status": "not_found",
            "message": f"No inventory item found matching '{item_id}'",
        }

    except Exception as e:
        return {"status": "error", "message": str(e)}


def get_customer_products(customer_name: str) :
    """
    Get all matching customers' typical products

    Args:
        customer_name: Customer name (supports fuzzy matching)

    Returns:
        Dictionary with all matching customers and their typical products
    """
    try:
        # Search for customers
        search_fields = ["name", "id"]
        results = fuzzy_search(
            customer_name, DUMMY_DATABASE["customers"], search_fields
        )

        if not results:
            return {
                "status": "not_found",
                "message": f"No customer found matching '{customer_name}'",
            }

        # Process all matching customers
        matches = []
        for result in results:
            customer = result.item
            # Get product details for typical products
            product_details = []
            for product_id in customer.get("typical_products", []):
                inventory_info = check_inventory(product_id)
                if inventory_info["status"] == "success":
                    product_details.append(inventory_info["data"])

            matches.append(
                {
                    "match_type": result.match_type,
                    "similarity_score": result.similarity_score,
                    "keyword_score": result.keyword_score,
                    "combined_score": result.combined_score,
                    "customer": customer,
                    "typical_products": product_details,
                }
            )

        return {
            "status": "success",
            "matches": matches,
            "message": f"Found {len(matches)} customers matching '{customer_name}'",
        }

    except Exception as e:
        return {"status": "error", "message": str(e)}


from typing import Dict, Any


def find_customers(customer_name: str):
    """
    Find customers with exact or similar names to the provided name.

    Args:
        customer_name: Customer name to search for (supports fuzzy and keyword matching)

    Returns:
        Dictionary containing all matching customers and their match details
    """
    try:
        # Search for customers using fuzzy and keyword matching
        search_fields = ["name", "id"]
        results = fuzzy_search(
            customer_name, DUMMY_DATABASE["customers"], search_fields
        )

        if not results:
            return {
                "status": "not_found",
                "message": f"No customers found matching '{customer_name}'",
            }

        # Process all matching customers
        matches = [
            {
                "match_type": result.match_type,
                "similarity_score": result.similarity_score,
                "keyword_score": result.keyword_score,
                "combined_score": result.combined_score,
                "customer": result.item,
            }
            for result in results
        ]

        return {
            "status": "success",
            "matches": matches,
            "message": f"Found {len(matches)} customers matching '{customer_name}'",
        }

    except Exception as e:
        return {"status": "error", "message": str(e)}


def check_raw_materials(material_id: str, qty_needed: float):
    """
    Check raw material availability

    Args:
        material_id: Material identifier (supports fuzzy matching)
        qty_needed: Quantity needed

    Returns:
        Dictionary with material availability information
    """
    try:
        # Search for material
        search_fields = ["material_id", "name"]
        results = fuzzy_search(
            material_id, DUMMY_DATABASE["raw_materials"], search_fields
        )

        if not results:
            return {
                "status": "not_found",
                "message": f"No raw material found matching '{material_id}'",
            }

        material = results[0].item
        current_stock = material["current_stock"]

        return {
            "status": "success",
            "match_type": results[0].match_type,
            "similarity_score": results[0].similarity_score,
            "material": material,
            "qty_needed": qty_needed,
            "qty_available": current_stock,
            "sufficient": current_stock >= qty_needed,
            "shortage": max(0, qty_needed - current_stock),
            "cost_estimate": qty_needed * material["cost_per_unit"],
        }

    except Exception as e:
        return {"status": "error", "message": str(e)}


def get_machine_schedule(machine_id: str) :
    """
    Get machine production schedule

    Args:
        machine_id: Machine identifier (supports fuzzy matching)

    Returns:
        Dictionary with machine schedule information
    """
    try:
        # Search for machine
        search_fields = ["machine_id", "name"]
        results = fuzzy_search(machine_id, DUMMY_DATABASE["machines"], search_fields)

        if not results:
            return {
                "status": "not_found",
                "message": f"No machine found matching '{machine_id}'",
            }

        machine = results[0].item

        # Calculate next available slot
        current_time = datetime.datetime.fromisoformat("2025-08-11T15:00:00Z")
        next_free = datetime.datetime.fromisoformat(machine["next_free_slot"])
        days_until_free = (next_free - current_time).days

        return {
            "status": "success",
            "match_type": results[0].match_type,
            "similarity_score": results[0].similarity_score,
            "machine": machine,
            "current_schedule": machine["current_schedule"],
            "next_free_slot": machine["next_free_slot"],
            "days_until_free": days_until_free,
            "is_available_now": days_until_free <= 0,
        }

    except Exception as e:
        return {"status": "error", "message": str(e)}


def get_bom_data(item_id: str):
    """
    Get bill of materials data

    Args:
        item_id: Item identifier (supports fuzzy matching)

    Returns:
        Dictionary with BOM information
    """
    try:
        # Search for BOM
        search_fields = ["item_id"]
        results = fuzzy_search(
            item_id, DUMMY_DATABASE["bill_of_materials"], search_fields
        )

        if not results:
            return {
                "status": "not_found",
                "message": f"No BOM found for item '{item_id}'",
            }

        bom = results[0].item

        # Calculate material costs
        total_material_cost = 0
        material_details = []

        for material in bom["materials"]:
            mat_id = material["material_id"]
            quantity = material["quantity_per_unit"]

            # Get current market price
            market_price_info = get_current_market_price(mat_id)
            if market_price_info["status"] == "success":
                unit_cost = market_price_info["price_data"]["current_price"]
                material_cost = quantity * unit_cost
                total_material_cost += material_cost

                material_details.append(
                    {
                        "material_id": mat_id,
                        "quantity_per_unit": quantity,
                        "unit_cost": unit_cost,
                        "total_cost": material_cost,
                    }
                )

        return {
            "status": "success",
            "match_type": results[0].match_type,
            "bom": bom,
            "material_details": material_details,
            "total_material_cost_per_unit": total_material_cost,
            "production_time_minutes": bom["production_time_minutes"],
            "machine_required": bom["machine_required"],
        }

    except Exception as e:
        return {"status": "error", "message": str(e)}


def get_current_market_price(material_id: str):
    """
    Get current market price for materials

    Args:
        material_id: Material identifier (supports fuzzy matching)

    Returns:
        Dictionary with market price information
    """
    try:
        # Search for market price
        search_fields = ["material_id"]
        results = fuzzy_search(
            material_id, DUMMY_DATABASE["market_prices"], search_fields
        )

        if not results:
            return {
                "status": "not_found",
                "message": f"No market price found for material '{material_id}'",
            }

        price_data = results[0].item

        return {
            "status": "success",
            "match_type": results[0].match_type,
            "similarity_score": results[0].similarity_score,
            "price_data": price_data,
            "volatility_warning": price_data["volatility"] == "high",
            "trend": price_data["trend"],
        }

    except Exception as e:
        return {"status": "error", "message": str(e)}


def get_hourly_rates(role: str = None):
    """
    Get labor/machine hourly rates

    Args:
        role: Specific role to get rates for (optional)

    Returns:
        Dictionary with rate information
    """
    try:
        if role:
            # Search for specific role
            search_fields = ["role"]
            results = fuzzy_search(role, DUMMY_DATABASE["labor_rates"], search_fields)

            if results:
                rate_data = results[0].item
                effective_rate = rate_data["hourly_rate"] * rate_data["overhead_factor"]

                return {
                    "status": "success",
                    "match_type": results[0].match_type,
                    "role": rate_data["role"],
                    "base_hourly_rate": rate_data["hourly_rate"],
                    "overhead_factor": rate_data["overhead_factor"],
                    "effective_hourly_rate": effective_rate,
                }
            else:
                return {
                    "status": "not_found",
                    "message": f"No rate found for role '{role}'",
                }
        else:
            # Return all rates
            all_rates = []
            for rate_data in DUMMY_DATABASE["labor_rates"]:
                effective_rate = rate_data["hourly_rate"] * rate_data["overhead_factor"]
                all_rates.append(
                    {
                        "role": rate_data["role"],
                        "base_hourly_rate": rate_data["hourly_rate"],
                        "overhead_factor": rate_data["overhead_factor"],
                        "effective_hourly_rate": effective_rate,
                    }
                )

            return {"status": "success", "all_rates": all_rates}

    except Exception as e:
        return {"status": "error", "message": str(e)}


def generate_pdf_quote(quote_data:Dict) :
    """
    Generate PDF quote (simulated)

    Args:
        quote_data: Dictionary containing quote information

    Returns:
        Dictionary with quote generation result
    """
    try:
        template = DUMMY_DATABASE["quote_templates"][0]

        # Calculate quote details
        total_price = quote_data.get("total_price", 0)
        margin = DUMMY_DATABASE["system_settings"]["default_margin_percent"]

        # Generate quote ID
        quote_id = f"QUO_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}"

        # Simulate PDF generation
        quote_info = {
            "quote_id": quote_id,
            "customer": quote_data.get("customer_name", "Unknown"),
            "total_price": total_price,
            "margin_percent": margin,
            "validity_hours": template["validity_days"] * 24,
            "company_header": template["company_header"],
            "terms": template["terms"],
            "generated_at": datetime.datetime.now().isoformat(),
            "pdf_path": f"/quotes/{quote_id}.pdf",
            "status": "generated",
        }

        return {
            "status": "success",
            "quote_info": quote_info,
            "message": f"Quote {quote_id} generated successfully",
        }

    except Exception as e:
        return {"status": "error", "message": str(e)}


def get_machine_energy_consumption(time_range: str = "15:00-18:00") :
    """
    Get machine energy consumption data

    Args:
        time_range: Time range to analyze (default: peak hours)

    Returns:
        Dictionary with energy consumption information
    """
    try:
        # Filter data for the specified time range
        relevant_data = []
        total_consumption = 0
        total_cost = 0

        for record in DUMMY_DATABASE["energy_consumption_data"]:
            if time_range in record["hour"] or time_range == "all":
                relevant_data.append(record)
                total_consumption += record["consumption_kwh"]
                total_cost += record["consumption_kwh"] * record["cost_per_kwh"]

        # Get production schedule info
        schedule_info = DUMMY_DATABASE["production_schedules"]

        return {
            "status": "success",
            "time_range": time_range,
            "consumption_data": relevant_data,
            "total_consumption_kwh": total_consumption,
            "total_cost_eur": total_cost,
            "current_target": schedule_info.get("target_energy_15_18", 0),
            "target_reduction_percent": schedule_info.get(
                "target_reduction_percent", 15
            ),
            "exceeds_target": total_consumption
            > schedule_info.get("target_energy_15_18", 0),
            "reduction_needed": max(
                0, total_consumption - schedule_info.get("target_energy_15_18", 0)
            ),
        }

    except Exception as e:
        return {"status": "error", "message": str(e)}


def apply_production_schedule(schedule_data:Dict) :
    """
    Apply/update production schedule

    Args:
        schedule_data: Dictionary containing new schedule information

    Returns:
        Dictionary with schedule update result
    """
    try:
        schedule_id = schedule_data.get("schedule_id")

        # Find matching alternative schedule
        alternative_schedules = DUMMY_DATABASE["production_schedules"][
            "alternative_schedules"
        ]
        selected_schedule = None

        for alt_schedule in alternative_schedules:
            if alt_schedule["schedule_id"] == schedule_id:
                selected_schedule = alt_schedule
                break

        if not selected_schedule:
            return {
                "status": "not_found",
                "message": f"No schedule found with ID '{schedule_id}'",
            }

        # Simulate schedule application
        return {
            "status": "success",
            "applied_schedule": selected_schedule,
            "energy_reduction_achieved": DUMMY_DATABASE["production_schedules"][
                "current_total_energy_15_18"
            ]
            - selected_schedule["energy_15_18"],
            "total_delay_minutes": selected_schedule["total_delay_minutes"],
            "feasibility": selected_schedule["feasibility"],
            "message": f"Schedule '{schedule_id}' applied successfully",
        }

    except Exception as e:
        return {"status": "error", "message": str(e)}


def get_service_request(request_id: str) :
    """
    Get service request details

    Args:
        request_id: Service request identifier (supports fuzzy matching)

    Returns:
        Dictionary with service request information
    """
    try:
        # Search for service request
        search_fields = ["request_id", "customer_name"]
        results = fuzzy_search(
            request_id, DUMMY_DATABASE["service_requests"], search_fields
        )

        if not results:
            return {
                "status": "not_found",
                "message": f"No service request found matching '{request_id}'",
            }

        service_request = results[0].item

        # Calculate time remaining for SLA
        current_time = datetime.datetime.fromisoformat(
            DUMMY_DATABASE["system_settings"]["current_datetime"]
        )
        sla_deadline = datetime.datetime.fromisoformat(service_request["sla_deadline"])
        time_remaining = (sla_deadline - current_time).total_seconds() / 3600  # hours

        return {
            "status": "success",
            "match_type": results[0].match_type,
            "service_request": service_request,
            "time_remaining_hours": max(0, time_remaining),
            "sla_critical": time_remaining < 1,
            "sla_breached": time_remaining < 0,
        }

    except Exception as e:
        return {"status": "error", "message": str(e)}


def get_certified_technicians(cert_type: str) :
    """
    Find technicians with specific certifications

    Args:
        cert_type: Certification type required (supports fuzzy matching)

    Returns:
        Dictionary with qualified technicians
    """
    try:
        qualified_technicians = []

        for tech in DUMMY_DATABASE["technicians"]:
            # Check if technician has the required certification
            for cert in tech["certifications"]:
                if (
                    cert_type.upper() in cert.upper()
                    or cert.upper() in cert_type.upper()
                ):
                    qualified_technicians.append(
                        {
                            "technician": tech,
                            "matching_certification": cert,
                            "is_available": tech["status"] == "available",
                        }
                    )
                    break

        # Sort by availability and travel time
        qualified_technicians.sort(
            key=lambda x: (
                0 if x["is_available"] else 1,  # Available first
                x["technician"].get(
                    "estimated_travel_time_to_toelke", 999
                ),  # Then by travel time
            )
        )

        return {
            "status": "success",
            "cert_type": cert_type,
            "qualified_technicians": qualified_technicians,
            "available_count": sum(
                1 for t in qualified_technicians if t["is_available"]
            ),
            "total_count": len(qualified_technicians),
        }

    except Exception as e:
        return {"status": "error", "message": str(e)}


def assign_technician_job(assignment:Dict) :
    """
    Assign a job to a technician

    Args:
        assignment: Dictionary containing assignment details

    Returns:
        Dictionary with assignment result
    """
    try:
        tech_id = assignment.get("technician_id")
        service_request_id = assignment.get("service_request_id")

        # Find technician
        technician = None
        for tech in DUMMY_DATABASE["technicians"]:
            if tech["technician_id"] == tech_id:
                technician = tech
                break

        if not technician:
            return {
                "status": "not_found",
                "message": f"No technician found with ID '{tech_id}'",
            }

        # Get service request
        service_info = get_service_request(service_request_id)
        if service_info["status"] != "success":
            return service_info

        # Simulate assignment
        assignment_id = f"ASSIGN_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}"

        return {
            "status": "success",
            "assignment_id": assignment_id,
            "technician": technician,
            "service_request": service_info["service_request"],
            "estimated_arrival": datetime.datetime.now()
            + datetime.timedelta(
                minutes=technician.get("estimated_travel_time_to_toelke", 60)
            ),
            "message": f"Technician {technician['name']} assigned to service request {service_request_id}",
        }

    except Exception as e:
        return {"status": "error", "message": str(e)}


def notify_customer(customer_id: str, message: str):
    """
    Send notification to customer

    Args:
        customer_id: Customer identifier (supports fuzzy matching)
        message: Notification message

    Returns:
        Dictionary with notification result
    """
    try:
        # Find customer
        search_fields = ["id", "name"]
        results = fuzzy_search(customer_id, DUMMY_DATABASE["customers"], search_fields)

        if not results:
            return {
                "status": "not_found",
                "message": f"No customer found matching '{customer_id}'",
            }

        customer = results[0].item

        # Simulate notification
        notification_id = f"NOTIFY_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}"

        return {
            "status": "success",
            "notification_id": notification_id,
            "customer": customer,
            "message_sent": message,
            "delivery_method": "email",
            "recipient": customer.get("contact_email", "No email on file"),
            "sent_at": datetime.datetime.now().isoformat(),
        }

    except Exception as e:
        return {"status": "error", "message": str(e)}


def get_human_in_the_loop(query: str) -> str:
    """
    Asks a question in the standard output and waits for the user to provide input.
    Use this tool to get additonal info from the user.
    Args:
        query: The question to display to the user.

    Returns:
        The user's raw string input from the standard input.
    """
    # The built-in input() function prints the query to the console,
    # waits for the user to type their response and press Enter,
    # and then returns the typed text as a string.
    response = input(query)
    return response




def calculate_production_feasibility(
    customer_name: str, product_id: str, quantity: int, urgency: str = "normal"
):
    """
    Comprehensive feasibility check for production orders

    Args:
        customer_name: Customer name
        product_id: Product identifier
        quantity: Quantity requested
        urgency: Order urgency level

    Returns:
        Comprehensive feasibility analysis
    """
    try:
        analysis = {
            "customer_name": customer_name,
            "product_id": product_id,
            "quantity": quantity,
            "urgency": urgency,
            "feasibility_score": 0,
            "bottlenecks": [],
            "recommendations": [],
        }

        # 1. Check inventory
        inventory_check = check_inventory(product_id)
        if inventory_check["status"] == "success":
            current_stock = inventory_check["data"]["current_stock"]
            shortfall = max(0, quantity - current_stock)

            analysis["inventory"] = {
                "current_stock": current_stock,
                "requested": quantity,
                "shortfall": shortfall,
                "can_fulfill_from_stock": shortfall == 0,
            }

            if shortfall == 0:
                analysis["feasibility_score"] += 30
            else:
                analysis["bottlenecks"].append(
                    f"Inventory shortfall: {shortfall} units"
                )

        # 2. Check BOM and materials
        bom_check = get_bom_data(product_id)
        if bom_check["status"] == "success":
            bom_data = bom_check["bom"]
            material_feasible = True

            for material in bom_data["materials"]:
                needed_qty = material["quantity_per_unit"] * (
                    quantity - analysis.get("inventory", {}).get("current_stock", 0)
                )
                material_check = check_raw_materials(
                    material["material_id"], needed_qty
                )

                if (
                    material_check["status"] == "success"
                    and not material_check["sufficient"]
                ):
                    material_feasible = False
                    analysis["bottlenecks"].append(
                        f"Material shortage: {material['material_id']}"
                    )

            if material_feasible:
                analysis["feasibility_score"] += 25

            analysis["materials"] = {
                "feasible": material_feasible,
                "production_time_per_unit": bom_data["production_time_minutes"],
                "machine_required": bom_data["machine_required"],
            }

        # 3. Check machine availability
        if "materials" in analysis:
            machine_check = get_machine_schedule(
                analysis["materials"]["machine_required"]
            )
            if machine_check["status"] == "success":
                days_until_free = machine_check["days_until_free"]

                analysis["production"] = {
                    "machine_id": analysis["materials"]["machine_required"],
                    "days_until_available": days_until_free,
                    "total_production_time_hours": (
                        analysis["materials"]["production_time_per_unit"] * quantity
                    )
                    / 60,
                    "can_start_immediately": days_until_free <= 0,
                }

                if days_until_free <= 1:
                    analysis["feasibility_score"] += 25
                elif days_until_free <= 7:
                    analysis["feasibility_score"] += 15
                else:
                    analysis["bottlenecks"].append(
                        f"Machine not available for {days_until_free} days"
                    )

        # 4. Generate recommendations
        if analysis["feasibility_score"] >= 60:
            analysis["overall_feasibility"] = "high"
            analysis["recommendations"].append("Order can be fulfilled efficiently")
        elif analysis["feasibility_score"] >= 30:
            analysis["overall_feasibility"] = "medium"
            analysis["recommendations"].append("Order feasible with some constraints")
            if urgency == "urgent":
                analysis["recommendations"].append(
                    "Consider expediting machine schedule"
                )
        else:
            analysis["overall_feasibility"] = "low"
            analysis["recommendations"].append(
                "Significant constraints - consider alternative solutions"
            )

        # 5. Cost estimation
        if bom_check["status"] == "success":
            material_cost = bom_check["total_material_cost_per_unit"] * quantity

            # Get machine rates
            machine_info = get_machine_schedule(
                analysis["materials"]["machine_required"]
            )
            if machine_info["status"] == "success":
                machine_rate = machine_info["machine"]["hourly_rate"]
                production_hours = (
                    analysis["materials"]["production_time_per_unit"] * quantity
                ) / 60
                machine_cost = machine_rate * production_hours

                total_cost = material_cost + machine_cost
                margin = (
                    DUMMY_DATABASE["system_settings"]["default_margin_percent"] / 100
                )
                selling_price = total_cost * (1 + margin)

                analysis["cost_estimate"] = {
                    "material_cost": material_cost,
                    "machine_cost": machine_cost,
                    "total_cost": total_cost,
                    "margin_percent": margin * 100,
                    "selling_price": selling_price,
                }

        return {"status": "success", "analysis": analysis}

    except Exception as e:
        return {"status": "error", "message": str(e)}


# Example usage and testing functions
def test_tools():
    """Test the APIOS tools with various scenarios"""

    print("=== Testing APIOS ERP Tools ===\n")

    # Test 1: Check inventory with exact match
    print("1. Checking inventory for PART_oto_001:")
    result = check_inventory("PART_AUTO")
    print(result)
    # print(f"   Status: {result['status']}")
    # print(f"   Stock: {result['data']['current_stock'] if result['status'] == 'success' else 'N/A'}")
    # print(f"   Stock Status: {result.get('stock_status', 'N/A')}\n")

    # # Test 2: Check inventory with fuzzy match
    # print("2. Checking inventory for 'automotive component' (fuzzy):")
    # result = check_inventory("automotive component")
    # print(f"   Status: {result['status']}")
    # print(f"   Match Type: {result.get('match_type', 'N/A')}")
    # print(f"   Found: {result['data']['name'] if result['status'] == 'success' else 'N/A'}\n")

    # Test 3: Get customer products
    print("3. Getting products for 'Schlüter':")
    result = get_customer_products("Schlüter")
    print(result)

    result = find_customers("Schlüter")
    print("Result from find_customers('Schlüter'):")
    print(result)
    # print(f"   Status: {result['status']}")
    # print(f"   Customer: {result['customer']['name'] if result['status'] == 'success' else 'N/A'}")
    # print(f"   Products: {len(result.get('typical_products', []))}\n")

    # # Test 4: Comprehensive feasibility analysis
    # print("4. Comprehensive feasibility check for Schlüter Automodelle order:")
    # result = calculate_production_feasibility("Schlüter Automodelle", "PART_AUTO_001", 500, "urgent")
    # if result['status'] == 'success':
    #     analysis = result['analysis']
    #     print(f"   Feasibility Score: {analysis['feasibility_score']}/80")
    #     print(f"   Overall Feasibility: {analysis['overall_feasibility']}")
    #     print(f"   Inventory Shortfall: {analysis.get('inventory', {}).get('shortfall', 'N/A')}")
    #     print(f"   Bottlenecks: {', '.join(analysis['bottlenecks'])}")
    #     print(f"   Recommendations: {'; '.join(analysis['recommendations'])}")
    #     if 'cost_estimate' in analysis:
    #         print(f"   Estimated Price: €{analysis['cost_estimate']['selling_price']:.2f}")
    # print()

    # # Test 5: Find technicians for emergency service
    # print("5. Finding technicians for TOELKE_CERT:")
    # result = get_certified_technicians("TOELKE_CERT")
    # print(f"   Status: {result['status']}")
    # print(f"   Available Technicians: {result.get('available_count', 0)}/{result.get('total_count', 0)}")
    # if result['status'] == 'success' and result['qualified_technicians']:
    #     best_tech = result['qualified_technicians'][0]
    #     print(f"   Best Option: {best_tech['technician']['name']} (Travel: {best_tech['technician'].get('estimated_travel_time_to_toelke', 'N/A')} min)")


if __name__ == "__main__":
    test_tools()
