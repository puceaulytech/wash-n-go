import { Laundromat } from "@db/types.ts";

const CONTEXT_BROKER_URL = "http://orion:1026";

const IOT_AGENT_URL = "http://localhost:4041";
const IOT_AGENT_SERVICES_URI = "/iot/services";

export const getServiceName = (laundromat: Laundromat) =>
    `laundro_${laundromat.id}`;

export async function registerServiceGroup(laundromat: Laundromat) {
    try {
        const response = await fetch(
            IOT_AGENT_URL + IOT_AGENT_SERVICES_URI,
            {
                method: "POST",
                headers: {
                    "Content-Type": "application/json",
                    "fiware-service": getServiceName(laundromat),
                    "fiware-servicepath": "/",
                },
                body: JSON.stringify({
                    services: [{
                        apikey: laundromat.apiKey,
                        cbroker: CONTEXT_BROKER_URL,
                        "entity_type": "Machine",
                        resource: "/iot/json",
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
