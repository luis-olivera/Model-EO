# Land Cover class codes (example for ESA CCI HRLC)
dictLC = {
    '0':  ['NoData','No data'],
    '10': ['TrEvBr','Tree cover evergreen broadleaf'],
    '20': ['TrEvNe','Tree cover evergreen needleleaf'],
    '30': ['TrDeBr','Tree cover deciduous broadleaf'],
    '40': ['TrDeNe','Tree cover deciduous needleleaf'],
    '50': ['ShEv','Shrub cover evergreen'],
    '60': ['ShDe','Shrub cover deciduous'],
    '70': ['Grass','Grasslands'],
    '80': ['Crop','Croplands'],
    '90': ['Wood_flood','Woody vegetation acquatic or regularly flooded'],
    '100':['Grass_flood','Grassland vegetation acquatic or regularly flooded'],
    '110':['LichMoss','Lichens and mosses'],
    '120':['Bare','Bare areas'],
    '130':['BuiltUp','Built-up'],
    '140':['Water','Open water'],
    '141':['WaterSeason','Open water seasonal'],
    '142':['WaterPerm','Open water permanent'],
    '150':['SnowIce','Permanent snow and/or ice'],
}


# Land Cover class codes for ESA CCI HRLC
LC_CLASSES = {
    0:   {"short": "NoData",      "long": "No data"},
    10:  {"short": "TrEvBr",      "long": "Tree cover evergreen broadleaf"},
    20:  {"short": "TrEvNe",      "long": "Tree cover evergreen needleleaf"},
    30:  {"short": "TrDeBr",      "long": "Tree cover deciduous broadleaf"},
    40:  {"short": "TrDeNe",      "long": "Tree cover deciduous needleleaf"},
    50:  {"short": "ShEv",        "long": "Shrub cover evergreen"},
    60:  {"short": "ShDe",        "long": "Shrub cover deciduous"},
    70:  {"short": "Grass",       "long": "Grasslands"},
    80:  {"short": "Crop",        "long": "Croplands"},
    90:  {"short": "Wood_flood",  "long": "Woody vegetation aquatic or regularly flooded"},
    100: {"short": "Grass_flood", "long": "Grassland vegetation aquatic or regularly flooded"},
    110: {"short": "LichMoss",    "long": "Lichens and mosses"},
    120: {"short": "Bare",        "long": "Bare areas"},
    130: {"short": "BuiltUp",     "long": "Built-up"},
    140: {"short": "Water",       "long": "Open water"},
    141: {"short": "WaterSeason", "long": "Open water seasonal"},
    142: {"short": "WaterPerm",   "long": "Open water permanent"},
    150: {"short": "SnowIce",     "long": "Permanent snow and/or ice"},
}


# Colors (RGB) matching the LC_CLASSES
LC_COLORS = {
    0: (0, 0, 0),
    10: (0, 100/255, 0),
    20: (0, 60/255, 0),
    30: (0, 160/255, 0),
    40: (40/255, 80/255, 0),
    50: (150/255, 100/255, 0),
    60: (170/255, 115/255, 0),
    70: (255/255, 180/255, 50/255),
    80: (255/255, 255/255, 100/255),
    90: (27/255, 203/255, 174/255),
    100: (0, 220/255, 130/255),
    110: (255/255, 220/255, 210/255),
    120: (255/255, 245/255, 215/255),
    130: (195/255, 20/255, 0),
    140: (0, 70/255, 200/255),
    141: (91/255, 149/255, 255/255),
    142: (0, 70/255, 200/255),
    150: (255/255, 255/255, 255/255)
}
