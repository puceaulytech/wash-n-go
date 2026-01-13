import { Laundromat, Machine } from "@db/types.ts";

const CONTEXT_BROKER_URL = "http://orion:1026";
const CONTEXT_BROKER_ENTITIES_URI = "/v2/entities";
const CONTEXT_BROKER_SUBSCRIPTION_URI = "/v2/subscriptions";

const IOT_AGENT_URL = "http://iot-agent:4041";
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
                        "device_id": getDeviceId(machine), // maybe this should be device name?
                        "entity_name": `Machine:${getDeviceName(machine)}`,
                        "entity_type": "Machine",
                        protocol: "PDI-IoTA-UltraLight",
                        transport: "MQTT",
                        timezone: "Europe/Paris",
                        attributes: [
                            {
                                object_id: "t",
                                name: "temperature",
                                type: "Number",
                                metadata: {
                                    unit: { type: "Text", value: "CEL" },
                                },
                            },
                            {
                                object_id: "rpm",
                                name: "spinSpeed",
                                type: "Number",
                                metadata: {
                                    unit: { type: "Text", value: "RPM" },
                                },
                            },
                            {
                                object_id: "door",
                                name: "doorOpen",
                                type: "Boolean",
                            },
                            {
                                object_id: "working",
                                name: "cycleLaunched",
                                type: "Boolean",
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
                        },
                    },
                    notification: {
                        http: {
                            url: "http://fiware:8100/events/cycle",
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

export async function lockMachine(machine: Machine, laundromat: Laundromat) {
    const entityId = `Machine:${getDeviceName(machine)}`;

    await fetch(
        CONTEXT_BROKER_URL + CONTEXT_BROKER_ENTITIES_URI +
            `/${entityId}/attrs`,
        {
            method: "PATCH",
            headers: {
                "Content-Type": "application/json",
                "fiware-service": getServiceName(laundromat),
                "fiware-servicepath": "/machines",
            },
            body: JSON.stringify({
                lock: {
                    type: "command",
                    value: "",
                },
            }),
        },
    );
}
