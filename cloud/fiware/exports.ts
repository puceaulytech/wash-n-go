import { Laundromat, Machine } from "@db/types.ts";

// TODO: replace with Docker hostnames
const CONTEXT_BROKER_URL_DOCKER = "http://orion:1026";
const CONTEXT_BROKER_URL = "http://localhost:1026";
const CONTEXT_BROKER_SUBSCRIPTION_URI = "/v2/subscriptions";

const IOT_AGENT_URL = "http://localhost:4041";
const IOT_AGENT_SERVICES_URI = "/iot/services";
const IOT_AGENT_DEVICES_URI = "/iot/devices";

export const getServiceName = (info: Laundromat | Machine) =>
    "laundromatId" in info
        ? `laundro_${info.laundromatId}`
        : `laundro_${info.id}`;

export const getDeviceId = (machine: Machine) =>
    `${machine.type}_${machine.id}`;

export const getDeviceName = (machine: Machine) =>
    `${getServiceName(machine)}_${getDeviceId(machine)}`;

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
                        cbroker: CONTEXT_BROKER_URL_DOCKER,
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

export async function registerDevice(machine: Machine) {
    try {
        const response = await fetch(
            IOT_AGENT_URL + IOT_AGENT_DEVICES_URI,
            {
                method: "POST",
                headers: {
                    "Content-Type": "application/json",
                    "fiware-service": getServiceName(machine),
                    "fiware-servicepath": "/machines",
                },
                body: JSON.stringify({
                    devices: [{
                        "device_id": getDeviceId(machine),
                        "entity_name": `Machine:${getDeviceName(machine)}`,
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
                            {
                                "object_id": "working",
                                "name": "cycleLaunched",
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

export async function createSubscription(laundromat: Laundromat) {
    try {
        const response = await fetch(
            CONTEXT_BROKER_URL + CONTEXT_BROKER_SUBSCRIPTION_URI,
            {
                method: "POST",
                headers: {
                    "Content-Type": "application/json",
                    "fiware-service": getServiceName(laundromat),
                    "fiware-servicepath": "/machines",
                },
                body: JSON.stringify({
                    description: "Notify when a machine launches a cycle",
                    subject: {
                        entities: [
                            {
                                idPattern: ".*",
                                type: "Machine",
                            },
                        ],
                        condition: {
                            attrs: ["working"],
                            expression: {
                                q: "working==true",
                            },
                        },
                    },
                    notification: {
                        http: {
                            // TODO: change this when dockerizing service
                            url: "http://host.docker.internal:8100/events/cycle",
                        },
                        attrs: ["working"],
                        attrsFormat: "keyValues",
                    },
                }),
            },
        );

        if (!response.ok) {
            const message =
                "Context Broker returned error status code while creating subscription";
            console.error(message);
            throw new Error(message);
        }
    } catch (error) {
        throw error;
    }
}
