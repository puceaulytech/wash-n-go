import { Laundromat, Machine } from "@db/types.ts";

const CONTEXT_BROKER_URL = "http://orion:1026";

const IOT_AGENT_URL = "http://localhost:4041";
const IOT_AGENT_SERVICES_URI = "/iot/services";
const IOT_AGENT_DEVICES_URI = "/iot/devices";

export const getServiceName = (laundromat: Laundromat) =>
    `laundro_${laundromat.id}`;

export const getDeviceId = (machine: Machine) =>
    `${machine.type}_${machine.id}`;

export const getDeviceName = (laundromat: Laundromat, machine: Machine) =>
    `${getServiceName(laundromat)}_${getDeviceId(machine)}`;

export async function registerServiceGroup(laundromat: Laundromat) {
    try {
        const response = await fetch(
            IOT_AGENT_URL + IOT_AGENT_SERVICES_URI,
            {
                method: "POST",
                headers: {
                    "Content-Type": "application/json",
                    "fiware-service": getServiceName(laundromat),
                    "fiware-servicepath": "/machines",
                },
                body: JSON.stringify({
                    services: [{
                        apikey: laundromat.apiKey,
                        cbroker: CONTEXT_BROKER_URL,
                        "entity_type": "Machine",
                        resource: "",
                    }],
                }),
            },
        );

        if (!response.ok) {
            const message =
                "IoT agent returned error status code while registering service";
            console.error(message);
            throw new Error(message);
        }
    } catch (error) {
        throw error;
    }
}

export async function registerDevice(laundromat: Laundromat, machine: Machine) {
    try {
        const response = await fetch(
            IOT_AGENT_URL + IOT_AGENT_DEVICES_URI,
            {
                method: "POST",
                headers: {
                    "Content-Type": "application/json",
                    "fiware-service": getServiceName(laundromat),
                    "fiware-servicepath": "/machines",
                },
                body: JSON.stringify({
                    devices: [{
                        "device_id": getDeviceId(machine),
                        "entity_name": `Machine:${
                            getDeviceName(laundromat, machine)
                        }`,
                        "entity_type": "Machine",
                        protocol: "PDI-IoTA-UltraLight",
                        transport: "MQTT",
                        timezone: "Europe/Paris",
                        attributes: [
                            {
                                "object_id": "t",
                                "name": "temperature",
                                "type": "Number",
                            },
                            {
                                "object_id": "rpm",
                                "name": "spinSpeed",
                                "type": "Number",
                            },
                            {
                                "object_id": "door",
                                "name": "doorOpen",
                                "type": "Boolean",
                            },
                        ],
                        commands: [
                            { "name": "start", "type": "command" },
                            { "name": "lock", "type": "command" },
                        ],
                    }],
                }),
            },
        );

        if (!response.ok) {
            const message =
                "IoT agent returned error status code while registering device";
            console.error(message);
            throw new Error(message);
        }
    } catch (error) {
        throw error;
    }
}
