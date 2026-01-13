#!/bin/sh

curl localhost:8080/api/users -X POST -H "Content-Type: application/json" -d '{"name":"logan","email":"logan@mail.fr"}'

curl -X POST -H "Content-Type: application/json" localhost:8080/api/laundromats -d '{"name":"Super Laverie","address":"rue de la Liberté","apiKey":"secure_key"}'
curl -X POST -H "Content-Type: application/json" localhost:8080/api/laundromats -d '{"name":"Laverie de Dingue","address":"rue de la Saucisse","apiKey":"super_secure_key"}'

curl localhost:8080/api/machines -X POST -H "Content-Type: application/json" -d '{"type":"washing","laundromatId":1,"cyclePrice":2.5}'
curl localhost:8080/api/machines -X POST -H "Content-Type: application/json" -d '{"type":"drying","laundromatId":1,"cyclePrice":1.5}'

curl localhost:8080/api/machines -X POST -H "Content-Type: application/json" -d '{"type":"washing","laundromatId":2,"cyclePrice":2}'
