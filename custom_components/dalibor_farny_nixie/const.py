"""Constants for the Dalibor Farny Nixie Clock integration."""

DOMAIN = "dalibor_farny_nixie"
MANUFACTURER = "Dalibor Farny"

# Config entry data
CONF_CONNECTION = "connection"
CONNECTION_LOCAL = "local"
CONNECTION_CLOUD = "cloud"
CONF_CLOCK_ID = "clock_id"

# Cloud API Constants
API_URL = "https://api.daliborfarny.com"
CLIENT_ID = "3rdparty"
CLIENT_SECRET = "ws7TQHXp5W6444t4"

# Clock Product IDs
CLOCK_PRODUCTS = {
    "2": "Zen Nixie Clock",
    "6": "Puri Nixie Clock (4-tube)",
    "15": "Puri Nixie Clock (6-tube)",
    "3": "Nixie Machine II",
    "9": "Nixie Machine III",
    "4": "NX.2",
}

# Brightness levels mapping
BRIGHTNESS_MAP = {
    1: 0,      # Off
    6: 51,     # Very Low
    71: 102,   # Low
    126: 153,  # Medium
    201: 204,  # High
    256: 255,  # Full
}

BRIGHTNESS_REVERSE_MAP = {v: k for k, v in BRIGHTNESS_MAP.items()}

# Transition modes
TRANSITION_MODES = {
    1: "Normal",
    2: "Crossfading",
    3: "Slot Machine",
    4: "Slot-Crossfading",
}

# Colon modes
COLON_MODES = {
    1: "Off",
    2: "Solid",
    3: "Fading",
}

# Date display modes
DATE_DISPLAY_MODES = {
    1: "Off",
    2: "Day Only",
    3: "DD.MM.YY",
    4: "MM.DD.YY",
    5: "YY.MM.DD",
}

# System LED modes
SYSTEM_LED_MODES = {
    1: "Always On",
    2: "Off when online",
    3: "Always Off",
}

# DST modes
DST_MODES = {
    1: "Off",
    2: "On",
    3: "Auto",
}

# Cathode cleaning interval (slotmachineperiod)
CATHODE_CLEANING_MODES = {
    1: "Every minute",
    10: "Every 10 minutes",
    30: "Every 30 minutes",
    98: "Night only (03:00)",
    99: "Off",
}

# Time source (timesync)
TIME_SYNC_MODES = {
    1: "Automatic (internet)",
    2: "Manual",
}

# Connectivity mode
CONNECTIVITY_MODES = {
    1: "Online",
    2: "Offline",
}

# Timezone mapping
TIMEZONE_MAP = {
    0: "(UTC-12:00) International Date Line West",
    1: "(UTC-11:00) Coordinated Universal Time -11",
    2: "(UTC-10:00) Hawaii",
    3: "(UTC-09:00) Alaska",
    4: "(UTC-08:00) Pacific Time (US and Canada)",
    5: "(UTC-08:00) Baja California",
    6: "(UTC-07:00) Mountain Time (US and Canada)",
    7: "(UTC-07:00) Chihuahua, La Paz, Mazatlan",
    8: "(UTC-07:00) Arizona",
    9: "(UTC-06:00) Saskatchewan",
    10: "(UTC-06:00) Central America",
    11: "(UTC-06:00) Central Time (US and Canada)",
    12: "(UTC-06:00) Guadalajara, Mexico City, Monterrey",
    13: "(UTC-05:00) Eastern Time (US and Canada)",
    14: "(UTC-05:00) Bogota, Lima, Quito",
    15: "(UTC-05:00) Indiana (East)",
    16: "(UTC-04:30) Caracas",
    17: "(UTC-04:00) Atlantic Time (Canada)",
    18: "(UTC-04:00) Cuiaba",
    19: "(UTC-04:00) Santiago",
    20: "(UTC-04:00) Georgetown, La Paz, Manaus, San Juan",
    21: "(UTC-04:00) Asuncion",
    22: "(UTC-03:30) Newfoundland",
    23: "(UTC-03:00) Brasilia",
    24: "(UTC-03:00) Greenland",
    25: "(UTC-03:00) Montevideo",
    26: "(UTC-03:00) Cayenne, Fortaleza",
    27: "(UTC-03:00) Buenos Aires",
    28: "(UTC-02:00) Mid-Atlantic",
    29: "(UTC-02:00) Coordinated Universal Time -02",
    30: "(UTC-01:00) Azores",
    31: "(UTC-01:00) Cabo Verde Is.",
    32: "(UTC) Dublin, Edinburgh, Lisbon, London",
    33: "(UTC) Monrovia, Reykjavik",
    34: "(UTC) Casablanca",
    35: "(UTC) Coordinated Universal Time",
    36: "(UTC+01:00) Belgrade, Bratislava, Budapest, Ljubljana, Prague",
    37: "(UTC+01:00) Sarajevo, Skopje, Warsaw, Zagreb",
    38: "(UTC+01:00) Brussels, Copenhagen, Madrid, Paris",
    39: "(UTC+01:00) West Central Africa",
    40: "(UTC+01:00) Amsterdam, Berlin, Bern, Rome, Stockholm, Vienna",
    41: "(UTC+01:00) Windhoek",
    42: "(UTC+02:00) Minsk",
    43: "(UTC+02:00) Cairo",
    44: "(UTC+02:00) Helsinki, Kyiv, Riga, Sofia, Tallinn, Vilnius",
    45: "(UTC+02:00) Athens, Bucharest",
    46: "(UTC+02:00) Jerusalem",
    47: "(UTC+02:00) Amman",
    48: "(UTC+02:00) Beirut",
    49: "(UTC+02:00) Harare, Pretoria",
    50: "(UTC+02:00) Damascus",
    51: "(UTC+02:00) Istanbul",
    52: "(UTC+03:00) Kuwait, Riyadh",
    53: "(UTC+03:00) Baghdad",
    54: "(UTC+03:00) Nairobi",
    55: "(UTC+03:00) Kaliningrad",
    56: "(UTC+03:00) Moscow, St. Petersburg, Volgograd",
    57: "(UTC+03:30) Tehran",
    58: "(UTC+04:00) Abu Dhabi, Muscat",
    59: "(UTC+04:00) Baku",
    60: "(UTC+04:00) Yerevan",
    61: "(UTC+04:00) Tbilisi",
    62: "(UTC+04:00) Port Louis",
    63: "(UTC+04:30) Kabul",
    64: "(UTC+05:00) Tashkent",
    65: "(UTC+05:00) Islamabad, Karachi",
    66: "(UTC+05:30) Chennai, Kolkata, Mumbai, New Delhi",
    67: "(UTC+05:30) Sri Jayawardenepura",
    68: "(UTC+05:45) Kathmandu",
    69: "(UTC+06:00) Ekaterinburg",
    70: "(UTC+06:00) Astana",
    71: "(UTC+06:00) Dhaka",
    72: "(UTC+06:30) Yangon (Rangoon)",
    73: "(UTC+07:00) Novosibirsk",
    74: "(UTC+07:00) Bangkok, Hanoi, Jakarta",
    75: "(UTC+08:00) Krasnoyarsk",
    76: "(UTC+08:00) Beijing, Chongqing, Hong Kong, Urumqi",
    77: "(UTC+08:00) Kuala Lumpur, Singapore",
    78: "(UTC+08:00) Taipei",
    79: "(UTC+08:00) Perth",
    80: "(UTC+08:00) Ulaanbaatar",
    81: "(UTC+09:00) Irkutsk",
    82: "(UTC+09:00) Seoul",
    83: "(UTC+09:00) Osaka, Sapporo, Tokyo",
    84: "(UTC+09:30) Darwin",
    85: "(UTC+09:30) Adelaide",
    86: "(UTC+10:00) Yakutsk",
    87: "(UTC+10:00) Canberra, Melbourne, Sydney",
    88: "(UTC+10:00) Brisbane",
    89: "(UTC+10:00) Hobart",
    90: "(UTC+10:00) Guam, Port Moresby",
    91: "(UTC+11:00) Vladivostok",
    92: "(UTC+11:00) Solomon Is., New Caledonia",
    93: "(UTC+12:00) Magadan",
    94: "(UTC+12:00) Fiji",
    95: "(UTC+12:00) Auckland, Wellington",
    96: "(UTC+12:00) Coordinated Universal Time +12",
    97: "(UTC+13:00) Nuku'alofa",
    98: "(UTC-11:00) Samoa",
}
