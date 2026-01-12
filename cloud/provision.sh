#!/bin/bash

# Provision Service Group
echo "Provisioning Service Group..."
curl -iX POST \
  'http://localhost:4041/iot/services' \
  -H 'Content-Type: application/json' \
  -H 'fiware-service: openiot' \
  -H 'fiware-servicepath: /' \
  -d '{
 "services": [
   {
     "apikey":      "YOUR_API_KEY",
     "cbroker":     "http://orion:1026",
     "entity_type": "Thing",
     "resource":    ""
   }
 ]
}'

# Provision Devices
echo -e "\nProvisioning Devices..."
curl -iX POST \
  'http://localhost:4041/iot/devices' \
  -H 'Content-Type: application/json' \
  -H 'fiware-service: openiot' \
  -H 'fiware-servicepath: /' \
  -d '{
 "devices": [
   {
     "device_id":   "laundro_1_washing_1",
     "entity_name": "urn:ngsi-ld:WashingMachine:001",
     "entity_type": "WashingMachine",
     "protocol":    "PDI-IoTA-UltraLight",
     "transport":   "MQTT",
     "attributes": [
       {"object_id": "t", "name": "temperature", "type": "Float"},
       {"object_id": "door", "name": "status", "type": "Text"},
       {"object_id": "rpm", "name": "speed", "type": "Float"}
     ]
   },
   {
     "device_id":   "laundro_1_washing_2",
     "entity_name": "urn:ngsi-ld:WashingMachine:002",
     "entity_type": "WashingMachine",
     "protocol":    "PDI-IoTA-UltraLight",
     "transport":   "MQTT",
     "attributes": [
       {"object_id": "t", "name": "temperature", "type": "Float"},
       {"object_id": "door", "name": "status", "type": "Text"},
       {"object_id": "rpm", "name": "speed", "type": "Float"}
     ]
   },
   {
     "device_id":   "laundro_1_dryer_1",
     "entity_name": "urn:ngsi-ld:Dryer:001",
     "entity_type": "Dryer",
     "protocol":    "PDI-IoTA-UltraLight",
     "transport":   "MQTT",
     "attributes": [
       {"object_id": "t", "name": "temperature", "type": "Float"},
       {"object_id": "door", "name": "status", "type": "Text"},
       {"object_id": "rpm", "name": "speed", "type": "Float"}
     ]
   }
 ]
}'
