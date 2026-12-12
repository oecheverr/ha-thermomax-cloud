"""Constants for the Thermomax Cloud integration."""

DOMAIN = "thermomax_cloud"

# Cloud used by the official Thermomax app (com.dotels.overseas.smart).
BASE_URL = "https://www.thermomax-hp.com"
API = "/api/tecovie-smart-app/app/user"
APP_ID = "1100"
# RSA public key the app uses to encrypt "account##password" before login.
PUB_KEY = (
    "MIGfMA0GCSqGSIb3DQEBAQUAA4GNADCBiQKBgQCxEaKSL9hjA1Rqw9P0/ennOpneEFcQcNTrP5K5xDDsIcML9ajQu6xbizDvoO+Eld/eU0UebwnM+myicgIVpd50v20LBhHcAnZRGZwSX53U6d3U1bN/LFtwI7Fdr4XgyPdiNszzdypS9xGyKrfl/YLTF+JxaN3afQl1T/+rtjBmeQIDAQAB"
)

CONF_ENC_PASSWORD = "enc_password"
CONF_DEVICE_ID = "device_id"
CONF_HOUSE_ID = "house_id"
CONF_DEVICE_KEY = "device_key"

# Data points of the heat pump:
#   onoff1 -> space heating (0 = off; 1, 2 or 3 = zone 1, zone 2 or both)
#   onoff  -> whole unit / domestic hot water (never touched by this integration)
#   mode   -> operating mode
CODE_HEATING = "onoff1"
CODE_UNIT = "onoff"
CODE_MODE = "mode"
SERVICES = [CODE_UNIT, CODE_HEATING, CODE_MODE]

DEFAULT_ON_VALUE = 1
SCAN_SECONDS = 60
