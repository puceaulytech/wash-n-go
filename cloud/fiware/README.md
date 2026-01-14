# Running FIWARE

## Start Cloud's container

```shell
# in cloud/fiware
docker compose up
```

## Start Edge's container

```shell
cd edge/broker
docker compose up
```

## Setup the IoT-Agent

Add a service:

```shell
curl -X POST \ 
  'http://localhost:4041/iot/services' \               
  -H 'Content-Type: application/json' \
  -H 'fiware-service: openiot' \
  -H 'fiware-servicepath: /' \   
  -d '{               
 "services": [
   {
     "apikey":      "4jggokgpepnvsb2uv4s40d59ov",
     "cbroker":     "http://orion:1026",
     "entity_type": "Thing",
     "resource":    ""
   }
 ]
}'
```

Add a device:

```shell
curl -X POST \
  'http://localhost:4041/iot/devices' \
  -H 'Content-Type: application/json' \
  -H 'fiware-service: openiot' \
  -H 'fiware-servicepath: /' \
  -d '{
 "devices": [
   {
     "device_id":   "motion001",
     "entity_name": "urn:ngsi-ld:Motion:001",
     "entity_type": "Motion",
     "protocol":    "PDI-IoTA-UltraLight",
     "transport":   "MQTT",
     "timezone":    "Europe/Paris",
     "attributes": [
       { "object_id": "c", "name": "count", "type": "Integer" }
     ],
     "static_attributes": [
       { "name":"refStore", "type": "Relationship", "value": "urn:ngsi-ld:Store:001"}
     ]
   }
 ]
}
'
```

## Publish as a Device

A device can publish on the Edge's broker on a topic:
`/<api_key>/<device_id>/attrs` and a message like: `<attribute_id>|<value>`

So in this example it would be:

| Topic                                       | Message |
| ------------------------------------------- | ------- |
| /4jggokgpepnvsb2uv4s40d59ov/motion001/attrs | "c\|10" |

## Orion

Now you can query Orion like this:

```shell
curl -X GET \
  'http://localhost:1026/v2/entities/Thing:motion001' \
  -d 'type=Thing' \
  -H 'fiware-service: openiot' \
  -H 'fiware-servicepath: /'
```
