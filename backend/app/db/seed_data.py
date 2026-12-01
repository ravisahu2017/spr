"""Canonical Ghaziabad projects and master catalog fixtures for Sprint 1 seeding."""

from datetime import date

from app.db.models.project import ProjectStatus

SAMPLE_GHAZIABAD_PROJECTS = [
    {
        "name": "SPR Imperial Heights",
        "code": "SPR-IH",
        "plot_address": "Plot B-14, Shakti Khand II, Indirapuram, Ghaziabad, UP 201014",
        "total_plot_area_sqft": 18500.0,
        "total_floors": 5,
        "start_date": date(2026, 2, 15),
        "target_completion_date": date(2027, 9, 30),
        "status": ProjectStatus.UNDER_CONSTRUCTION,
        "description": "3 & 4 BHK premium apartments with stilt parking and ground-floor retail shops.",
        "include_stilt_basement": True,
        "include_ground_shops": True,
        "default_units_per_floor": 4,
    },
    {
        "name": "SPR Commercial Square",
        "code": "SPR-CS",
        "plot_address": "Plot C-08, Sector 15, Vasundhara, Ghaziabad, UP 201012",
        "total_plot_area_sqft": 12000.0,
        "total_floors": 4,
        "start_date": date(2026, 5, 1),
        "target_completion_date": date(2027, 11, 30),
        "status": ProjectStatus.UNDER_CONSTRUCTION,
        "description": "High-street ground-floor commercial shops with 1 & 2 BHK studio/office floors above.",
        "include_stilt_basement": True,
        "include_ground_shops": True,
        "default_units_per_floor": 6,
    },
    {
        "name": "SPR Green Residency",
        "code": "SPR-GR",
        "plot_address": "Plot A-22, Raj Nagar Extension, NH-58 Bypass, Ghaziabad, UP 201017",
        "total_plot_area_sqft": 24000.0,
        "total_floors": 6,
        "start_date": date(2026, 12, 1),
        "target_completion_date": date(2028, 6, 30),
        "status": ProjectStatus.PLANNING,
        "description": "Spacious 2, 3 & 5 BHK family residences with dual basement parking.",
        "include_stilt_basement": True,
        "include_ground_shops": True,
        "default_units_per_floor": 4,
    },
    {
        "name": "SPR Sapphire Floors",
        "code": "SPR-SF",
        "plot_address": "Plot D-04, Sector 4, Vaishali, Ghaziabad, UP 201010",
        "total_plot_area_sqft": 9600.0,
        "total_floors": 4,
        "start_date": date(2025, 1, 10),
        "target_completion_date": date(2026, 10, 15),
        "status": ProjectStatus.COMPLETED,
        "description": "Ready-to-move boutique 3 BHK builder floors with stilt parking.",
        "include_stilt_basement": True,
        "include_ground_shops": False,
        "default_units_per_floor": 2,
    },
]

STANDARD_CONSTRUCTION_STAGES = [
    {"name": "Excavation", "scope": "project", "sequence_order": 1},
    {"name": "Foundation / Footing", "scope": "project", "sequence_order": 2},
    {"name": "Plinth Beam", "scope": "project", "sequence_order": 3},
    {"name": "Column & Beam Casting", "scope": "floor", "sequence_order": 4},
    {"name": "Slab Casting", "scope": "floor", "sequence_order": 5},
    {"name": "Brickwork", "scope": "floor", "sequence_order": 6},
    {"name": "Plastering", "scope": "floor", "sequence_order": 7},
    {"name": "Concealed Electrical & Plumbing", "scope": "floor", "sequence_order": 8},
    {"name": "Flooring / Tiling", "scope": "floor", "sequence_order": 9},
    {"name": "Door / Window Frames", "scope": "floor", "sequence_order": 10},
    {"name": "Putty & Primer", "scope": "floor", "sequence_order": 11},
    {"name": "Terrace Waterproofing", "scope": "project", "sequence_order": 12},
    {"name": "Lift Installation", "scope": "project", "sequence_order": 13},
    {"name": "Exterior Paint", "scope": "project", "sequence_order": 14},
    {"name": "Handover", "scope": "project", "sequence_order": 15},
]

STANDARD_MATERIALS_CATALOG = [
    {"code": "MAT-CEM-PPC", "name": "Cement (PPC 50kg Bag)", "category": "Cement", "unit": "bags", "reorder_level": 150},
    {"code": "MAT-TMT-08", "name": "TMT Steel Bar 8mm", "category": "Steel", "unit": "kg", "reorder_level": 1500},
    {"code": "MAT-TMT-10", "name": "TMT Steel Bar 10mm", "category": "Steel", "unit": "kg", "reorder_level": 2000},
    {"code": "MAT-TMT-12", "name": "TMT Steel Bar 12mm", "category": "Steel", "unit": "kg", "reorder_level": 2500},
    {"code": "MAT-TMT-16", "name": "TMT Steel Bar 16mm", "category": "Steel", "unit": "kg", "reorder_level": 2500},
    {"code": "MAT-BRK-AAC", "name": "AAC Blocks (600x200x100mm)", "category": "Masonry", "unit": "nos", "reorder_level": 2000},
    {"code": "MAT-SND-RVR", "name": "Yamuna / River Sand", "category": "Aggregates", "unit": "cft", "reorder_level": 800},
    {"code": "MAT-AGG-20", "name": "Coarse Aggregate 20mm", "category": "Aggregates", "unit": "cft", "reorder_level": 800},
    {"code": "MAT-TIL-VIT", "name": "Vitrified Floor Tiles", "category": "Finishing", "unit": "sqft", "reorder_level": 1000},
    {"code": "MAT-SAN-SET", "name": "Sanitaryware Bathroom Set", "category": "Plumbing", "unit": "sets", "reorder_level": 10},
    {"code": "MAT-PNT-EXT", "name": "Exterior Weatherproof Paint", "category": "Finishing", "unit": "liters", "reorder_level": 200},
    {"code": "MAT-ELC-WIR", "name": "FR Copper Electrical Wire Coils", "category": "Electrical", "unit": "coils", "reorder_level": 30},
]

SAMPLE_VENDORS_CONTRACTORS = [
    {"name": "Shree Balaji Civil Works", "trade": "civil", "city": "Ghaziabad"},
    {"name": "Noida-GZB Steel & Cement Traders", "trade": "supplier", "city": "Ghaziabad"},
    {"name": "Verma Electrical & Plumbing Co.", "trade": "electrical_plumbing", "city": "Ghaziabad"},
    {"name": "Apex Flooring & Stone Finishers", "trade": "flooring", "city": "Noida"},
]
