"""Default seeded entries for all 8 Owner-configurable dropdown categories."""

from app.db.models.master_option import MasterCategory

DEFAULT_MASTER_OPTIONS: list[dict[str, object]] = [
    # 1. Contractor Trades
    {
        "category": MasterCategory.CONTRACTOR_TRADE.value,
        "code": "civil_contractor",
        "label": "Civil Contractor",
        "description": "RCC superstructure, brickwork, plaster, and foundation works",
        "sort_order": 10,
    },
    {
        "category": MasterCategory.CONTRACTOR_TRADE.value,
        "code": "electrical_contractor",
        "label": "Electrical Contractor",
        "description": "Conduiting, wiring, DB panels, and fixtures",
        "sort_order": 20,
    },
    {
        "category": MasterCategory.CONTRACTOR_TRADE.value,
        "code": "plumbing_contractor",
        "label": "Plumbing Contractor",
        "description": "CPVC/SWR piping, sanitary lines, and waterproofing",
        "sort_order": 30,
    },
    {
        "category": MasterCategory.CONTRACTOR_TRADE.value,
        "code": "flooring_contractor",
        "label": "Flooring Contractor",
        "description": "Tiling, granite/marble fitting, and stone work",
        "sort_order": 40,
    },
    {
        "category": MasterCategory.CONTRACTOR_TRADE.value,
        "code": "other",
        "label": "Other Trade",
        "description": "Paint, fabrication, lift, glass, or allied site contractors",
        "sort_order": 50,
    },
    # 2. Unit Types
    {
        "category": MasterCategory.UNIT_TYPE.value,
        "code": "1_bhk",
        "label": "1 BHK",
        "description": "1 Bedroom Hall Kitchen apartment",
        "sort_order": 10,
    },
    {
        "category": MasterCategory.UNIT_TYPE.value,
        "code": "2_bhk",
        "label": "2 BHK",
        "description": "2 Bedroom Hall Kitchen apartment",
        "sort_order": 20,
    },
    {
        "category": MasterCategory.UNIT_TYPE.value,
        "code": "3_bhk",
        "label": "3 BHK",
        "description": "3 Bedroom Hall Kitchen apartment",
        "sort_order": 30,
    },
    {
        "category": MasterCategory.UNIT_TYPE.value,
        "code": "4_bhk",
        "label": "4 BHK",
        "description": "4 Bedroom Hall Kitchen apartment",
        "sort_order": 40,
    },
    {
        "category": MasterCategory.UNIT_TYPE.value,
        "code": "5_bhk",
        "label": "5 BHK",
        "description": "5 Bedroom Hall Kitchen apartment / duplex",
        "sort_order": 50,
    },
    {
        "category": MasterCategory.UNIT_TYPE.value,
        "code": "shop",
        "label": "Commercial Shop",
        "description": "Ground-floor retail / commercial shop",
        "sort_order": 60,
    },
    # 3. Unit Facings
    {
        "category": MasterCategory.UNIT_FACING.value,
        "code": "North-East",
        "label": "North-East",
        "sort_order": 10,
    },
    {
        "category": MasterCategory.UNIT_FACING.value,
        "code": "East",
        "label": "East",
        "sort_order": 20,
    },
    {
        "category": MasterCategory.UNIT_FACING.value,
        "code": "North",
        "label": "North",
        "sort_order": 30,
    },
    {
        "category": MasterCategory.UNIT_FACING.value,
        "code": "Park Facing",
        "label": "Park Facing",
        "sort_order": 40,
    },
    {
        "category": MasterCategory.UNIT_FACING.value,
        "code": "Main Road",
        "label": "Main Road",
        "sort_order": 50,
    },
    {
        "category": MasterCategory.UNIT_FACING.value,
        "code": "Corner",
        "label": "Corner",
        "sort_order": 60,
    },
    {
        "category": MasterCategory.UNIT_FACING.value,
        "code": "South-East",
        "label": "South-East",
        "sort_order": 70,
    },
    {
        "category": MasterCategory.UNIT_FACING.value,
        "code": "West",
        "label": "West",
        "sort_order": 80,
    },
    # 4. Payment Modes
    {
        "category": MasterCategory.PAYMENT_MODE.value,
        "code": "neft_rtgs",
        "label": "NEFT / RTGS",
        "sort_order": 10,
    },
    {
        "category": MasterCategory.PAYMENT_MODE.value,
        "code": "cheque",
        "label": "Cheque",
        "sort_order": 20,
    },
    {
        "category": MasterCategory.PAYMENT_MODE.value,
        "code": "upi",
        "label": "UPI",
        "sort_order": 30,
    },
    {
        "category": MasterCategory.PAYMENT_MODE.value,
        "code": "cash",
        "label": "Cash",
        "sort_order": 40,
    },
    # 5. Hold Durations (Hours)
    {
        "category": MasterCategory.HOLD_DURATION.value,
        "code": "24",
        "label": "24 Hours (1 Day)",
        "sort_order": 10,
    },
    {
        "category": MasterCategory.HOLD_DURATION.value,
        "code": "48",
        "label": "48 Hours (2 Days)",
        "sort_order": 20,
    },
    {
        "category": MasterCategory.HOLD_DURATION.value,
        "code": "72",
        "label": "72 Hours (3 Days)",
        "sort_order": 30,
    },
    # 6. GST Slabs (%)
    {
        "category": MasterCategory.GST_SLAB.value,
        "code": "5",
        "label": "5% Flat",
        "description": "Standard residential unit GST",
        "sort_order": 10,
    },
    {
        "category": MasterCategory.GST_SLAB.value,
        "code": "12",
        "label": "12% Shop",
        "description": "Commercial shop / retail GST",
        "sort_order": 20,
    },
    {
        "category": MasterCategory.GST_SLAB.value,
        "code": "0",
        "label": "0% Ready/OC",
        "description": "Completed unit with Occupancy Certificate",
        "sort_order": 30,
    },
    # 7. Material Categories
    {
        "category": MasterCategory.MATERIAL_CATEGORY.value,
        "code": "Cement",
        "label": "Cement",
        "sort_order": 10,
    },
    {
        "category": MasterCategory.MATERIAL_CATEGORY.value,
        "code": "Steel",
        "label": "Steel",
        "sort_order": 20,
    },
    {
        "category": MasterCategory.MATERIAL_CATEGORY.value,
        "code": "Masonry",
        "label": "Masonry",
        "sort_order": 30,
    },
    {
        "category": MasterCategory.MATERIAL_CATEGORY.value,
        "code": "Aggregates",
        "label": "Aggregates",
        "sort_order": 40,
    },
    {
        "category": MasterCategory.MATERIAL_CATEGORY.value,
        "code": "Finishing",
        "label": "Finishing",
        "sort_order": 50,
    },
    {
        "category": MasterCategory.MATERIAL_CATEGORY.value,
        "code": "Plumbing",
        "label": "Plumbing",
        "sort_order": 60,
    },
    {
        "category": MasterCategory.MATERIAL_CATEGORY.value,
        "code": "Electrical",
        "label": "Electrical",
        "sort_order": 70,
    },
    {
        "category": MasterCategory.MATERIAL_CATEGORY.value,
        "code": "General",
        "label": "General",
        "sort_order": 80,
    },
    # 8. Material Units
    {
        "category": MasterCategory.MATERIAL_UNIT.value,
        "code": "bags",
        "label": "Bags (50kg)",
        "sort_order": 10,
    },
    {
        "category": MasterCategory.MATERIAL_UNIT.value,
        "code": "kg",
        "label": "Kilograms (kg)",
        "sort_order": 20,
    },
    {
        "category": MasterCategory.MATERIAL_UNIT.value,
        "code": "tons",
        "label": "Metric Tons (MT)",
        "sort_order": 30,
    },
    {
        "category": MasterCategory.MATERIAL_UNIT.value,
        "code": "nos",
        "label": "Numbers (nos)",
        "sort_order": 40,
    },
    {
        "category": MasterCategory.MATERIAL_UNIT.value,
        "code": "cft",
        "label": "Cubic Feet (cft)",
        "sort_order": 50,
    },
    {
        "category": MasterCategory.MATERIAL_UNIT.value,
        "code": "sqft",
        "label": "Square Feet (sqft)",
        "sort_order": 60,
    },
    {
        "category": MasterCategory.MATERIAL_UNIT.value,
        "code": "sets",
        "label": "Sets",
        "sort_order": 70,
    },
    {
        "category": MasterCategory.MATERIAL_UNIT.value,
        "code": "liters",
        "label": "Liters",
        "sort_order": 80,
    },
]
